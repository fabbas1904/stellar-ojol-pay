"""CLI for the Jakarta Midnight ojol payment agent (Stellar testnet).

Examples:
  python src/cli.py quote --km 6.5 --hour 23 --rain --tip 5000
  python src/cli.py demo
  python src/cli.py pay --km 6.5 --hour 23 --rain --tip 5000
  python src/cli.py receipt <tx_hash>
  python src/cli.py serve --port 8000
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fare import quote as make_quote          # noqa: E402
import agent                                   # noqa: E402
import stellar_pay                             # noqa: E402


def _print(obj) -> None:
    print(json.dumps(obj, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    for name in ("quote", "pay"):
        p = sub.add_parser(name)
        p.add_argument("--km", type=float, required=True)
        p.add_argument("--hour", type=int, required=True)
        p.add_argument("--rain", action="store_true")
        p.add_argument("--tip", type=float, default=0)
        if name == "pay":
            p.add_argument("--yes", action="store_true",
                           help="human confirmation for fares above the "
                                "auto-approve limit")

    sub.add_parser("setup", help="create + Friendbot-fund testnet accounts")
    sub.add_parser("demo", help="quote + pay a sample night-rain order")
    p = sub.add_parser("receipt", help="verify a tx hash on Horizon testnet")
    p.add_argument("tx_hash")
    p = sub.add_parser("serve", help="run the local web UI")
    p.add_argument("--port", type=int, default=8000)

    args = parser.parse_args()

    if args.cmd == "quote":
        _print(make_quote(args.km, args.hour, args.rain, args.tip).to_dict())
    elif args.cmd == "pay":
        _print(agent.run_order(args.km, args.hour, args.rain, args.tip,
                               human_confirmed=args.yes))
    elif args.cmd == "setup":
        accounts = stellar_pay.load_or_create_accounts()
        out = {}
        for role, kp in accounts.items():
            funded = stellar_pay.fund_with_friendbot(kp.public_key)
            out[role] = {"public_key": kp.public_key,
                         "funded_now": funded,
                         "balance_xlm": stellar_pay.xlm_balance(kp.public_key)}
        _print(out)
    elif args.cmd == "demo":
        # 6.5 km, 23:00 night shift, raining, IDR 5,000 tip.
        _print(agent.run_order(6.5, 23, raining=True, tip_idr=5000))
    elif args.cmd == "receipt":
        _print(stellar_pay.verify_receipt(args.tx_hash))
    elif args.cmd == "serve":
        import web
        web.serve(args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
