"""Verify the exchange opens in a candidate scheduler closeout report."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from edgar_moe.utils.time import target_nyse_open


def verify(report_dir: Path) -> None:
    report = json.loads((report_dir / "report.json").read_bytes())
    observations = report["observations"]
    if report["eligible_to_close"] is not True or len(observations) != 3:
        raise ValueError("calendar_requires_complete_closeout")

    for rows in observations.values():
        if len(rows) != 1 or rows[0]["qualifying"] is not True:
            raise ValueError("calendar_requires_complete_closeout")
        observation = rows[0]
        run_id = observation["run_id"]
        if type(run_id) is not int or run_id <= 0:
            raise ValueError("calendar_receipt_identity_refused")
        receipt = json.loads((report_dir / f"receipt-{run_id}.json").read_bytes())
        payload = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if hashlib.sha256(payload.encode()).hexdigest() != observation["receipt_sha256"]:
            raise ValueError("calendar_receipt_digest_refused")
        recorded = datetime.fromisoformat(receipt["recorded_at_utc"])
        opening = datetime.fromisoformat(receipt["target_regular_open_utc"])
        if opening != target_nyse_open(recorded):
            raise ValueError("calendar_target_open_refused")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path)
    args = parser.parse_args()
    try:
        verify(args.report_dir)
    except (KeyError, OSError, RuntimeError, TypeError, ValueError):
        raise SystemExit("Scheduler closeout calendar verification refused") from None
    print("Verified the target NYSE opens for all three scheduler receipts")


if __name__ == "__main__":
    main()
