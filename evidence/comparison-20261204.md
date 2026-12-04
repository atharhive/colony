# One purchase vs a decision

Recorded 2026-12-04 22:16 UTC on the devnode, escrow rail. Same question both ways: is
A.P. Moller-Maersk A/S safe for 60-day terms.

## Strategy A: one purchase, taken at face value

- intent: `REGULATORY_FILING_MONITOR_GENERAL` only
- miner: Federal Register Public Inspection (rank 1 on that intent)
- cost: $0.0100
- answer: **a receipt, and no `filing_count` field at all**
- receipt: `0x057226c51987c33eaf7c0909dbc7ad014b015b377b5c8f78365b904d238b678b`

That is the honest result of the naive pattern, and it is more useful than a clean one
would have been. The purchase settled, the miner answered, and the answer did not contain
the field the question was about. With one purchase there is no way to tell whether the
fault is the miner, the entity spelling, or the window, because there is nothing to compare
against.

## Strategy B: one decision, seven claims, receipts

- claims: 7
- individual asks: 14 (9 answered, 5 failed and were not billed)
- cost: $0.0900
- verdict: **ALLOW WITH CONDITIONS**, confidence 50/100
- cluster states: 1 settled, 0 contested, 4 single-sourced, 2 blind or dead
- distinct miners contributing: 13
- bundle sha256: `9c2e105f4d38442f85d859e249fe782737a41c7f27dcd95a169bd7b5bb6295a1`
- verifiable offline: `python scripts/verify_bundle.py evidence/comparison-20261204.bundle.json`

## What the difference buys

| | A: one purchase | B: one decision |
|---|---|---|
| cost | $0.0100 | $0.0900 |
| claims covered | 1 of 7 | 7 of 7 |
| facts bought | 1 | 14 |
| independent miners | 1 | 13 |
| returned the field asked for | no | yes, per claim |
| says what it could not check | no | yes, per claim |
| refuses when a load-bearing claim fails | no | yes, HOLD |
| audit later | receipt only | bundle with a hash, recomputable offline |

B costs 9x A, and A did not answer the question in the first place. That is the argument in
one line: Telegraph prices facts individually, so the cost of a decision is coverage, not
the answer.

## What this does not prove

- A single well-chosen purchase can be exactly right. Here it was not, and one run is an
  example, not a benchmark.
- The 9x is this budget, not a law. Coverage-only Colony runs cost about $0.05.
- Confidence 50 is the honest score for this run: four secondary claims were single
  sourced, and the memo says so rather than rounding up.
