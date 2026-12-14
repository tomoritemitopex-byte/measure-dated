"""The readout stamp: minted once, at the measurement, never backwards."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Optional

PROTOCOL = b"measure-dated-v1"


def _h(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


class ClockError(Exception):
    pass


class BackwardsClock(ClockError):
    """A readout clock that went backwards is a broken clock, not an
    earlier measurement."""


@dataclass(frozen=True)
class ReadoutStamp:
    completed_at: float
    seq: int
    binding: bytes

    def stamp_bytes(self) -> bytes:
        return (
            PROTOCOL
            + repr(self.completed_at).encode()
            + b"||"
            + self.seq.to_bytes(8, "big")
        )


class MonotonicReadoutClock:
    """Mints stamps that never go backwards. Time is read exactly once,
    at mint — the value an attacker would want to move is bound here."""

    def __init__(self, clock: Optional[callable] = None):
        self._clock = clock or time.monotonic
        self._last = None
        self._seq = 0

    def mint(self, certificate_payload: bytes, prev_binding: bytes) -> ReadoutStamp:
        now = self._clock()
        if self._last is not None and now < self._last:
            raise BackwardsClock(
                f"readout clock went backwards: {now} < {self._last}"
            )
        self._last = now
        self._seq += 1
        stamp = ReadoutStamp(completed_at=now, seq=self._seq, binding=b"")
        binding = date_binding(certificate_payload, stamp, prev_binding)
        return ReadoutStamp(completed_at=now, seq=self._seq, binding=binding)


def date_binding(cert_payload: bytes, stamp: ReadoutStamp, prev_binding: bytes) -> bytes:
    return _h(cert_payload + stamp.stamp_bytes() + prev_binding)
