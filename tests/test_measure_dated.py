"""Property tests: stamps bind, clocks never go back, chains stay
ordered, and every tampering is a hash mismatch."""
from __future__ import annotations

import os
import unittest

from measure_dated.block import (
    DatedBlock,
    ChainOrderError,
    genesis,
    verify_block,
    verify_chain,
)
from measure_dated.clock import (
    BackwardsClock,
    MonotonicReadoutClock,
    date_binding,
)


class _MiniCert:
    def __init__(self, tag: bytes):
        self._payload = tag

    def payload(self) -> bytes:
        return self._payload


def mint_chain(n, clock=None, cert_factory=None):
    clock = clock or MonotonicReadoutClock()
    prev = genesis()
    blocks = []
    for i in range(n):
        cert = (cert_factory or (lambda i: _MiniCert(b"cert-" + str(i).encode())))(i)
        stamp = clock.mint(cert.payload(), prev)
        blocks.append(DatedBlock.mint(cert, stamp, prev))
        prev = blocks[-1].binding
    return blocks, clock


class TestStampBinding(unittest.TestCase):
    def test_stamp_binds_payload_time_seq_prev(self):
        for _ in range(50):
            clock = MonotonicReadoutClock()
            cert = _MiniCert(os.urandom(16))
            stamp = clock.mint(cert.payload(), genesis())
            self.assertEqual(
                stamp.binding,
                date_binding(cert.payload(), stamp, genesis()),
            )
            other = _MiniCert(os.urandom(16))
            self.assertNotEqual(
                stamp.binding, date_binding(other.payload(), stamp, genesis())
            )

    def test_seq_increments_per_mint(self):
        clock = MonotonicReadoutClock()
        stamps = [clock.mint(os.urandom(16), genesis()) for _ in range(10)]
        self.assertEqual([s.seq for s in stamps], list(range(1, 11)))

    def test_clock_never_goes_backwards(self):
        times = iter([100.0, 90.0])
        clock = MonotonicReadoutClock(clock=lambda: next(times))
        clock.mint(b"x", genesis())
        with self.assertRaises(BackwardsClock):
            clock.mint(b"y", genesis())


class TestChainOrdering(unittest.TestCase):
    def test_sound_chain_verifies_clean(self):
        blocks, _ = mint_chain(6)
        self.assertEqual(verify_chain(blocks), [])

    def test_block_times_are_non_decreasing(self):
        blocks, _ = mint_chain(5)
        times = [b.stamp.completed_at for b in blocks]
        self.assertEqual(times, sorted(times))

    def test_backdated_block_detected(self):
        blocks, _ = mint_chain(4)
        import dataclasses

        moved_stamp = dataclasses.replace(
            blocks[2].stamp, completed_at=blocks[2].stamp.completed_at - 999
        )
        tampered = list(blocks)
        tampered[2] = DatedBlock(
            certificate=blocks[2].certificate,
            stamp=moved_stamp,
            prev_binding=blocks[2].prev_binding,
            binding=blocks[2].binding,
        )
        problems = verify_chain(tampered)
        self.assertTrue(
            any("date binding mismatch" in p for p in problems),
            "backdating was not caught",
        )

    def test_out_of_order_readouts_detected(self):
        blocks, _ = mint_chain(4)
        import dataclasses

        blocks[3] = dataclasses.replace(
            blocks[3],
            stamp=dataclasses.replace(
                blocks[3].stamp, completed_at=blocks[2].stamp.completed_at - 5
            ),
        )
        problems = verify_chain(blocks)
        self.assertTrue(any("chain order broken" in p for p in problems))

    def test_broken_link_detected(self):
        blocks, _ = mint_chain(3)
        import dataclasses

        blocks[2] = dataclasses.replace(blocks[2], prev_binding=genesis())
        problems = verify_chain(blocks)
        self.assertTrue(any("does not link" in p for p in problems))

    def test_certificate_payload_change_breaks_date(self):
        blocks, _ = mint_chain(3)
        import dataclasses

        retagged = dataclasses.replace  # certificates are frozen by convention
        tampered_cert = _MiniCert(b"swapped-cert")
        tampered = list(blocks)
        tampered[1] = DatedBlock(
            certificate=tampered_cert,
            stamp=blocks[1].stamp,
            prev_binding=blocks[1].prev_binding,
            binding=blocks[1].binding,
        )
        problems = verify_chain(tampered)
        self.assertTrue(any("date binding mismatch" in p for p in problems))


class TestGenesis(unittest.TestCase):
    def test_genesis_is_a_binding_not_a_block(self):
        self.assertEqual(len(genesis()), 32)
        blocks, _ = mint_chain(1)
        self.assertEqual(blocks[0].prev_binding, genesis())


class TestPairsWithProofOfRead(unittest.TestCase):
    def test_any_payload_bearer_fits(self):
        """Duck-typed: a real proof_of_read.Certificate slots in without
        this repo importing it."""

        class FakeProofOfReadCert:
            def payload(self):
                return b"real-certificate-payload"

        blocks, _ = mint_chain(2, cert_factory=lambda i: FakeProofOfReadCert())
        self.assertEqual(verify_chain(blocks), [])


if __name__ == "__main__":
    unittest.main()
