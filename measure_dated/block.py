"""Dated blocks: certificate + stamp + chain link, all in one hash."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import List, Optional

from .clock import ReadoutStamp, date_binding

PROTOCOL = b"measure-dated-v1"


def _h(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


GENESIS_BINDING = _h(PROTOCOL + b"||genesis")


class BlockError(Exception):
    pass


class StampMismatch(BlockError):
    pass


class ChainOrderError(BlockError):
    pass


@dataclass
class DatedBlock:
    certificate: object  # anything with .payload(); proof_of_read.Certificate fits
    stamp: ReadoutStamp
    prev_binding: bytes
    binding: bytes

    @classmethod
    def mint(cls, certificate, stamp: ReadoutStamp, prev_binding: bytes) -> "DatedBlock":
        binding = date_binding(certificate.payload(), stamp, prev_binding)
        return cls(certificate, stamp, prev_binding, binding)

    def recompute_binding(self) -> bytes:
        return date_binding(self.certificate.payload(), self.stamp, self.prev_binding)


def verify_block(block: DatedBlock, prev_readout_at: Optional[float] = None) -> list:
    """Classical checks only. The certificate's own verifier runs
    separately; this layer guarantees the DATE is bound and ordered."""
    problems = []
    if block.binding != block.recompute_binding():
        problems.append("date binding mismatch: timestamp was moved or payload changed")
    if block.stamp.completed_at < 0:
        problems.append("negative readout time")
    if prev_readout_at is not None and block.stamp.completed_at < prev_readout_at:
        problems.append(
            f"chain order broken: readout at {block.stamp.completed_at} "
            f"before previous {prev_readout_at}"
        )
    return problems


def verify_chain(blocks: List[DatedBlock]) -> list:
    problems = []
    prev_binding = GENESIS_BINDING
    prev_time = None
    for i, block in enumerate(blocks):
        if block.prev_binding != prev_binding:
            problems.append(f"block {i}: does not link to its predecessor")
        problems.extend(verify_block(block, prev_time))
        prev_binding = block.binding
        prev_time = block.stamp.completed_at
    return problems


def genesis() -> tuple:
    """The chain's zero point: a binding with no certificate, no clock —
    the state of the world before the first measurement."""
    return GENESIS_BINDING
