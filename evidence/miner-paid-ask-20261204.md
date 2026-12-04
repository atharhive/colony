# The miner answered a paid ask

Recorded 4 December 2026, devnode, escrow rail. This is the artifact the Miner track
needs: not a registration receipt, but an answer that a payer bought and can resolve.

## What was bought

| Field | Value |
|---|---|
| intent | `REGULATORY_FILING_MONITOR_GENERAL` |
| params | `{"entity": "Apple Inc.", "period": "last 12 months"}` |
| miner | Colony Filings Desk (`colony-filings`) |
| registration | 6263 → replaced by 6299, `approved`, `routable: true` |
| rank at the time | 2 of 25 miners on the intent |
| price | $0.0100 |
| answer | `filing_count: 41` |
| receipt | `0xefd4d2c47b550bc3fc4773e6bb63eff53f67b24657bcef7d3fd20ee80d9bdca2` |
| signal | `0x2544cb4541fb5c9df004daca01747148816f6b19f0177a01a76864f38fa44fee` |

## Why 41, and not the number the SEC gives

The issuer's own filing index says 95 for the same window. The intent, as this pool grades
it, counts Federal Register publication documents that name the entity, and the miners
already routing it return 14 to 48 for the same question. Our first registration answered
with the SEC universe and was rejected by graded validation with the node's own reason:

> answered 5 of 5; 1 of 4 graded answers scored at least halfway from the known-bad to the
> known-good answer; needs 3

Aligning the counted universe to the pool's convention moved that to **3 of 3 graded
passed**. The number in this file is the number the pool grades, and the memo says which
source produced it.

## What it costs to reproduce

One ask, one cent, from `colony`:

```
colony ask "Is this counterparty safe for 60-day terms?" \
  --company "A.P. Moller-Maersk A/S" --budget 0.25
```

The filings claim is one of the seven, so a full decision buys it as part of the run,
provided the ranking puts our miner at or near the cheapest adequate provider. It does:
rank 2 of 25 at the floor price, so it is bought on merit, not by special-casing the slug.

## The rule this preserves

Colony never names `colony-filings` in its code. If another miner is cheaper or better
ranked, that miner gets the purchase. The only thing tested here is that our own provider
is competitive enough to be chosen by the allocator, which is the honest version of
"we ship a miner".
