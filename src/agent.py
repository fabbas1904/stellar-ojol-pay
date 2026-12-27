"""The ojol payment agent: quote -> approval policy -> pay -> receipt.

The agent auto-approves small testnet fares under a configurable limit and
refuses anything above it unless a human explicitly confirms. This mirrors
how an agent wallet should behave: bounded autonomy, verifiable receipts.
"""
from __future__ import annotations

import os
import time
from decimal import Decimal

from fare import quote as make_quote
import stellar_pay

AUTO_APPROVE_LIMIT_XLM = Decimal(
    os.environ.get("OJOL_AUTO_APPROVE_LIMIT_XLM", "20"))


def new_order_id() -> str:
    return f"JM-{int(time.time())}"  # fits the 28-byte memo limit


def run_order(distance_km, hour: int, raining: bool = False, tip_idr=0,
              human_confirmed: bool = False, dry_run: bool = False) -> dict:
    q = make_quote(distance_km, hour, raining, tip_idr)
    gross = Decimal(q.gross_xlm)
    auto = gross <= AUTO_APPROVE_LIMIT_XLM
    if not auto and not human_confirmed:
        return {
            "status": "needs_human_approval",
            "reason": f"gross {gross} XLM exceeds auto-approve limit "
                      f"{AUTO_APPROVE_LIMIT_XLM} XLM",
            "quote": q.to_dict(),
        }
    if dry_run:
        return {"status": "quoted", "auto_approved": auto,
                "quote": q.to_dict()}
    receipt = stellar_pay.pay_order(q.to_dict(), new_order_id())
    proof = stellar_pay.verify_receipt(receipt["tx_hash"])
    return {"status": "paid", "auto_approved": auto,
            "receipt": receipt, "proof": proof}
