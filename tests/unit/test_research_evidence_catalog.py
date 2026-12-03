"""The serving tier accepts only reviewed aggregates, never private research rows."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import orjson
import pytest

from edgar_moe.api.repository import SnapshotIntegrityError, SnapshotRepository
from edgar_moe.api.research_evidence import (
    CATALOG_PATH,
    LOCK_PATH,
    CatalogIntegrityError,
    build_research_evidence,
    load_public_catalog,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.publish_v2_research_evidence import stage_reviewed_catalog  # noqa: E402
from scripts.verify_research_evidence_catalog import verify  # noqa: E402


def _private_report() -> dict:
    report = {
        "schema_version": 1,
        "status": "pretest_development_only",
        "dataset_id": "duration-v2-test",
        "xbrl_fact_policy": "duration_aware_v2",
        "source_manifest_sha256": "1" * 64,
        "selection_sha256": "2" * 64,
        "locked_test_predictions": 0,
        "oof_events": 50,
        "champion": {"name": "Example", "weighted_rank_ic": 0.02},
        "comparisons": [
            {
                "baseline": name,
                "champion_minus_baseline_rank_ic": 0.01,
                "delta_interval_95": {"status": "ready", "low": -0.02, "high": 0.04},
                "simultaneous_interval_95": {"status": "ready", "low": -0.03, "high": 0.05},
            }
            for name in (
                "Elastic Net",
                "Gradient-Boosted Tabular",
                "Fundamental-Only Expert",
                "Static Early-Fusion MLP",
                "Equal-Weight Expert Ensemble",
            )
        ],
        "portfolio": {"status": "unavailable_return_calendar"},
        "uncertainty": {
            "method": "paired_calendar_month_moving_block_within_fold",
            "simultaneous_method": "studentized_max_absolute_deviation_across_five_comparators",
            "conditional_on_selection": True,
            "block_months": 2,
            "resamples": 1000,
        },
        "private_event_rows": [{"ticker": "SECRET"}],
    }
    report["review_sha256"] = hashlib.sha256(
        orjson.dumps(report, option=orjson.OPT_SORT_KEYS)
    ).hexdigest()
    return report


def _write_private(path: Path, report: dict) -> None:
    path.write_bytes(orjson.dumps(report))


def _write_rights_review(path: Path, report: dict) -> None:
    path.write_bytes(
        orjson.dumps(
            {
                "schema_version": 1,
                "dataset_id": report["dataset_id"],
                "source_manifest_sha256": report["source_manifest_sha256"],
                "scope": "public_derived_aggregates_only",
                "sources": {
                    source: {
                        "decision": "approved_for_derived_aggregate_publication",
                        "reference": "review/fixture-001",
                    }
                    for source in ("sec_edgar", "alpaca_market_data", "fred_alfred_macro")
                },
            }
        )
    )


def test_withdrawn_v1_catalog_is_not_served_as_the_synthetic_snapshot() -> None:
    repo = SnapshotRepository(
        "data/demo/snapshot.json", lock_path="config/public_snapshot.lock.json"
    )
    with pytest.raises(SnapshotIntegrityError, match="not in the public snapshot"):
        build_research_evidence(repo)
    verify()


def test_tampering_and_unknown_public_fields_fail_closed(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    catalog.write_bytes(catalog.read_bytes() + b" ")
    with pytest.raises(CatalogIntegrityError, match="hash mismatch"):
        load_public_catalog(catalog, lock)
    payload = orjson.loads(CATALOG_PATH.read_bytes())
    payload["duration_aware_v2"]["private_event_rows"] = [{"ticker": "SECRET"}]
    raw = orjson.dumps(payload)
    catalog.write_bytes(raw)
    lock.write_text(hashlib.sha256(raw).hexdigest() + "\n", encoding="ascii")
    with pytest.raises(CatalogIntegrityError, match="schema is invalid"):
        load_public_catalog(catalog, lock)


@pytest.mark.parametrize(
    "mutation",
    ["missing", "wrong_status", "before_validation", "wrong_validation", "wrong_locked"],
)
def test_frozen_universe_disclosure_cannot_be_silently_dropped(
    tmp_path: Path, mutation: str
) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    payload = orjson.loads(CATALOG_PATH.read_bytes())
    universe = payload["frozen_v1"]["candidate_universe"]
    if mutation == "missing":
        del payload["frozen_v1"]["candidate_universe"]
    elif mutation == "wrong_status":
        universe["status"] = "point_in_time_verified"
    elif mutation == "before_validation":
        universe["screen_as_of"] = "2022-12-31"
    elif mutation == "wrong_validation":
        universe["first_validation_start"] = "2022-01-01"
    else:
        universe["locked_test_start"] = "2024-01-01"
    raw = orjson.dumps(payload)
    catalog.write_bytes(raw)
    lock.write_text(hashlib.sha256(raw).hexdigest() + "\n", encoding="ascii")
    with pytest.raises(CatalogIntegrityError, match="schema is invalid"):
        load_public_catalog(catalog, lock)


def test_frozen_universe_screen_date_cannot_move_past_snapshot(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    payload = orjson.loads(CATALOG_PATH.read_bytes())
    payload["frozen_v1"]["candidate_universe"]["screen_as_of"] = "2026-08-01"
    raw = orjson.dumps(payload)
    catalog.write_bytes(raw)
    lock.write_text(hashlib.sha256(raw).hexdigest() + "\n", encoding="ascii")
    with pytest.raises(CatalogIntegrityError, match="schema is invalid"):
        load_public_catalog(catalog, lock)


def test_reviewed_publication_allowlists_aggregates_and_refuses_overwrite(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    _write_private(report_path, report)
    _write_rights_review(rights_path, report)
    staged = stage_reviewed_catalog(
        report_path,
        "review/issue-271",
        rights_review_path=rights_path,
        catalog_path=catalog,
        lock_path=lock,
    )
    assert staged == hashlib.sha256(catalog.read_bytes()).hexdigest()
    public = catalog.read_text(encoding="utf-8")
    assert "SECRET" not in public
    assert "private_event_rows" not in public
    reviewed, _ = load_public_catalog(catalog, lock)
    assert reviewed.duration_aware_v2.status == "reviewed_pretest"
    assert reviewed.duration_aware_v2.candidate_universe_status == (
        "historical_membership_unverified"
    )
    assert reviewed.duration_aware_v2.comparisons[0].interval_low == -0.03
    assert (
        reviewed.duration_aware_v2.simultaneous_method
        == "studentized_max_absolute_deviation_across_five_comparators"
    )
    assert "simultaneous" in reviewed.duration_aware_v2.interpretation
    verify(catalog, lock)
    with pytest.raises(ValueError, match="refusing overwrite"):
        stage_reviewed_catalog(
            report_path,
            "review/issue-271",
            rights_review_path=rights_path,
            catalog_path=catalog,
            lock_path=lock,
        )


@pytest.mark.parametrize("mutation", ["missing", "wrong_method"])
def test_reviewed_simultaneous_method_fails_closed(tmp_path: Path, mutation: str) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    _write_private(report_path, report)
    _write_rights_review(rights_path, report)
    stage_reviewed_catalog(
        report_path,
        "review/issue-271",
        rights_review_path=rights_path,
        catalog_path=catalog,
        lock_path=lock,
    )
    payload = orjson.loads(catalog.read_bytes())
    if mutation == "missing":
        del payload["duration_aware_v2"]["simultaneous_method"]
    else:
        payload["duration_aware_v2"]["simultaneous_method"] = "unadjusted_paired_interval"
    raw = orjson.dumps(payload)
    catalog.write_bytes(raw)
    lock.write_text(hashlib.sha256(raw).hexdigest() + "\n", encoding="ascii")
    with pytest.raises(CatalogIntegrityError, match="schema is invalid"):
        load_public_catalog(catalog, lock)
    with pytest.raises(
        ValueError, match="reviewed v2 (evidence schema|uncertainty method) is invalid"
    ):
        verify(catalog, lock)


def test_relocked_reviewed_catalog_cannot_claim_point_in_time_membership(tmp_path: Path) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    _write_private(report_path, report)
    _write_rights_review(rights_path, report)
    stage_reviewed_catalog(
        report_path,
        "review/issue-292",
        rights_review_path=rights_path,
        catalog_path=catalog,
        lock_path=lock,
    )
    payload = orjson.loads(catalog.read_bytes())
    v2 = payload["duration_aware_v2"]
    assert v2["candidate_universe_status"] == "historical_membership_unverified"
    v2["interpretation"] += " All candidates were verified point in time."
    raw = orjson.dumps(payload)
    catalog.write_bytes(raw)
    lock.write_text(hashlib.sha256(raw).hexdigest() + "\n", encoding="ascii")

    with pytest.raises(CatalogIntegrityError, match="schema is invalid"):
        load_public_catalog(catalog, lock)
    with pytest.raises(ValueError, match="reviewed v2 interpretation is invalid"):
        verify(catalog, lock)


def test_reviewed_publication_preserves_cost_definition_and_complete_roster(
    tmp_path: Path,
) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    report["portfolio"] = {
        "status": "development_only",
        "cost_definition": "10/25/50 bps per unit of one-sided turnover plus configured short borrow",
        "models": [
            {
                "model": name,
                "scenarios": [
                    {"cost_bps": cost, "sharpe": -0.2, "annualized_return": -0.03}
                    for cost in (10, 25, 50)
                ],
            }
            for name in ("Example", "Fundamental-Only Expert")
        ],
    }
    report.pop("review_sha256")
    report["review_sha256"] = hashlib.sha256(
        orjson.dumps(report, option=orjson.OPT_SORT_KEYS)
    ).hexdigest()
    _write_private(report_path, report)
    _write_rights_review(rights_path, report)
    stage_reviewed_catalog(
        report_path,
        "review/issue-271",
        rights_review_path=rights_path,
        catalog_path=catalog,
        lock_path=lock,
    )
    reviewed, _ = load_public_catalog(catalog, lock)
    assert reviewed.duration_aware_v2.status == "reviewed_pretest"
    assert len(reviewed.duration_aware_v2.cost_scenarios) == 6
    assert "short borrow" in reviewed.duration_aware_v2.cost_definition
    verify(catalog, lock)


@pytest.mark.parametrize(
    "mutation", ["missing", "wrong_dataset", "wrong_manifest", "missing_source", "pending_source"]
)
def test_publication_requires_source_bound_rights_review(tmp_path: Path, mutation: str) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    _write_private(report_path, report)
    if mutation != "missing":
        _write_rights_review(rights_path, report)
        rights = orjson.loads(rights_path.read_bytes())
        if mutation == "wrong_dataset":
            rights["dataset_id"] = "other-dataset"
        elif mutation == "wrong_manifest":
            rights["source_manifest_sha256"] = "f" * 64
        elif mutation == "missing_source":
            del rights["sources"]["fred_alfred_macro"]
        else:
            rights["sources"]["alpaca_market_data"]["decision"] = "pending"
        rights_path.write_bytes(orjson.dumps(rights))
    with pytest.raises(ValueError, match="source-rights review"):
        stage_reviewed_catalog(
            report_path,
            "review/issue-271",
            rights_review_path=rights_path,
            catalog_path=catalog,
            lock_path=lock,
        )
    assert catalog.read_bytes() == CATALOG_PATH.read_bytes()
    assert lock.read_bytes() == LOCK_PATH.read_bytes()


@pytest.mark.parametrize("mutation", ["hash", "locked", "uncertainty", "simultaneous", "roster"])
def test_publication_rejects_untrusted_reports(tmp_path: Path, mutation: str) -> None:
    catalog = tmp_path / "catalog.json"
    lock = tmp_path / "catalog.sha256"
    report_path = tmp_path / "private-review.json"
    rights_path = tmp_path / "rights-review.json"
    catalog.write_bytes(CATALOG_PATH.read_bytes())
    lock.write_bytes(LOCK_PATH.read_bytes())
    report = _private_report()
    if mutation == "hash":
        report["dataset_id"] = "changed"
    elif mutation == "locked":
        report["locked_test_predictions"] = 1
    elif mutation == "uncertainty":
        report["uncertainty"]["conditional_on_selection"] = False
    elif mutation == "simultaneous":
        del report["comparisons"][0]["simultaneous_interval_95"]
    else:
        report["comparisons"].pop()
    if mutation != "hash":
        report.pop("review_sha256")
        report["review_sha256"] = hashlib.sha256(
            orjson.dumps(report, option=orjson.OPT_SORT_KEYS)
        ).hexdigest()
    _write_private(report_path, report)
    _write_rights_review(rights_path, report)
    with pytest.raises(ValueError):
        stage_reviewed_catalog(
            report_path,
            "review/issue-271",
            rights_review_path=rights_path,
            catalog_path=catalog,
            lock_path=lock,
        )
    assert catalog.read_bytes() == CATALOG_PATH.read_bytes()
    assert lock.read_bytes() == LOCK_PATH.read_bytes()
