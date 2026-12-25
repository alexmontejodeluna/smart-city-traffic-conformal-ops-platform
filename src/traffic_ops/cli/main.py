"""8-command CLI (`traffic-ops`) for smart-city-traffic-conformal-ops-platform."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from ..api.app import TrafficHourPayload, dispatch_simulate, explain_hour, forecast_hour
from ..governance.ledger import AuditLedger
from ..pipeline import LEDGER_PATH, SAMPLE_CSV_PATH, run_full_pipeline, verify_saved_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traffic-ops", description="Smart-City Traffic Conformal Ops CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    sub.add_parser("verify-saved")
    for n in ("forecast-json", "explain-json", "dispatch-json"):
        p = sub.add_parser(n)
        p.add_argument("path", type=str)
    pa = sub.add_parser("audit-csv")
    pa.add_argument("--path", type=str, default=str(SAMPLE_CSV_PATH))
    sub.add_parser("verify-ledger")
    ps = sub.add_parser("serve")
    ps.add_argument("--host", default="127.0.0.1")
    ps.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    if args.cmd == "run":
        m = run_full_pipeline()
        print(json.dumps({"ok": True, "runtime_s": m["runtime_seconds"], "n_bronze": m["n_bronze_rows"], "n_gold": m["n_gold_causal_hours"], "ledger_rows": m["sqlite_ledger_rows"], "ledger_valid": m["sqlite_ledger_valid"]}, indent=2))
        return 0
    if args.cmd == "verify-saved":
        res = verify_saved_artifacts()
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd in ("forecast-json", "explain-json", "dispatch-json"):
        data = json.loads(Path(args.path).read_text(encoding="utf-8"))
        payload = TrafficHourPayload(features=data.get("features", data))
        fn = {"forecast-json": forecast_hour, "explain-json": explain_hour, "dispatch-json": dispatch_simulate}[args.cmd]
        print(json.dumps(fn(payload), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "audit-csv":
        with Path(args.path).open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        print(json.dumps({"rows": len(rows), "mean_actual_veh": round(sum(float(r["actual_veh"]) for r in rows) / max(len(rows), 1), 1)}, indent=2))
        return 0
    if args.cmd == "verify-ledger":
        res = AuditLedger(LEDGER_PATH).verify()
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1
    if args.cmd == "serve":
        import uvicorn
        uvicorn.run("traffic_ops.api.app:app", host=args.host, port=args.port, reload=False)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
