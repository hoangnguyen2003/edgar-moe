import argparse
import json
from copy import deepcopy
from pathlib import Path

import pytest

from edgar_moe.data import historical_market_screen as market
from edgar_moe.data import historical_successor_identity as successors
from edgar_moe.data.historical_market_screen import replay_historical_screen
from edgar_moe.data.screen_inputs import canonical_bytes
from scripts import replay_historical_market_screen as command
from scripts.audit_historical_checkpoint import digest


def listing(ref, cusip, symbol, start="2022-08-01", end=None):
    return {
        "archive_security_id": ref,
        "cusip": cusip,
        "symbol": symbol,
        "valid_from": start,
        "valid_before": end,
        "available_by": start + "T15:00:00Z",
    }


def bar(day, symbol, volume):
    return {
        "session": day,
        "symbol": symbol,
        "available_by": day + "T21:20:00Z",
        "close": 10,
        "volume": volume,
    }


@pytest.fixture
def inputs():
    roster = [
        ("0000000001", "ALFA", "000000018"),
        ("0000000001", "ALFA.B", "000000026"),
        ("0000000002", "BETA", "000000034"),
        ("0000000003", "GAMA", "000000042"),
    ]
    members = [
        {"snapshot_member_key": symbol, "cik": cik, "symbol_at_snapshot": symbol}
        for cik, symbol, _ in roster
    ]
    results = [
        {
            "snapshot_member_key": symbol,
            "status": "pre_cutoff_SEC_identity_anchored",
            "anchor": {
                "issuer_cik": cik,
                "symbol_at_cutoff": symbol,
                "security_id": f"cusip:{cusip}",
                "available_by": "2022-12-20T15:00:00Z",
            },
        }
        for cik, symbol, cusip in roster
    ]
    identity = {
        "binding": {
            "members": members,
            "cutoff": "2022-12-28T23:23:50Z",
            "source_count": len(roster),
            "source_roster_sha256": "d" * 64,
        },
        "results": results,
    }
    listings = [
        listing("id-A", "000000018", "ALFA"),
        listing("id-B", "000000026", "ALFA.B"),
        # A renamed security and a known future delisting do not change the
        # historical population or the pre-cutoff choice.
        listing("id-C", "000000034", "OLD", end="2022-12-27"),
        listing("id-C", "000000034", "BETA", start="2022-12-27", end="2023-01-10"),
        listing("id-D", "000000042", "GAMA", start="2022-12-28"),
    ]
    bars = {
        "id-A": [bar("2022-12-27", "ALFA", 100), bar("2022-12-28", "ALFA", 100)],
        "id-B": [bar("2022-12-27", "ALFA.B", 300), bar("2022-12-28", "ALFA.B", 300)],
        "id-C": [bar("2022-12-23", "OLD", 200), bar("2022-12-28", "BETA", 200)],
        "id-D": [],
    }
    policy = {
        "source_available_by": "2022-12-28T23:00:00Z",
        "source_captured_at": "2026-11-21T12:00:00Z",
        "lookback_start": "2022-12-22",
        "maximum_issuers": 2,
        "minimum_sessions": 2,
        "minimum_price": 5,
    }
    return identity, listings, bars, policy


@pytest.fixture
def tape_inputs(inputs):
    _, listings, bars, policy = inputs
    policy["schema_version"] = 3
    for row in listings:
        row["listing_tape"] = "A"
    for series in bars.values():
        for row in series:
            row["source_tape"] = "A"

    # The same security and ticker move from a CTA exchange to Nasdaq.
    predecessor = listings[1]
    predecessor["valid_before"] = "2022-12-28"
    listings.append(
        listing("id-B", "000000026", "ALFA.B", start="2022-12-28") | {"listing_tape": "C"}
    )
    bars["id-B"][1]["source_tape"] = "C"
    return inputs


def test_listing_tape_binds_both_sides_of_a_same_symbol_transfer(tape_inputs):
    selected, counts = replay_historical_screen(*tape_inputs)
    assert [item["symbol"] for item in selected] == ["ALFA.B", "BETA"]
    assert selected[0]["screen_sessions"] == 2
    assert counts["listed_closed_sessions"] == 13


@pytest.mark.parametrize(
    ("case", "reason"),
    [
        ("prior_tape_after_transfer", "unbound_duplicate_or_late_bar"),
        ("new_tape_before_transfer", "unbound_duplicate_or_late_bar"),
        ("missing_listing_tape", "listing_fields"),
        ("missing_bar_tape", "invalid_bar_fields"),
        ("unknown_listing_tape", "invalid_listing_tape"),
    ],
)
def test_refuses_unbound_listing_tape_inputs(tape_inputs, case, reason):
    _, listings, bars, _ = tape_inputs
    if case == "prior_tape_after_transfer":
        bars["id-B"][1]["source_tape"] = "A"
    elif case == "new_tape_before_transfer":
        bars["id-B"][0]["source_tape"] = "C"
    elif case == "missing_listing_tape":
        listings[1].pop("listing_tape")
    elif case == "missing_bar_tape":
        bars["id-B"][1].pop("source_tape")
    else:
        listings[1]["listing_tape"] = "invalid"

    with pytest.raises(ValueError, match=reason):
        replay_historical_screen(*tape_inputs)


def test_fixed_ticker_history_matches_verified_filing_boundaries():
    receipt = json.loads(Path("ops/issue292/sec-ticker-boundaries-20261201.json").read_text())
    assert {
        symbol: (previous, effective.isoformat())
        for symbol, (previous, effective) in market._FIXED_TICKER_CHANGES.items()
    } == {
        change["new_symbol"]: (change["previous_symbol"], change["first_new_symbol_session"])
        for change in receipt["effective_changes"]
    }


@pytest.mark.parametrize("case", ["valid", "retrospective", "gap", "after_rename"])
def test_fixed_cohort_replay_checks_the_known_ticker_history(inputs, monkeypatch, tmp_path, case):
    identity, listings, bars, policy = inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    identity["binding"]["members"][2]["symbol_at_snapshot"] = "GEN"
    identity["results"][2]["anchor"]["symbol_at_cutoff"] = "GEN"
    previous = listing("id-C", "000000034", "NLOK", end="2022-11-08")
    current = listing("id-C", "000000034", "GEN", start="2022-11-08")
    listings[2:4] = [previous, current]
    policy["lookback_start"] = "2022-11-07"
    bars["id-C"] = [bar("2022-11-07", "NLOK", 200), bar("2022-12-28", "GEN", 200)]

    if case == "retrospective":
        previous["symbol"] = "GEN"
        bars["id-C"][0]["symbol"] = "GEN"
    elif case in {"gap", "after_rename"}:
        listings.remove(previous)
        bars["id-C"][0] = bar("2022-12-27", "GEN", 200)
        if case == "after_rename":
            policy["lookback_start"] = "2022-12-27"

    args, _ = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    if case in {"retrospective", "gap"}:
        with pytest.raises(ValueError, match="historical_market_fixed_ticker_history_mismatch"):
            command.assess(args)
    else:
        report = command.assess(args)
        assert report["screen_counts"]["selected"] == 2
        assert report["historical_membership_verified"] is False


@pytest.mark.parametrize("first_symbol", ["J", "JXXXX"])
def test_fixed_jacobs_successor_refuses_a_predecessor_settlement_label(
    inputs, monkeypatch, first_symbol
):
    identity, listings, bars, policy = inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    identity["binding"]["members"][0]["symbol_at_snapshot"] = "J"
    identity["results"][0]["anchor"]["symbol_at_cutoff"] = "J"
    policy["lookback_start"] = "2022-08-30"
    listings[:1] = [
        listing("id-A", "000000018", first_symbol, start="2022-08-29", end="2022-08-31"),
        listing("id-A", "000000018", "J", start="2022-08-31"),
    ]
    bars["id-A"] = [bar("2022-08-30", first_symbol, 400), bar("2022-12-28", "J", 400)]

    if first_symbol == "JXXXX":
        with pytest.raises(ValueError, match="historical_market_fixed_ticker_history_mismatch"):
            replay_historical_screen(*inputs)
    else:
        selected, _ = replay_historical_screen(*inputs)
        assert any(row["symbol"] == "J" for row in selected)


@pytest.mark.parametrize(
    ("symbol", "when_issued_symbol", "when_issued_start", "regular_start"),
    [
        ("CEG", "CEGVV", "2022-01-19", "2022-02-02"),
        ("WBD", "WBDWV", "2022-04-04", "2022-04-11"),
    ],
)
@pytest.mark.parametrize("history", ["regular", "when_issued", "retrospectively_relabeled"])
def test_fixed_cohort_replay_requires_regular_way_history(
    inputs, monkeypatch, symbol, when_issued_symbol, when_issued_start, regular_start, history
):
    identity, listings, bars, _ = inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    identity["binding"]["members"][0]["symbol_at_snapshot"] = symbol
    identity["results"][0]["anchor"]["symbol_at_cutoff"] = symbol
    listings[0] = listing("id-A", "000000018", symbol, start=regular_start)
    for row in bars["id-A"]:
        row["symbol"] = symbol
    if history == "regular":
        _, counts = replay_historical_screen(*inputs)
        assert counts["admitted_bar_sessions"] == 6
        return

    if history == "when_issued":
        listings.append(
            listing("id-A", "000000018", when_issued_symbol, when_issued_start, regular_start)
        )
    else:
        listings[0] = listing("id-A", "000000018", symbol, start=when_issued_start)

    with pytest.raises(ValueError, match="historical_market_fixed_listing_predates_first_session"):
        replay_historical_screen(*inputs)


@pytest.mark.parametrize("new_tape", ["A", "C"])
def test_fixed_cohort_replay_binds_evergys_transfer_to_its_actual_tapes(
    tape_inputs, monkeypatch, new_tape
):
    identity, listings, bars, _ = tape_inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    identity["binding"]["members"][1]["symbol_at_snapshot"] = "EVRG"
    identity["results"][1]["anchor"]["symbol_at_cutoff"] = "EVRG"
    listings[1]["symbol"] = listings[-1]["symbol"] = "EVRG"
    listings[-1]["listing_tape"] = new_tape
    bars["id-B"][0]["symbol"] = bars["id-B"][1]["symbol"] = "EVRG"
    bars["id-B"][1]["source_tape"] = new_tape
    if new_tape == "A":
        with pytest.raises(ValueError, match="historical_market_fixed_listing_tape_mismatch"):
            replay_historical_screen(*tape_inputs)
    else:
        selected, _ = replay_historical_screen(*tape_inputs)
        assert selected[0]["symbol"] == "EVRG"


@pytest.mark.parametrize(("symbol", "primary_tape"), [("CBOE", "B"), ("FDS", "A"), ("VZ", "A")])
@pytest.mark.parametrize("archive_tape", ["A", "B", "C"])
def test_fixed_cohort_replay_binds_primary_listing_tape(
    tape_inputs, monkeypatch, symbol, primary_tape, archive_tape
):
    identity, listings, bars, _ = tape_inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    identity["binding"]["members"][0]["symbol_at_snapshot"] = symbol
    identity["results"][0]["anchor"]["symbol_at_cutoff"] = symbol
    listings[0]["symbol"] = symbol
    listings[0]["listing_tape"] = archive_tape
    for row in bars["id-A"]:
        row["symbol"] = symbol
        row["source_tape"] = archive_tape

    if archive_tape != primary_tape:
        with pytest.raises(ValueError, match="historical_market_fixed_listing_tape_mismatch"):
            replay_historical_screen(*tape_inputs)
    else:
        _, counts = replay_historical_screen(*tape_inputs)
        assert counts["admitted_bar_sessions"] == 6


def test_preserves_share_classes_and_uses_the_dated_symbol_for_each_session(inputs):
    selected, counts = replay_historical_screen(*inputs)
    assert [item["symbol"] for item in selected] == ["ALFA.B", "BETA"]
    assert [item["screen_liquidity_rank"] for item in selected] == [1, 2]
    assert selected[1]["screen_sessions"] == 2
    assert counts == {
        "insufficient_sessions": 1,
        "selected": 2,
        "additional_share_class": 1,
        "below_candidate_cutoff": 0,
        "listed_closed_sessions": 13,
        "admitted_bar_sessions": 6,
        "missing_bar_sessions": 7,
        "candidates_missing_bar_sessions": 4,
    }
    assert replay_historical_screen(*inputs) == (selected, counts)


@pytest.fixture
def raw_inputs(tape_inputs):
    _, _, bars, policy = tape_inputs
    policy["schema_version"] = 4
    for series in bars.values():
        for row in series:
            row["unadjusted_close"] = row.pop("close")
            row["unadjusted_volume"] = row.pop("volume")
    return tape_inputs


def split_action(archive_id, day, before, after, available_by):
    return {
        "archive_security_id": archive_id,
        "first_adjusted_session": day,
        "pre_split_shares": before,
        "post_split_shares": after,
        "available_by": available_by,
    }


def test_raw_replay_uses_cutoff_share_price_and_keeps_dollar_volume(raw_inputs):
    _, _, bars, policy = raw_inputs
    policy["minimum_sessions"] = 1
    bars["id-B"].pop()
    actions = [split_action("id-B", "2022-12-28", 2, 3, "2022-12-21T15:00:00Z")]

    selected, counts = replay_historical_screen(*raw_inputs, split_actions=actions)

    assert selected[0]["symbol"] == "ALFA.B"
    assert selected[0]["screen_last_price"] == 6.666667
    assert selected[0]["screen_median_dollar_volume"] == 3000
    assert counts["admitted_split_actions"] == 1
    assert counts["split_adjusted_bar_sessions"] == 1

    policy["minimum_price"] = 7
    selected, counts = replay_historical_screen(*raw_inputs, split_actions=actions)
    assert selected[1]["symbol"] == "ALFA"
    assert counts["minimum_price"] == 1


@pytest.mark.parametrize(
    ("symbol", "date", "ratio"), [("CPRT", "2022-11-04", 2), ("TECH", "2022-11-30", 4)]
)
def test_raw_cohort_requires_independently_confirmed_splits(
    raw_inputs, monkeypatch, symbol, date, ratio
):
    identity, listings, bars, policy = raw_inputs
    monkeypatch.setattr(market, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"])
    policy["lookback_start"] = "2022-08-30"
    identity["binding"]["members"][0]["symbol_at_snapshot"] = symbol
    identity["results"][0]["anchor"]["symbol_at_cutoff"] = symbol
    listings[0]["symbol"] = symbol
    for row in bars["id-A"]:
        row["symbol"] = symbol
    action = split_action("id-A", date, 1, ratio, "2022-09-01T15:00:00Z")

    for invalid in ([], [action | {"post_split_shares": ratio + 1}]):
        with pytest.raises(ValueError, match="fixed_split_mismatch"):
            replay_historical_screen(*raw_inputs, split_actions=invalid)
    if symbol == "CPRT":
        invalid = action | {"first_adjusted_session": "2022-10-05"}
        with pytest.raises(ValueError, match="fixed_split_mismatch"):
            replay_historical_screen(*raw_inputs, split_actions=[action, invalid])

    _, counts = replay_historical_screen(*raw_inputs, split_actions=[action])
    assert counts["admitted_split_actions"] == 1
    assert counts["split_adjusted_bar_sessions"] == 0


@pytest.mark.parametrize(
    "case", ["duplicate", "late_disclosure", "after_cutoff", "unbound_id", "holiday"]
)
def test_raw_replay_refuses_invalid_split_boundaries(raw_inputs, case):
    action = split_action("id-B", "2022-12-28", 2, 3, "2022-12-21T15:00:00Z")
    actions = [action]
    if case == "duplicate":
        actions.append(action)
    elif case == "late_disclosure":
        action["available_by"] = "2022-12-29T15:00:00Z"
    elif case == "after_cutoff":
        action["first_adjusted_session"] = "2023-02-08"
    elif case == "unbound_id":
        action["archive_security_id"] = "unknown"
    else:
        action["first_adjusted_session"] = "2022-12-26"
    with pytest.raises(ValueError, match="unbound_duplicate_or_late_split"):
        replay_historical_screen(*raw_inputs, split_actions=actions)


def test_raw_replay_requires_explicit_unadjusted_fields(raw_inputs):
    _, _, bars, _ = raw_inputs
    record = bars["id-B"][0]
    record["close"] = record.pop("unadjusted_close")
    record["volume"] = record.pop("unadjusted_volume")

    with pytest.raises(ValueError, match="invalid_bar_fields"):
        replay_historical_screen(*raw_inputs, split_actions=[])


def test_coverage_counts_only_sessions_closed_at_release_and_accepts_zero_volume(inputs):
    identity, listings, bars, policy = inputs
    policy["source_available_by"] = "2022-12-28T20:00:00Z"
    policy["minimum_sessions"] = 1
    for archive_id in ("id-A", "id-B", "id-C"):
        bars[archive_id].pop()
    bars["id-A"][0]["volume"] = 0

    selected, counts = replay_historical_screen(identity, listings, bars, policy)

    assert [item["symbol"] for item in selected] == ["ALFA.B", "BETA"]
    assert counts["insufficient_sessions"] == 1
    assert counts["listed_closed_sessions"] == 9
    assert counts["admitted_bar_sessions"] == 3
    assert counts["missing_bar_sessions"] == 6
    assert counts["candidates_missing_bar_sessions"] == 3


@pytest.mark.parametrize(
    "case",
    [
        "late_listing",
        "late_bar",
        "bar_before_close",
        "holiday",
        "duplicate_bar",
        "retroactive_symbol",
        "ticker_reuse_overlaps",
        "wrong_security",
        "missing_listing",
        "missing_bars",
        "unresolved_anchor",
        "duplicate_anchor",
    ],
)
def test_fails_closed_on_invalid_or_incomplete_market_evidence(inputs, case):
    identity, listings, bars, policy = inputs
    if case == "late_listing":
        listings[0]["available_by"] = "2022-12-29T12:00:00Z"
    elif case == "late_bar":
        bars["id-A"][1]["available_by"] = "2022-12-29T12:00:00Z"
    elif case == "bar_before_close":
        bars["id-A"][1]["available_by"] = "2022-12-28T14:00:00Z"
    elif case == "holiday":
        bars["id-A"][0] = bar("2022-12-26", "ALFA", 100)
    elif case == "duplicate_bar":
        bars["id-A"].append(deepcopy(bars["id-A"][1]))
    elif case == "retroactive_symbol":
        bars["id-C"][0]["symbol"] = "BETA"
    elif case == "ticker_reuse_overlaps":
        listings[2]["symbol"] = "ALFA"
    elif case == "wrong_security":
        listings[2]["cusip"] = "000000018"
    elif case == "missing_listing":
        listings.pop()
    elif case == "missing_bars":
        del bars["id-D"]
    elif case == "unresolved_anchor":
        identity["results"][0]["status"] = "ownership_identity_unresolved"
    elif case == "duplicate_anchor":
        identity["results"].append(deepcopy(identity["results"][0]))
    with pytest.raises(ValueError, match="historical_market_"):
        replay_historical_screen(identity, listings, bars, policy)


def write_fixture(path: Path, inputs, split_actions=None):
    identity, listings, bars, policy = inputs
    path.mkdir(mode=0o700)
    values = {
        "listing-intervals.json": canonical_bytes(listings),
        "daily-bars.json": canonical_bytes(bars),
        "source-release.evidence": b"Private synthetic release evidence for this revision",
    }
    review = {
        "schema_version": 2,
        "scope": "private_historical_market_screen_replay",
        "source_version": "synthetic",
        "identity_result_sha256": "a" * 64,
        "source_release_evidence_sha256": digest(values["source-release.evidence"]),
        "listing_intervals_sha256": digest(values["listing-intervals.json"]),
        "daily_bars_sha256": digest(values["daily-bars.json"]),
        **policy,
    }
    if split_actions is not None:
        values["split-actions.json"] = canonical_bytes(split_actions)
        review["split_actions_sha256"] = digest(values["split-actions.json"])
    values["review.json"] = canonical_bytes(review)
    for name, payload in values.items():
        target = path / name
        target.write_bytes(payload)
        target.chmod(0o600)
    return argparse.Namespace(
        inputs=path,
        identity_result="ordinary-holdings-" + "a" * 64 + ".json",
        review_sha256=digest(values["review.json"]),
        output_dir=None,
        checkpoint=None,
        processed_dataset=None,
        dataset_binding_sha256=None,
    ), identity


def test_report_is_row_free_and_private_selection_matches_commitment(tmp_path, monkeypatch, inputs):
    args, identity = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    args.output_dir = tmp_path / "out"
    report = command.assess(args)
    assert report["screen_counts"]["selected"] == 2
    assert report["screen_counts"]["missing_bar_sessions"] == 7
    assert report["schema_version"] == 2
    assert report["source_available_by"] == "2022-12-28T23:00:00Z"
    assert report["source_captured_at"] == "2026-11-21T12:00:00Z"
    assert report["source_release_evidence_sha256"] == digest(
        (args.inputs / "source-release.evidence").read_bytes()
    )
    assert report["historical_membership_verified"] is False
    assert report["publication_gate_released"] is False
    for secret in ("ALFA", "BETA", "000000026", "id-A", "Private synthetic release evidence"):
        assert secret not in json.dumps(report)
    private_file = args.output_dir / "selection.json"
    assert digest(private_file.read_bytes()) == report["selected_members_sha256"]
    assert private_file.stat().st_mode & 0o777 == 0o600


@pytest.fixture
def successor_profile(monkeypatch, inputs):
    identity, listings, _, _ = inputs
    listings[1]["cusip"] = "000000059"
    listings[1]["valid_from"] = "2022-12-27"
    submission = b"""<SEC-HEADER>
<ACCEPTANCE-DATETIME>20221219090000
ACCESSION NUMBER: 0000000001-22-000001
CONFORMED SUBMISSION TYPE: 8-K
CENTRAL INDEX KEY: 0000000001
</SEC-HEADER>
<DOCUMENT>
<TYPE>8-K
<TEXT><p>The new common CUSIP is 000000059.</p></TEXT>
</DOCUMENT>
"""
    filing = successors.SuccessorFiling(
        "0000000001",
        "ALFA.B",
        "2022-12-27",
        "0000000001-22-000001",
        "8-K",
        digest(submission),
        r"The new common CUSIP is ([0-9]{9})",
    )
    monkeypatch.setattr(
        successors, "SOURCE_ROSTER_SHA256", identity["binding"]["source_roster_sha256"]
    )
    monkeypatch.setattr(successors, "_FILINGS", (filing,))
    return filing, submission


@pytest.mark.parametrize(
    ("scenario", "refusal"),
    [
        ("valid", None),
        ("modified", "historical_successor_filing_digest_mismatch"),
        ("predates_successor", "historical_market_listing_predates_successor"),
        ("late", "filing_not_available_by_cohort_cutoff"),
    ],
)
def test_replay_binds_successor_filing_and_effective_date(
    tmp_path, monkeypatch, inputs, successor_profile, scenario, refusal
):
    identity, listings, _, _ = inputs
    filing, submission = successor_profile
    if scenario == "predates_successor":
        listings[1]["valid_from"] = "2022-12-26"
    if scenario == "late":
        identity["binding"]["cutoff"] = "2022-12-24T23:23:50Z"
    args, _ = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    submission_path = args.inputs / filing.filename
    submission_path.write_bytes(submission if scenario != "modified" else submission + b" ")
    submission_path.chmod(0o600)
    if refusal:
        with pytest.raises(ValueError, match=refusal):
            command.assess(args)
        return

    args.output_dir = tmp_path / "out"
    report = command.assess(args)
    output = json.loads((args.output_dir / "selection.json").read_bytes())
    assert output[0]["security_id"] == "cusip:000000059"
    assert identity["results"][1]["anchor"]["security_id"] == "cusip:000000026"
    assert len(report["reconciled_identity_sha256"]) == 64
    assert "historical_successor_algorithm_sha256" in report["algorithms"]


def test_fixed_cohort_replay_refuses_missing_successor_filing(
    tmp_path, monkeypatch, inputs, successor_profile
):
    args, identity = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    with pytest.raises(FileNotFoundError):
        command.assess(args)


def test_tape_bound_report_retains_the_package_version(tmp_path, monkeypatch, tape_inputs):
    args, identity = write_fixture(tmp_path / "inputs", tape_inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))

    report = command.assess(args)

    assert report["schema_version"] == 3
    assert report["screen_counts"]["admitted_bar_sessions"] == 6
    assert report["listing_intervals_sha256"] == digest(
        (args.inputs / "listing-intervals.json").read_bytes()
    )
    assert report["daily_bars_sha256"] == digest((args.inputs / "daily-bars.json").read_bytes())


def test_raw_package_hash_binds_split_actions_before_identity_replay(
    tmp_path, monkeypatch, raw_inputs
):
    actions = [split_action("id-B", "2022-12-28", 2, 3, "2022-12-21T15:00:00Z")]
    args, identity = write_fixture(tmp_path / "inputs", raw_inputs, actions)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    report = command.assess(args)

    path = args.inputs / "split-actions.json"
    assert report["schema_version"] == 4
    assert report["split_actions_sha256"] == digest(path.read_bytes())
    assert report["screen_counts"]["admitted_split_actions"] == 1
    assert report["screen_counts"]["split_adjusted_bar_sessions"] == 1
    assert not report["historical_membership_verified"]

    monkeypatch.setattr(
        command, "replay_identity", lambda _: pytest.fail("identity replay started")
    )
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="input_digest_mismatch"):
        command.assess(args)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        command.assess(args)


@pytest.mark.parametrize(
    "filename",
    ["review.json", "source-release.evidence", "listing-intervals.json", "daily-bars.json"],
)
def test_tampered_inputs_are_rejected_before_replaying_identity(
    tmp_path, monkeypatch, inputs, filename
):
    args, _ = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(
        command, "replay_identity", lambda _: pytest.fail("identity replay started")
    )
    path = args.inputs / filename
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="input_digest_mismatch"):
        command.assess(args)


def test_missing_release_document_refuses_before_identity_replay(tmp_path, monkeypatch, inputs):
    args, _ = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(
        command, "replay_identity", lambda _: pytest.fail("identity replay started")
    )
    (args.inputs / "source-release.evidence").unlink()

    with pytest.raises(FileNotFoundError):
        command.assess(args)


def test_old_review_without_release_evidence_is_refused(tmp_path, monkeypatch, inputs):
    args, _ = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(
        command, "replay_identity", lambda _: pytest.fail("identity replay started")
    )
    path = args.inputs / "review.json"
    old_review = json.loads(path.read_bytes())
    old_review["schema_version"] = 1
    for field in ("source_available_by", "source_captured_at", "source_release_evidence_sha256"):
        del old_review[field]
    payload = canonical_bytes(old_review)
    path.write_bytes(payload)
    args.review_sha256 = digest(payload)

    with pytest.raises(ValueError, match="historical_market_invalid_review"):
        command.assess(args)


@pytest.mark.parametrize(
    ("field", "stamp", "reason"),
    [
        ("source_available_by", "2022-12-29T00:00:00Z", "archive_release_chronology"),
        ("source_captured_at", "2022-12-28T22:00:00Z", "archive_release_chronology"),
        ("source_available_by", "2022-12-28T20:00:00Z", "unbound_duplicate_or_late_bar"),
        ("source_captured_at", "2026-11-21T12:00:00", "naive_source_timestamp"),
    ],
)
def test_refuses_inconsistent_archive_chronology(inputs, field, stamp, reason):
    identity, listings, bars, policy = inputs
    policy[field] = stamp

    with pytest.raises(ValueError, match=reason):
        replay_historical_screen(identity, listings, bars, policy)


@pytest.mark.parametrize("mode", ["verified", "different_roster", "tampered_asset"])
def test_checkpoint_and_processed_dataset_bind_to_the_replayed_selection(
    tmp_path, monkeypatch, inputs, mode
):
    args, identity = write_fixture(tmp_path / "inputs", inputs)
    monkeypatch.setattr(command, "ARTIFACT_ROOT", tmp_path)
    monkeypatch.setattr(command, "replay_identity", lambda _: (identity, "a" * 64, "b" * 64))
    screen = command.assess(args)
    screen_sha = digest(canonical_bytes(screen) + b"\n")

    selected, _ = replay_historical_screen(*inputs)
    keys = ("cik", "symbol", "security_id")
    requested = [{key: member[key] for key in keys} for member in selected]
    if mode == "different_roster":
        requested[0]["security_id"] = "cusip:000000018"
    requested_bytes = canonical_bytes(requested)
    checkpoint = tmp_path / "checkpoint"
    checkpoint.mkdir()
    (checkpoint / "requested.json").write_bytes(requested_bytes)
    checkpoint_manifest = canonical_bytes(
        {
            "dataset_id": "synthetic-checkpoint",
            "created_at": "2026-11-21T12:00:00Z",
            "source_versions": {"market": "synthetic"},
            "row_counts": {"requested_universe_members": len(requested)},
            "hashes": {"requested_universe": digest(requested_bytes)},
            "configuration": {"assets": {"requested_universe": "requested.json"}},
        }
    )
    (checkpoint / "manifest.json").write_bytes(checkpoint_manifest)

    from scripts.audit_historical_checkpoint import ASSETS

    processed = tmp_path / "synthetic-dataset"
    processed.mkdir()
    for name in ASSETS.values():
        (processed / name).write_bytes(b"fixture")
    processed_manifest = canonical_bytes(
        {
            "dataset_id": processed.name,
            "source_manifest_hash": digest(checkpoint_manifest),
            "assets": ASSETS,
            "hashes": dict.fromkeys(ASSETS, digest(b"fixture")),
        }
    )
    (processed / "manifest.json").write_bytes(processed_manifest)
    if mode == "tampered_asset":
        (processed / ASSETS["events"]).write_bytes(b"changed")

    binding = canonical_bytes(
        {
            "schema_version": 1,
            "screen_sha256": screen_sha,
            "checkpoint_manifest_sha256": digest(checkpoint_manifest),
            "processed_manifest_sha256": digest(processed_manifest),
        }
    )
    binding_path = args.inputs / "dataset-binding.json"
    binding_path.write_bytes(binding)
    binding_path.chmod(0o600)
    args.checkpoint = checkpoint
    args.processed_dataset = processed
    args.dataset_binding_sha256 = digest(binding)
    if mode == "verified":
        report = command.assess(args)
        assert report["checkpoint_dataset_binding_verified"] is True
        assert report["historical_membership_verified"] is False
        assert report["processed_dataset"]["integrity_verified"] is True
    else:
        reason = {
            "different_roster": "checkpoint_selection_mismatch",
            "tampered_asset": "processed_asset_digest_mismatch",
        }
        with pytest.raises(ValueError, match=reason[mode]):
            command.assess(args)
