import sys

from .block import DatedBlock, genesis, verify_chain
from .clock import MonotonicReadoutClock


class _MiniCert:
    """Stand-in for a proof_of_read certificate: anything with .payload()."""

    def __init__(self, tag: bytes):
        self._payload = tag

    def payload(self) -> bytes:
        return self._payload


def demo() -> int:
    clock = MonotonicReadoutClock()
    prev = genesis()
    blocks = []
    for i in range(3):
        cert = _MiniCert(b"cert-" + str(i).encode())
        stamp = clock.mint(cert.payload(), prev)
        blocks.append(DatedBlock.mint(cert, stamp, prev))
        prev = blocks[-1].binding
    problems = verify_chain(blocks)
    print(f"{len(blocks)} dated blocks: {'SOUND' if not problems else problems}")
    import dataclasses, os

    tampered = list(blocks)
    moved = dataclasses.replace(
        blocks[1],
        stamp=dataclasses.replace(blocks[1].stamp, completed_at=blocks[1].stamp.completed_at - 999),
    )
    tampered[1] = moved
    problems = verify_chain(tampered)
    print("backdated chain:", "SOUND (BUG!)" if not problems else f"rejected: {len(problems)} problem(s)")
    return 0 if problems else 1


if __name__ == "__main__":
    sys.exit(demo())
