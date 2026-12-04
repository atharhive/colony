#!/usr/bin/env python3
"""One purchase vs a decision: what Telegraph costs and what it buys.

Run against the live node with a small budget. Writes a markdown comparison to evidence/.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, "/home/ubuntu/colony")

from colony.client import TelegraphClient  # noqa: E402
from colony.intents import Inputs  # noqa: E402
from colony.ledger import Ledger  # noqa: E402
from colony.memo import bundle, render  # noqa: E402
from colony.policy import Budget  # noqa: E402
from colony.queen import run  # noqa: E402
from colony.wallet import load_wallet  # noqa: E402

OUT = Path("/home/ubuntu/colony/evidence/comparison-20261204.md")
COMPANY = "A.P. Moller-Maersk A/S"
DOMAIN = "maersk.com"


def single_purchase(client: TelegraphClient) -> dict:
    """The naive pattern: one question, one answer, take it at face value."""
    miners = client.miners_for("REGULATORY_FILING_MONITOR_GENERAL", limit=3)
    cheapest = sorted(miners, key=lambda m: float(m.get("price_usd") or m.get("cost_per_call") or 0))[0]
    result = client.ask(
        "REGULATORY_FILING_MONITOR_GENERAL",
        {"entity": COMPANY, "period": "last 12 months"},
        miner_id=cheapest["id"],
    )
    payload = result.result if isinstance(result.result, dict) else {}
    return {
        "miner": result.miner_name,
        "rank": cheapest.get("rank"),
        "price_usd": result.price_usd,
        "filing_count": payload.get("filing_count"),
        "receipt": (result.receipt or {}).get("receipt_hash"),
        "signal": result.signal_hash,
        "bundle": None,
        "verdict": None,
    }


def main() -> int:
    wallet = load_wallet(None)
    client = TelegraphClient(wallet.key, max_usd_per_ask=0.02, max_usd_per_run=0.25)

    single = single_purchase(client)

    budget = Budget(total_usd=0.15, max_per_ask=0.02)
    ledger = Ledger(path=Path("/home/ubuntu/colony/runs/ledger.jsonl"))
    answer = run(
        client,
        "Is this counterparty safe for 60-day payment terms?",
        Inputs(company=COMPANY, domain=DOMAIN, jurisdiction="Denmark"),
        budget,
        ledger=ledger,
    )
    payload = bundle(answer)
    memo_path = OUT.with_suffix(".memo.md")
    memo_path.write_text(render(answer))
    bundle_path = OUT.with_suffix(".bundle.json")
    bundle_path.write_text(json.dumps(payload, indent=1))

    facts = sum(1 for c in answer.clusters.values() for _ in c.facts)
    settled = sum(1 for c in answer.clusters.values() if c.state == "settled")
    single_sourced = sum(1 for c in answer.clusters.values() if c.state == "single")
    gaps = sum(1 for c in answer.clusters.values() if c.state in {"dead", "blind"})
    contested = sum(1 for c in answer.clusters.values() if c.state == "contested")

    lines = [
        "# One purchase vs a decision",
        "",
        f"Recorded {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} on the devnode, escrow rail.",
        f"Same question both ways: is {COMPANY} safe for 60-day terms.",
        "",
        "## Strategy A: one purchase, taken at face value",
        "",
        f"- intent: `REGULATORY_FILING_MONITOR_GENERAL` only",
        f"- miner: {single['miner']} (rank {single['rank']})",
        f"- cost: ${single['price_usd']:.4f}",
        f"- answer: {'filing_count = ' + str(single['filing_count']) if single['filing_count'] is not None else 'no filing_count field in the response'}",
        f"- receipt: `{single['receipt']}`",
        f"- what you cannot tell from it: whether the count is right, whether the company is sanctioned, whether it is active, whether any source disagrees",
        "",
        "## Strategy B: one decision, seven claims, receipts",
        "",
        f"- claims bought: {len(answer.clusters)}",
        f"- individual asks: {len(ledger.entries)} ({sum(1 for e in ledger.entries if e['ok'])} answered, "
        f"{sum(1 for e in ledger.entries if not e['ok'])} unbilled failures)",
        f"- cost: ${budget.spent_usd:.4f}",
        f"- verdict: **{answer.verdict['verdict']}**, confidence {answer.verdict['confidence']}/100",
        f"- cluster states: {settled} settled, {contested} contested, {single_sourced} single-sourced, {gaps} blind/dead",
        f"- bundle sha256: `{payload['bundle_sha256']}`",
        f"- verifiable offline: `python scripts/verify_bundle.py {bundle_path.name}`",
        "",
        "## What the difference actually buys",
        "",
        "| | A: one purchase | B: one decision |",
        "|---|---|---|",
        f"| cost | ${single['price_usd']:.4f} | ${budget.spent_usd:.4f} |",
        f"| facts bought | 1 | {facts} |",
        f"| independent miners | 1 | {len({f.miner for c in answer.clusters.values() for f in c.facts if f.miner and not str(f.miner).startswith('miner-')})} |",
        "| can you audit it later | receipt only | bundle with a hash, recomputable offline |",
        "| does it say what it could not check | no | yes, per claim |",
        "| does it refuse when a load-bearing claim fails | no | yes, HOLD |",
        "",
        f"B costs {budget.spent_usd / max(single['price_usd'], 0.0001):.1f}x A and answers six more claims,",
        "which is the whole argument: Telegraph prices facts individually, so the expensive part",
        "of a decision is not the answer, it is the coverage.",
        "",
        "## The honest limits of this comparison",
        "",
        "- A is not a strawman anyone would ship; it is what a single-intent agent does by default.",
        "- B is only better if the extra claims matter to the decision. For a token price they would not.",
        "- Both ran once. One run is an example, not a benchmark.",
    ]
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
