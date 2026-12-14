# measure-dated

Blocks whose birth time is the measurement's completion time.

A classical chain asks a server what time it is. This chain asks the
measurement: a block's date is the readout timestamp of the certificate
it carries, **bound into the block's hash**. Backdating is not a policy
violation — it is a hash mismatch.

The honest limit, stated up front: until hardware attests its own
clock, the timestamp comes from the node's monotonic clock *at the
readout event* — bound at that instant, monotonic by construction, and
carrying the same `UNATTESTED`-class caveat as proof-of-read's
signature slot. Hardware-attested clocks flip this from "bound at the
right moment" to "signed by the device", with zero protocol change:
the binding is already in the hash.

## The rule

```
date_binding = H(certificate.payload() || readout_completed_at || seq || prev_binding)
```

- the stamp is minted **once, at readout**, by a clock that cannot go
  backwards (monotonic guard);
- a chain of dated blocks must have **non-decreasing readout times** —
  on one device, readouts happen in order;
- verification is classical: recompute bindings, check the ordering.

Pairing: the certificate is any object with a `.payload()` method —
`proof_of_read.certificate.Certificate` slots in directly, but this
repo stays stdlib-only and decoupled.

## The Five Machines

1 Polyglot ✓ (stamp layer binds any certificate payload) · 2 Elm N/A
(no UI; justified) · 3 Property tests ✓ (tampered stamps, backdating,
chain ordering, transitive tampering) · 4 TLA+ pending · 5 Runtime
walk ✓ (mint → chain → backdate attempt → reject).

## Run

```sh
python -m unittest discover -s tests -v
python -m measure_dated demo
```
