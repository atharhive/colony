# Walkthrough: buy a counterparty decision for $0.08

This is the developer path through Colony, end to end: one question, seven claims, eleven
asks, one memo you can check without trusting the tool that wrote it. Every number below
comes from the committed run in [`evidence/colony-maersk-20261121.json`](../evidence/colony-maersk-20261121.json),
not from a mock.

Read it if you want to (a) see how a real Telegraph purchase is shaped, (b) rebuild the
same decision yourself, or (c) extend the claim map with a claim of your own.

## 1. What you end up with

```
$ python3 -m colony.cli ask "Is this counterparty safe for 60-day terms?" \
    --company "A.P. Moller-Maersk A/S" --domain maersk.com --jurisdiction Denmark \
    --budget 0.25 --bundle runs/maersk.json
```

Two artifacts:

- a **memo** in markdown: verdict, the claim map with footnotes, a receipt table, and a
  section headed "What we could not verify";
- a **bundle** in JSON: `company`, `question`, `verdict`, `clusters`, `ledger`, `budget`,
  `escalations`, and `bundle_sha256` over the canonical subset of those keys.

The memo is for a human. The bundle is for a skeptic: it is the thing a third party
recomputes with `scripts/verify_bundle.py`.

## 2. Prerequisites

Nothing here needs a funded wallet until step 4.

```bash
git clone https://github.com/atharhive/colony && cd colony
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python -m pytest tests -q          # 54 tests, offline, no spend
```

Python 3.11+. The only network dependency in the free path is none: the tests and the
verifier run on committed evidence.

## 3. The claim map: why seven claims and not one question

`colony/intents.py` holds the spine of the product. A claim is
`(id, question, intent, params, fields, load_bearing, priority)`, and `intent` is a
Telegraph intent slug. If a claim has no intent, the colony cannot buy it, and the memo
has to say so instead of inventing an answer.

| claim | intent | load-bearing |
|---|---|---|
| `sanctions` | `SANCTIONS_SCREENING_MATCH_GENERAL` | yes |
| `registry` | `CORPORATE_REGISTRY_LOOKUP_GENERAL` | yes |
| `filings` | `REGULATORY_FILING_MONITOR_GENERAL` | no |
| `identity` | `B2B_IDENTITY_ENRICHMENT_GENERAL` | no |
| `news` | `NEWS_SEARCH_GENERAL` | no |
| `macro` | `MACRO_ECONOMIC_INDICATOR_GENERAL` | no |
| `fx` | `CURRENCY_EXCHANGE_CONVERT` | no |

`colony/allocator.py` orders by `(not load_bearing, priority, id)`, so the two claims that
can turn a verdict into a refusal are bought first, and the run stops when the budget is
committed.

## 4. How one ask is placed

Each claim becomes exactly one `POST /engine/v1/ask` (or `/engine/v1/ask/{miner_id}` when
a claim is escalated). The flow is the Telegraph escrow flow, not a bespoke one:

1. **402 challenge.** The node answers with `accepts[]`; Colony reads the `escrow` rail
   and its price. `--max-ask` (default `$0.05`) refuses anything above the ceiling before
   money moves.
2. **Sign.** Colony builds `{from, to, value, validAfter, validBefore, nonce}` from the
   challenge's message template and signs it with EIP-191. The node accepts a window of
   at most two minutes, so the signature is minted per ask.
3. **Retry with the header.** The same request goes back with the signed authorization;
   the response carries the answer and the **signal hash**, which is what the receipt
   table prints and what `GET /engine/v1/signal/{hash}` replays later.

Miner selection is rank-first: `GET /engine/v1/intents` gives per-intent miner scores,
Colony picks the cheapest adequately ranked miner, and records the price it was quoted.

## 5. The real run, ask by ask

`evidence/colony-maersk-20261121.md` is the memo from a live devnode run on 21 November
2026. What actually happened:

| # | claim | miner | price | signal |
|---|---|---|---|---|
| 1 | registry | PREFLIGHT Infrastructure Signals | $0.01 | `0x36502787c0` |
| 2 | sanctions | kimutai-sanctions-screener | $0.00 | - |
| 3 | filings | PREFLIGHT Infrastructure Signals | $0.01 | `0xea19666011` |
| 4 | fx | FinWire Currency Exchange | $0.01 | `0x2ab277c549` |
| 5 | identity | Brandfetch Search | $0.01 | `0xfae6fa2432` |
| 6 | macro | DataWire Macro Economic Indicator | $0.01 | `0x76cdfde112` |
| 7 | news | ChainSight Universal Intelligence & Data Oracle | $0.01 | `0x3376d41bc8` |
| 8 | registry | miner-6110114 | $0.00 | - |
| 9 | registry | miner-98001 | $0.00 | - |
| 10 | sanctions | Sanctions Name Evidence | $0.01 | `0x5c2d7aaffd` |
| 11 | sanctions | OFAC SDN Entity Screen | $0.01 | `0x393aba4deb` |

- 11 asks, 8 answered and billed, **$0.08 spent of a $0.25 budget**.
- One sanctions miner returned `400 Missing 'prompt' field`, so that claim was escalated
  to two more miners. Both answered. Neither produced a usable screening result, so the
  claim is recorded as **dead**, not as "clean".
- `registry` was escalated once too, which is why it appears three times.

## 6. What a dead claim does to the verdict

The verdict is computed from the map alone, and a dead load-bearing claim is a refusal:

```
Verdict: HOLD  ·  confidence 0/100  ·  spent $0.0800 on 8 purchases

- sanctions could not be checked: no usable answer was bought
- registry reports the entity as active
- filings: every ask failed
```

This is the design decision worth arguing about: a single-model tool asked the same
question will write "no sanctions concerns". Colony cannot, because there is no receipt
that says it. The escalation cap (at most two claims get up to two extra scouts) is what
keeps that honesty from becoming a 3x bill: the worst case is 11 asks, not 21.

## 7. Verify the bundle without trusting Colony

```bash
./.venv/bin/python scripts/verify_bundle.py evidence/colony-maersk-20261121.json
```

Three independent checks, and the reason this is the part judges should poke:

1. the sha256 recomputes over the canonical payload;
2. every footnote row in the memo traces to a ledger entry;
3. every verdict reason is reachable from the cluster map.

Exit code 0 clean, 1 tampered, 2 unreadable. To see that it is not cosmetic:

```bash
python3 - <<'PY'
import json
b = json.load(open('evidence/colony-maersk-20261121.json'))
b['clusters']['registry']['facts'][0]['fields']['legal_name'] = 'A.P. MØLLER - MÆRSK A/S (edited)'
json.dump(b, open('/tmp/tampered.json', 'w'))
PY
./.venv/bin/python scripts/verify_bundle.py /tmp/tampered.json   # hash mismatch, exit 1
```

One edited fact and the checker refuses. That is the whole claim: the memo can be checked
by someone who does not trust the thing that wrote it.

## 8. Costs, measured

| item | measured |
|---|---|
| one ask, priced intent | $0.01 |
| one ask, unpriced/dead intent | $0.00 (no bill) |
| a seven-claim decision with two escalations | **$0.08** |
| budget ceiling for the run above | $0.25 |
| per-ask ceiling (`--max-ask`) | $0.05 |

Against the alternative a credit team buys today (a $40/seat report refreshed quarterly),
the interesting part is not only the price: it is that this one can run per counterparty
rather than for the top twenty.

## 9. Troubleshooting

| symptom | cause | fix |
|---|---|---|
| `PaymentRefused: the escrow challenge carried no message to sign` | the miner quotes a rail Colony cannot sign (non-escrow) | pick another miner, or let escalation choose one |
| `400 Missing 'prompt' field` from a miner | the miner expects a prompt-shaped param for that intent | recorded as a dead ask, claim escalates; the memo names it |
| deposit visible in the ledger, ask still refused for balance | the node's indexer lags the deposit | wait for `available` in `GET /v1/ledger/account/<address>` to catch up |
| `price above --max-ask` | the cheapest ranked miner is above your ceiling | raise `--max-ask`, or narrow the claim |
| verdict HOLD with a dead claim on a name you expected to clear | no usable answer was bought, which is not the same as a clean screen | read "What we could not verify"; that section is the product |

## 10. Where to extend it

- **Add a claim.** One entry in `colony/intents.py` with an existing intent slug, one
  test in `tests/test_intents.py`, and the memo footnotes it automatically.
- **Swap the decision.** `colony/queen.py` holds the verdict rules; `colony/policy.py`
  holds the spend ceilings.
- **Feed it a different question.** `Inputs` carries `company`, `jurisdiction`, `domain`,
  `country`, `year` and the fx pair. Nothing in the allocator is Maersk-specific.

If you build on this, open an issue or send a link: [docs/ADOPTION.md](ADOPTION.md) tracks
independent work built on Colony, and it is the part of the submission I most want to grow.
