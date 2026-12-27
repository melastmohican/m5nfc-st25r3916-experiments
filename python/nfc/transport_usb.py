"""Transports for the reader/writer commands on two other USB to I2C adapters.

Both have the write() and exchange() that St25r3916 needs, and no batch(), so tag
emulation and peer-to-peer stay on the FT232H (nfc/transport.py).

Wiring: SCL, SDA and GND to the unit, and 5V for the unit. The MCP2221A breakout has a
5V pin; the I2CMini supplies only 3.3V, so power the unit from somewhere else.
"""
from __future__ import annotations

from .st25r3916 import I2C_ADDR


def _mcp(call, *args, **kwargs):
    """EasyMCP2221's errors derive from Exception only; raise OSError like the other transports."""
    try:
        return call(*args, **kwargs)
    except Exception as exc:
        raise OSError("MCP2221A: %s" % exc) from exc


class Mcp2221Transport:
    def __init__(self, addr: int = I2C_ADDR, freq: int = 100_000, device=None):
        if device is None:
            import EasyMCP2221  # imported lazily so tests need no HID library

            device = _mcp(EasyMCP2221.Device)
        _mcp(device.I2C_speed, freq)
        self._dev = device
        self._addr = addr
        try:
            _mcp(device.I2C_read, addr)
        except OSError as exc:
            raise OSError("nothing answers at 0x%02X; check wiring and 5V (%s)" % (addr, exc)) from exc

    def write(self, data: bytes) -> None:
        _mcp(self._dev.I2C_write, self._addr, data)

    def exchange(self, out: bytes, read_len: int) -> bytes:
        _mcp(self._dev.I2C_write, self._addr, out, kind="nonstop")
        return bytes(_mcp(self._dev.I2C_read, self._addr, read_len, kind="restart"))

    def close(self) -> None:
        pass  # EasyMCP2221 closes the HID device when the program exits


def find_i2cmini() -> str:
    from serial.tools import list_ports

    ports = [p.device for p in list_ports.grep("0403:6015")]  # FT230X
    if not ports:
        raise OSError("no I2CMini found; pass --port")
    return ports[0]


class I2CMiniTransport:
    def __init__(self, port: str | None = None, addr: int = I2C_ADDR, freq: int = 100_000, device=None):
        if freq not in (100_000, 400_000):
            raise ValueError("the I2CMini runs at 100000 or 400000 Hz")
        if device is None:
            from i2cdriver import I2CDriver  # imported lazily so tests need no serial port

            device = I2CDriver(port or find_i2cmini())
        device.setspeed(freq // 1000)
        # regrd() below does not report a NACK, so make sure the unit is there at all
        if addr not in device.scan(silent=True):
            device.ser.close()
            raise OSError("nothing answers at 0x%02X; check wiring and 5V" % addr)
        self._dev = device
        self._addr = addr

    def _start(self, rw: int) -> None:
        if not self._dev.start(self._addr, rw):
            self._dev.stop()
            raise OSError("NACK from 0x%02X" % self._addr)

    def _send(self, data: bytes) -> None:
        for i in range(0, len(data), 64):  # write() only reports the last 64-byte block
            if not self._dev.write(data[i:i + 64]):
                self._dev.stop()
                raise OSError("NACK from 0x%02X while writing" % self._addr)

    def write(self, data: bytes) -> None:
        self._start(0)
        self._send(data)
        self._dev.stop()

    def exchange(self, out: bytes, read_len: int) -> bytes:
        if len(out) == 1 and 0 < read_len <= 255:
            # One USB command for the whole transfer: register and FIFO reads
            data = self._dev.regrd(self._addr, out[0], read_len)
        else:
            self._start(0)
            self._send(out)
            self._start(1)  # repeated start
            data = self._dev.read(read_len)
            self._dev.stop()
        if len(data) != read_len:
            raise OSError("I2CMini returned %d of %d bytes" % (len(data), read_len))
        return bytes(data)

    def close(self) -> None:
        self._dev.ser.close()
