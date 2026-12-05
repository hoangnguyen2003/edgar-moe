from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

SPEC = importlib.util.spec_from_file_location(
    "study_finalizer", "scripts/finalize_private_read_study.py"
)
assert SPEC and SPEC.loader
final = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = final
SPEC.loader.exec_module(final)
START = datetime(2026, 11, 6, 8, 15, tzinfo=UTC)
END = START + timedelta(days=7)


def environment():
    return {
        "GITHUB_REPOSITORY": final.REPOSITORY,
        "STUDY_STARTS_AT": START.isoformat(),
        "STUDY_EXPIRES_AT": END.isoformat(),
        "STUDY_POLICY_SHA256": "a" * 64,
        "STUDY_DEPLOYMENT_HOST_SHA256": "b" * 64,
    }


def record(slot):
    return {
        "run": {
            "id": slot + 1000,
            "event": "schedule",
            "head_branch": "main",
            "run_attempt": 1,
            "head_sha": "c" * 40,
        },
        "receipt": {
            "scope": "separate_portfolio_study290_observation",
            "schema_version": 2,
            "host_sha256": "b" * 64,
            "policy_sha256": "a" * 64,
            "response_bodies_retained": False,
            "database_credentials_in_probe": False,
            "observed_at": (START + timedelta(hours=slot, minutes=26)).isoformat(),
            "hourly_slot": slot,
            "database_lifecycle": {"cohort": "provider_idle_to_active_across_read_pair"},
            "samples": [
                {
                    "route": final.ROUTES[slot % 4],
                    "status": "passed",
                    "phase": phase,
                    "edge_cache": "BYPASS",
                    "platform_start_type": "warm",
                    "provider_trace": {"status": "passed", "classification": "warm"},
                    "http_elapsed_us": slot * 100 + 1000,
                    "origin_timing": {
                        key: 123
                        for key in (
                            "preparation_us",
                            "observer_connect_us",
                            "reader_connect_us",
                            "integrity_us",
                            "service_us",
                            "snapshot_us",
                            "lifecycle_us",
                        )
                    }
                    | {"process": "subsequent"},
                }
                for phase in ("first", "paired")
            ],
        },
    }


def baseline():
    return json.loads(final.BASELINE.read_text())


def test_complete_test_fixture_reports_coverage_without_closing_issue_or_establishing_slo():
    report = final.summarize([record(i) for i in range(168)], environment(), END, baseline())
    assert report["status"] == "coverage_complete"
    assert report["actual_http_attempts"] == 336 and report["observed_pairs"] == 168
    assert report["missing_slots"] == [] and report["duplicate_slots"] == {}
    assert report["issue_closed"] is False and report["slo_established"] is False
    assert report["application_requests_by_finalizer"] == 0
    assert all(c["quantiles_us"]["http_elapsed_us"]["n"] == 42 for c in report["cohorts"])
    assert report["local_native_reference"]["total_samples"] == 404


def test_dispatch_is_excluded_and_missing_duplicate_and_unelapsed_windows_remain_incomplete():
    records = [record(i) for i in range(167)]
    manual = record(167)
    manual["run"]["event"] = "workflow_dispatch"
    report = final.summarize(records + [manual], environment(), END, baseline())
    assert report["status"] == "incomplete" and report["missing_slots"] == [167]
    report = final.summarize(records + [record(0)], environment(), END, baseline())
    assert report["duplicate_slots"] == {"0": [1000, 1000]}
    assert (
        final.summarize([record(i) for i in range(168)], environment(), START, baseline())["status"]
        == "incomplete"
    )


def test_signed_delivery_mode_counts_only_evidence_bound_to_the_nominated_hour():
    start = START.replace(minute=0)
    end = start + timedelta(days=7)
    env = environment() | {
        "STUDY_STARTS_AT": start.isoformat(),
        "STUDY_EXPIRES_AT": end.isoformat(),
        "STUDY_DELIVERY_MODE": "cloudflare",
    }
    manual = record(0)
    signed = record(1)
    signed["run"]["event"] = "workflow_dispatch"
    signed["receipt"]["scheduled_at"] = "2026-11-06T09:17:00.000Z"
    report = final.summarize([manual, signed], env, end, baseline())
    assert report["observed_pairs"] == 1
    assert 0 in report["missing_slots"] and 1 not in report["missing_slots"]
    assert report["observation_runs"] == [
        signed["run"] | {"hourly_slot": 1, "conclusion": "unobserved"}
    ]
    signed["receipt"]["scheduled_at"] = "2026-11-06T08:17:00.000Z"
    with pytest.raises(final.Refusal, match="signed_observation_slot_refused"):
        final.summarize([signed], env, end, baseline())


@pytest.mark.parametrize(
    "key,value",
    [
        ("policy_sha256", "d" * 64),
        ("host_sha256", "d" * 64),
        ("hourly_slot", 2),
        ("response_bodies_retained", True),
    ],
)
def test_foreign_or_mutated_receipts_cannot_enter_report(key, value):
    row = record(0)
    row["receipt"][key] = value
    with pytest.raises(final.Refusal):
        final.summarize([row], environment(), END, baseline())


def test_report_preserves_receipt_to_collector_commit_mapping_and_refuses_invalid_commit():
    first, second = record(0), record(4)
    first["run"]["conclusion"] = "success"
    second["run"].update(head_sha="d" * 40, conclusion="failure")
    report = final.summarize([second, first], environment(), END, baseline())
    assert report["observation_runs"] == [
        first["run"] | {"hourly_slot": 0},
        second["run"] | {"hourly_slot": 4},
    ]
    assert {cohort["collector_commit"] for cohort in report["cohorts"]} == {"c" * 40, "d" * 40}
    second["run"]["head_sha"] = "invalid"
    with pytest.raises(final.Refusal, match="observation_identity_or_provenance_refused"):
        final.summarize([second], environment(), END, baseline())


def test_errors_are_counted_without_including_failed_latency_in_success_quantiles():
    row = record(0)
    row["receipt"]["samples"][0].update(status="failed", reason="http_error", origin_timing=None)
    report = final.summarize([row], environment(), END, baseline())
    assert report["http_or_contract_errors"] == 1 and report["attempt_error_rate"] == 0.5
    assert {cohort["error_rate"] for cohort in report["cohorts"]} == {0.0, 1.0}
    assert (
        sum(
            c["quantiles_us"]["http_elapsed_us"]["n"]
            for c in report["cohorts"]
            if c["quantiles_us"]["http_elapsed_us"]
        )
        == 1
    )


def test_successful_reads_do_not_hide_platform_or_workflow_failures_or_missing_days():
    row = record(62)
    row["run"]["conclusion"] = "failure"
    row["receipt"]["status"] = "degraded"
    row["receipt"]["samples"][1].update(
        platform_start_type="unobserved",
        provider_trace={"status": "refused", "reason": "private-error"},
    )
    report = final.summarize([record(1), row], environment(), END, baseline())
    assert report["http_or_contract_errors"] == 0
    assert report["platform_trace_status_counts"] == {"passed": 3, "refused": 1}
    assert report["workflow_conclusion_counts"] == {"unobserved": 1, "failure": 1}
    assert report["degraded_observation_pairs"] == 1
    assert report["observed_utc_date_count"] == 2
    assert report["pair_start_span_seconds"] == 61 * 3600
    assert report["window_elapsed"] and report["status"] == "incomplete"
    assert "private-error" not in json.dumps(report)
    assert "degraded pairs: 1" in final.markdown(report)


def test_no_observations_has_no_invented_span_and_unknown_metadata_is_not_echoed():
    report = final.summarize([], environment(), END, baseline())
    assert report["pair_start_span_seconds"] is None
    assert report["first_pair_started_at"] is report["last_pair_started_at"] is None
    assert report["observed_utc_date_count"] == 0
    row = record(0)
    row["run"]["conclusion"] = "private-workflow-state"
    row["receipt"]["samples"][1].update(
        platform_start_type="unobserved", provider_trace={"status": "private-trace-state"}
    )
    report = final.summarize([row], environment(), END, baseline())
    assert report["workflow_conclusion_counts"] == {"unobserved": 1}
    assert report["platform_trace_status_counts"] == {"passed": 1, "unobserved": 1}
    assert "private-" not in json.dumps(report)


def zip_bytes(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return stream.getvalue()


def test_only_flat_hash_verified_artifacts_are_accepted():
    raw = b'{"synthetic":true}\n'
    files = {
        "observation.json": raw,
        "SHA256SUMS": (
            hashlib.sha256(raw).hexdigest() + "  reports/private-read-study/observation.json\n"
        ).encode(),
    }
    assert final.archive_files(zip_bytes(files)) == files
    for alteration in (
        {"../observation.json": raw},
        {"observation.json": b"mutated"},
        {"secret.txt": raw},
    ):
        with pytest.raises(final.Refusal):
            final.archive_files(zip_bytes(files | alteration))


@pytest.mark.parametrize(
    "initial_error",
    [
        subprocess.TimeoutExpired(["gh", "api"], 60),
        subprocess.CompletedProcess(["gh"], 1, b"", b"gh: Bad Gateway (HTTP 502)\n"),
        subprocess.CompletedProcess(["gh"], 1, b"", b"gh: HTTP 503\n"),
    ],
)
def test_gh_recovers_one_transient_read_failure(monkeypatch, initial_error):
    calls = []
    request = ["gh", "api", f"repos/{final.REPOSITORY}/actions/artifacts/1/zip"]

    def run(args, *, capture_output, timeout):
        assert args == request and capture_output
        calls.append(timeout)
        if len(calls) == 1:
            if isinstance(initial_error, subprocess.TimeoutExpired):
                raise initial_error
            return initial_error
        return subprocess.CompletedProcess(args, 0, b"recovered receipt", b"")

    monkeypatch.setattr(final.subprocess, "run", run)
    assert final.gh(*request[1:], retry_transient=True) == b"recovered receipt"
    assert calls == [60, 15]


@pytest.mark.parametrize(
    "message,retry,attempts,refusal",
    [
        (b"gh: HTTP 503\n", True, [60, 15], final.Refusal),
        (b"gh: HTTP 503\n", False, [60], final.Refusal),
        (b"gh: Forbidden (HTTP 403)\n", True, [60], final.Refusal),
        (b"gh: HTTP 429\n", True, [60], final.Refusal),
        (b"gh: HTTP 410\n", True, [60], final.ResourceGone),
        (b"gh: Artifact expired (HTTP 410)\n", True, [60], final.ResourceGone),
    ],
)
def test_gh_refuses_persistent_failures_without_exposing_error_body(
    monkeypatch, message, retry, attempts, refusal
):
    calls = []

    def run(args, *, capture_output, timeout):
        assert capture_output
        calls.append(timeout)
        return subprocess.CompletedProcess(args, 1, b"private error body", message)

    monkeypatch.setattr(final.subprocess, "run", run)
    with pytest.raises(refusal, match="^actions_metadata_or_download_refused$") as error:
        final.gh("api", f"repos/{final.REPOSITORY}/actions/artifacts/1/zip", retry_transient=retry)
    assert type(error.value) is refusal
    assert calls == attempts


@pytest.mark.parametrize("first_artifact", [True, False])
def test_collector_uses_first_attempt_status_and_artifact(tmp_path, monkeypatch, first_artifact):
    row = record(0)
    initial = row["run"] | {
        "conclusion": "failure",
        "created_at": START.isoformat(),
        "workflow_id": 42,
    }
    latest = initial | {"run_attempt": 2, "conclusion": "success"}
    raw = json.dumps(row["receipt"]).encode()
    archive = zip_bytes(
        {
            "observation.json": raw,
            "SHA256SUMS": (
                hashlib.sha256(raw).hexdigest() + "  reports/private-read-study/observation.json\n"
            ).encode(),
        }
    )
    artifacts = [{"name": "private-read-study-1000-2", "id": 11, "expired": False}]
    if first_artifact:
        artifacts.append({"name": "private-read-study-1000-1", "id": 12, "expired": False})

    prefix = f"repos/{final.REPOSITORY}/actions"

    def fetch(command, endpoint, *args, retry_transient=False):
        assert command == "api" and retry_transient is True
        if endpoint == "--method":
            assert f"{prefix}/workflows/{final.WORKFLOW}/runs" in args
            return json.dumps({"workflow_runs": [latest]}).encode()
        if endpoint == f"{prefix}/runs/1000/attempts/1":
            return json.dumps(initial).encode()
        if endpoint == f"{prefix}/runs/1000/artifacts?per_page=100":
            return json.dumps({"artifacts": artifacts}).encode()
        if endpoint == f"{prefix}/artifacts/12/zip" and first_artifact:
            return archive
        pytest.fail(f"Unexpected request {endpoint}")

    monkeypatch.setattr(final, "gh", fetch)
    records, missing = final.collect(environment(), tmp_path)
    if first_artifact:
        assert not missing
        assert records[0]["run"]["conclusion"] == "failure"
        assert records[0]["run"]["run_attempt"] == 1
        assert (tmp_path / "1000" / "observation.json").read_bytes() == raw
    else:
        assert not records and not list(tmp_path.iterdir())
        assert missing == [
            {"run_id": 1000, "conclusion": "failure", "reason": "retained_artifact_missing"}
        ]


@pytest.mark.parametrize(
    "damage",
    [
        "truncated_zip",
        "wrong_hash",
        "invalid_json",
        "invalid_shape",
        "missing_timing",
        "oversized_timing",
        "invalid_sample",
        "wrong_policy",
        "missing_receipt",
        "gone",
    ],
)
def test_collector_keeps_valid_receipts_when_one_archive_is_unusable(tmp_path, monkeypatch, damage):
    damaged, valid = record(1), record(0)
    runs = [
        row["run"] | {"conclusion": "success", "created_at": row["receipt"]["observed_at"]}
        for row in (damaged, valid)
    ]

    def receipt_archive(filename, raw):
        commitment = hashlib.sha256(raw).hexdigest()
        return zip_bytes(
            {
                filename: raw,
                "SHA256SUMS": f"{commitment}  reports/private-read-study/{filename}\n".encode(),
            }
        )

    original = json.dumps(valid["receipt"]).encode()
    ok_archive = receipt_archive("observation.json", original)
    damaged_receipt = damaged["receipt"]
    if damage == "missing_timing":
        del damaged_receipt["samples"][1]["origin_timing"]["snapshot_us"]
    elif damage == "oversized_timing":
        damaged_receipt["samples"][1]["http_elapsed_us"] = 10**400
    elif damage == "invalid_sample":
        damaged_receipt["samples"][1] = None
    elif damage == "wrong_policy":
        damaged_receipt["policy_sha256"] = "d" * 64
    invalid_observation = receipt_archive(
        "correlated-observation.json", json.dumps(damaged_receipt).encode()
    )
    broken = {
        "truncated_zip": ok_archive[:-16],
        "wrong_hash": zip_bytes({"observation.json": original, "SHA256SUMS": b"broken commitment"}),
        "invalid_json": receipt_archive("observation.json", b"{} private-error"),
        "invalid_shape": receipt_archive("observation.json", b"[]"),
        "missing_timing": invalid_observation,
        "oversized_timing": invalid_observation,
        "invalid_sample": invalid_observation,
        "wrong_policy": invalid_observation,
        "missing_receipt": receipt_archive("neon-before.json", b"{}"),
    }.get(damage)
    prefix = f"repos/{final.REPOSITORY}/actions"

    def fetch(command, endpoint, *args, retry_transient=False):
        assert command == "api" and retry_transient is True
        if endpoint == "--method":
            assert f"{prefix}/workflows/{final.WORKFLOW}/runs" in args
            return json.dumps({"workflow_runs": runs}).encode()
        for run in runs:
            rid = run["id"]
            if endpoint == f"{prefix}/runs/{rid}/artifacts?per_page=100":
                return json.dumps(
                    {
                        "artifacts": [
                            {"name": f"private-read-study-{rid}-1", "id": rid, "expired": False}
                        ]
                    }
                ).encode()
            if endpoint == f"{prefix}/artifacts/{rid}/zip":
                if rid == damaged["run"]["id"]:
                    if damage == "gone":
                        raise final.ResourceGone("actions_metadata_or_download_refused")
                    return broken
                return ok_archive
        pytest.fail(f"Unexpected request {endpoint}")

    monkeypatch.setattr(final, "gh", fetch)
    records, missing = final.collect(environment(), tmp_path)

    assert [row["run"]["id"] for row in records] == [1000]
    reason = "retained_artifact_missing" if damage == "gone" else "retained_artifact_invalid"
    assert missing == [{"run_id": 1001, "conclusion": "success", "reason": reason}]
    assert (tmp_path / "1000" / "observation.json").read_bytes() == original
    assert not (tmp_path / "1001").exists()
    report = final.summarize(records, environment(), END, baseline())
    assert report["status"] == "incomplete" and 1 in report["missing_slots"]


def test_original_attempt_must_match_the_listed_run_identity():
    listed = record(0)["run"] | {
        "run_attempt": 2,
        "created_at": START.isoformat(),
        "workflow_id": 42,
    }
    foreign = listed | {"run_attempt": 1, "head_sha": "d" * 40}
    with pytest.raises(final.Refusal, match="first_attempt_provenance_refused"):
        final.first_attempt(listed, lambda *_: json.dumps(foreign).encode())


def test_unfiltered_listing_selects_signed_main_runs_across_pages():
    def run(run_id, created, event="workflow_dispatch", branch="main"):
        return {
            "id": run_id,
            "created_at": created.isoformat(),
            "event": event,
            "head_branch": branch,
        }

    final_slot = run(200, END - timedelta(minutes=43))
    initial_slot = run(100, START + timedelta(minutes=17))
    pages = [
        [run(201, END), final_slot]
        + [run(199 - i, END - timedelta(hours=i + 1), event="schedule") for i in range(98)],
        [
            run(101, START + timedelta(hours=1), branch="feature"),
            initial_slot,
            run(99, START - timedelta(seconds=1)),
        ],
    ]

    def fetch(*args):
        assert args == (
            "api",
            "--method",
            "GET",
            f"repos/{final.REPOSITORY}/actions/workflows/{final.WORKFLOW}/runs",
            "-f",
            "per_page=100",
            "-f",
            f"page={3 - len(pages)}",
        )
        return json.dumps({"workflow_runs": pages.pop(0)}).encode()

    assert final.list_study_runs(START, END, "workflow_dispatch", fetch) == [
        final_slot,
        initial_slot,
    ]
    assert not pages


@pytest.mark.parametrize("duplicate", [True, False])
def test_run_listing_refuses_duplicate_ids_and_newer_out_of_order_rows(duplicate):
    rows = [
        record(0)["run"] | {"created_at": START.isoformat()},
        record(0 if duplicate else 1)["run"]
        | {"created_at": (START + timedelta(seconds=0 if duplicate else 1)).isoformat()},
    ]

    with pytest.raises(final.Refusal, match="run_listing_order_or_identity_refused"):
        final.list_study_runs(
            START, END, "schedule", lambda *_: json.dumps({"workflow_runs": rows}).encode()
        )


def test_before_expiry_finalizer_performs_no_actions_query_or_download(tmp_path, monkeypatch):
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return START

    for key, value in environment().items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(final, "datetime", FrozenDatetime)
    monkeypatch.setattr(
        final, "gh", lambda *a: pytest.fail("No Actions reads before report window")
    )
    monkeypatch.setattr(sys, "argv", ["finalizer", "--output-dir", str(tmp_path / "not-created")])
    assert final.main() == 0
    assert not (tmp_path / "not-created").exists()


@pytest.mark.parametrize(
    ("hours_before_expiry", "claim_run_id", "admitted"),
    [(2, 760, False), (1, 760, True), (1, 761, False)],
)
def test_signed_closeout_wait_admits_only_the_final_slot_owner(
    tmp_path, monkeypatch, capsys, hours_before_expiry, claim_run_id, admitted
):
    start = START.replace(minute=0)
    end = start + timedelta(days=7)
    last_slot = end - timedelta(hours=1) + timedelta(minutes=17)
    created = end - timedelta(hours=hours_before_expiry) + timedelta(minutes=17, seconds=17)
    now = last_slot + timedelta(minutes=1)
    event_path = tmp_path / "event.json"
    event_path.write_text(
        json.dumps(
            {
                "workflow_run": {
                    "id": 760,
                    "created_at": created.isoformat(),
                    "conclusion": "success",
                    "run_attempt": 1,
                    "path": ".github/workflows/observe-private-read-study.yml",
                    "head_branch": "main",
                    "head_repository": {"full_name": final.REPOSITORY},
                    "event": "workflow_dispatch",
                }
            }
        )
    )
    for key, value in (
        environment()
        | {
            "GITHUB_EVENT_NAME": "workflow_run",
            "GITHUB_EVENT_PATH": str(event_path),
            "STUDY_STARTS_AT": start.isoformat(),
            "STUDY_EXPIRES_AT": end.isoformat(),
            "STUDY_DELIVERY_MODE": "cloudflare",
        }
    ).items():
        monkeypatch.setenv(key, value)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    claims, waits = [], []
    stamp = last_slot.strftime(final.FORMAT)

    def read_claim(env, digest):
        claims.append(digest)
        return json.dumps({"run_id": claim_run_id, "scheduled_at": stamp}).encode()

    monkeypatch.setattr(final, "datetime", FrozenDatetime)
    monkeypatch.setattr(final, "read_claim", read_claim)
    monkeypatch.setattr(final, "sleep", waits.append)
    monkeypatch.setattr(final, "collect", lambda *_: pytest.fail("Wait mode cannot collect"))
    monkeypatch.setattr(sys, "argv", ["finalizer", "--wait-for-final-observation"])
    assert final.main() == 0
    assert capsys.readouterr().out == ("ready=true\n" if admitted else "")
    assert waits == ([(end + timedelta(minutes=5) - now).total_seconds()] if admitted else [])
    if hours_before_expiry == 1:
        message = "\n".join(
            (
                "edgar-moe/private-study-observation/v1",
                start.strftime(final.FORMAT),
                end.strftime(final.FORMAT),
                "a" * 64,
                "b" * 64,
                stamp,
            )
        )
        assert claims == [hashlib.sha256(message.encode()).hexdigest()]
    else:
        assert not claims


def test_finalizer_receives_no_provider_secret_and_stops_only_the_study_workflows():
    doc = yaml.safe_load(Path(".github/workflows/finalize-private-read-study.yml").read_text())
    assert doc["permissions"] == {"contents": "read", "actions": "read"}
    report = doc["jobs"]["report"]
    step = next(s for s in report["steps"] if s.get("id") == "report")
    assert step["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert set(report["env"]) == {
        "STUDY_STARTS_AT",
        "STUDY_EXPIRES_AT",
        "STUDY_POLICY_SHA256",
        "STUDY_DEPLOYMENT_HOST_SHA256",
        "STUDY_DELIVERY_MODE",
    }
    assert doc[True]["workflow_run"] == {
        "workflows": ["Bounded private hosted read study"],
        "types": ["completed"],
        "branches": ["main"],
    }
    wait = next(s for s in report["steps"] if s.get("id") == "wait")
    assert wait["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert "github.event_name == 'workflow_run'" in wait["if"]
    assert "steps.wait.outputs.ready == 'true'" in step["if"]
    assert "github.event.workflow_run.run_attempt == 1" in report["if"]
    assert "secrets." not in json.dumps(report)
    stop = doc["jobs"]["stop-finished-study"]
    assert stop["permissions"] == {"actions": "write"}
    assert "secrets." not in json.dumps(stop)
    assert stop["needs"] == ["report", "stop-observation-cron"]
    assert "needs.stop-observation-cron.result == 'success'" in stop["if"]
    run = stop["steps"][0]["run"]
    assert "observe-private-read-study.yml" in run and "finalize-private-read-study.yml" in run
    assert "156" not in run


def test_signed_scheduler_uses_the_isolated_manager_after_a_retained_report():
    finalizer = yaml.safe_load(
        Path(".github/workflows/finalize-private-read-study.yml").read_text()
    )
    manager_path = ".github/workflows/manage-study-observation.yml"
    manager = yaml.safe_load(Path(manager_path).read_text())
    first = yaml.safe_load(Path(".github/workflows/manage-study-delivery.yml").read_text())
    cleanup = finalizer["jobs"]["stop-observation-cron"]
    assert cleanup["needs"] == "report"
    assert "needs.report.outputs.finished == 'true'" in cleanup["if"]
    assert cleanup["environment"] == "hosted-study-delivery"
    cleanup_env = cleanup["steps"][-1]["env"]
    assert cleanup_env["STUDY_DELIVERY_STAGE"] == "STOP_OBSERVATION_EXPIRED"
    assert cleanup_env["STUDY_OBSERVATION_STARTS_AT"] == "${{ needs.report.outputs.starts_at }}"
    assert cleanup_env["STUDY_OBSERVATION_HOST_SHA256"] == "${{ needs.report.outputs.host_sha256 }}"
    assert {name for name, expression in cleanup_env.items() if "secrets." in expression} == {
        "STUDY_DELIVERY_CLOUDFLARE_ACCOUNT_ID",
        "STUDY_DELIVERY_CLOUDFLARE_TOKEN",
    }
    assert manager["concurrency"]["group"] in first["concurrency"]["group"]
    assert cleanup["concurrency"]["group"] == manager["concurrency"]["group"]
    window_job = manager["jobs"]["reviewed-window"]
    apply_job = manager["jobs"]["manage"]
    assert window_job["environment"] == "hosted-read-study"
    assert apply_job["environment"] == "hosted-study-delivery"
    gate = window_job["steps"][1]
    assert gate["if"] == "${{ inputs.stage == 'START_OBSERVATION' }}"
    assert ".counts.confirmed == 24" in gate["run"]
    assert "disabled_manually" in gate["run"]
    probe = window_job["steps"][2]
    assert "CHECK_CLAIM_STORE" in probe["if"] and "START_OBSERVATION" in probe["if"]
    assert "--check-store" in probe["run"]
    assert window_job["permissions"] == {"contents": "write", "actions": "read"}
    assert probe["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert window_job["steps"][3]["if"] == "${{ inputs.stage != 'CHECK_CLAIM_STORE' }}"
    apply_env = apply_job["steps"][-1]["env"]
    assert {name for name, expression in apply_env.items() if "secrets." in expression} == {
        "STUDY_DELIVERY_CLOUDFLARE_ACCOUNT_ID",
        "STUDY_DELIVERY_CLOUDFLARE_TOKEN",
        "STUDY_OBSERVATION_GITHUB_TOKEN",
        "STUDY_OBSERVATION_SIGNING_KEY",
    }


@pytest.mark.parametrize(
    ("observer_state", "observer_put", "expected_status", "expected_calls"),
    [
        ("disabled_manually", "deny", 0, ["read observer", "read finalizer", "stop finalizer"]),
        (
            "active",
            "allow",
            0,
            ["read observer", "stop observer", "read finalizer", "stop finalizer"],
        ),
        (
            "active",
            "race",
            0,
            ["read observer", "stop observer", "read observer", "read finalizer", "stop finalizer"],
        ),
        ("active", "deny", 1, ["read observer", "stop observer", "read observer"]),
    ],
)
def test_shutdown_handles_an_already_disabled_observer(
    tmp_path, monkeypatch, observer_state, observer_put, expected_status, expected_calls
):
    doc = yaml.safe_load(Path(".github/workflows/finalize-private-read-study.yml").read_text())
    run = doc["jobs"]["stop-finished-study"]["steps"][0]["run"]
    fake_gh = tmp_path / "gh"
    fake_gh.write_text(
        """#!/bin/bash
set -eu
base=repos/hoangnguyen2003/edgar-moe/actions/workflows
case "$*" in
  "api $base/observe-private-read-study.yml --jq .state")
    echo 'read observer' >> calls
    cat observer-state
    ;;
  "api --method PUT $base/observe-private-read-study.yml/disable")
    echo 'stop observer' >> calls
    case "$OBSERVER_PUT" in
      allow) exit 0 ;;
      race) echo disabled_manually > observer-state ;;
    esac
    exit 1
    ;;
  "api $base/finalize-private-read-study.yml --jq .state")
    echo 'read finalizer' >> calls
    echo active
    ;;
  "api --method PUT $base/finalize-private-read-study.yml/disable")
    echo 'stop finalizer' >> calls
    ;;
  *) exit 8 ;;
esac
"""
    )
    fake_gh.chmod(0o700)
    (tmp_path / "observer-state").write_text(observer_state)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    monkeypatch.setenv("GITHUB_REPOSITORY", final.REPOSITORY)
    monkeypatch.setenv("OBSERVER_PUT", observer_put)

    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", run],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == expected_status, result.stderr
    assert (tmp_path / "calls").read_text().splitlines() == expected_calls


def test_elapsed_window_builds_redacted_readable_report_and_references(tmp_path, monkeypatch):
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return END + timedelta(minutes=6)

    for key, value in environment().items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(final, "datetime", FrozenDatetime)
    monkeypatch.setattr(final, "collect", lambda *a: ([record(0)], []))
    monkeypatch.setattr(final, "gh", lambda *a: pytest.fail("No provider or extra metadata calls"))
    output = tmp_path / "packet"
    action_outputs = tmp_path / "action_outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(action_outputs))
    monkeypatch.setattr(sys, "argv", ["finalizer", "--output-dir", str(output)])
    assert final.main() == 0
    assert action_outputs.read_text().splitlines() == [
        "finished=true",
        "starts_at=2026-11-06T08:15:00.000Z",
        "expires_at=2026-11-13T08:15:00.000Z",
        "policy_sha256=" + "a" * 64,
        "host_sha256=" + "b" * 64,
    ]
    report = json.loads((output / "summary.json").read_text())
    assert report["status"] == "incomplete" and len(report["missing_slots"]) == 167
    assert report["edge_hit_count"] == 0 and report["platform_counts"] == {"warm": 2}
    assert report["window_setup_evidence"] == {"status": "missing"}
    markdown = (output / "summary.md").read_text()
    assert "Local native reference" in markdown
    assert "Original #289 local SQLite benchmark" in markdown
    assert "| Bootstrap cache cleared | 5 | 262.567 | 265.160 | — | 0/5 (0.0%) |" in markdown
    assert "| Bootstrap cache warm | 20 | 3.500 | — | — | — |" in markdown
    assert "0/1 (0.0%)" in markdown
    expected = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (final.BASELINE, final.ORIGINAL_BENCHMARK)
    }
    assert report["reference_sha256"] == expected
    assert {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (output / "references").iterdir()
    } == expected
    reference = report["original_sqlite_reference"]
    assert reference["hosted_route_for_context"] == "performance"
    assert [series["p99_ms"] for series in reference["series"]] == [None, None]
    assert reference["series"][1]["exception_rate"] is None
    from scripts.validate_redacted_artifacts import validate_redacted_artifacts

    assert validate_redacted_artifacts(output) == []


@pytest.mark.parametrize(
    ("scenario", "status", "claim_status", "verified"),
    [
        ("matched", "coverage_complete", "verified", 168),
        ("wrong_run", "incomplete", "mismatch", 167),
        ("truncated", "incomplete", "unavailable", 0),
    ],
)
def test_signed_closeout_checks_original_slot_claims(
    tmp_path, monkeypatch, scenario, status, claim_status, verified
):
    start = START.replace(minute=0)
    end = start + timedelta(days=7)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return end + timedelta(minutes=6)

    env = environment() | {
        "STUDY_STARTS_AT": start.isoformat(),
        "STUDY_EXPIRES_AT": end.isoformat(),
        "STUDY_DELIVERY_MODE": "cloudflare",
    }
    records, entries = [], []
    for slot in range(168):
        observation = record(slot)
        scheduled = start + timedelta(hours=slot, minutes=17)
        stamp = scheduled.strftime(final.FORMAT)
        observation["run"]["event"] = "workflow_dispatch"
        observation["receipt"]["scheduled_at"] = stamp
        observation["receipt"]["observed_at"] = (scheduled + timedelta(seconds=5)).isoformat()
        records.append(observation)
        claim_key = final.observation_message(start, end, "a" * 64, "b" * 64, stamp)
        claim_run = 9999 if scenario == "wrong_run" and slot == 167 else observation["run"]["id"]
        payload = json.dumps({"run_id": claim_run, "scheduled_at": stamp}).encode()
        git_blob = f"blob {len(payload)}\0".encode() + payload
        entries.append(
            {
                "path": hashlib.sha256(claim_key).hexdigest() + ".json",
                "sha": hashlib.sha1(git_blob, usedforsecurity=False).hexdigest(),
                "type": "blob",
                "mode": "100644",
                "size": len(payload),
            }
        )

    commit, tree, ledger = "a" * 40, "b" * 40, "c" * 40
    endpoints = {
        f"ref/{final.CLAIM_REF.removeprefix('refs/')}": {
            "ref": final.CLAIM_REF,
            "object": {"sha": commit, "type": "commit"},
        },
        f"commits/{commit}": {"sha": commit, "tree": {"sha": tree}},
        f"trees/{tree}": {
            "sha": tree,
            "truncated": False,
            "tree": [{"path": final.CLAIM_DIRECTORY, "type": "tree", "sha": ledger}],
        },
        f"trees/{ledger}": {
            "sha": ledger,
            "truncated": scenario == "truncated",
            "tree": entries,
        },
    }
    calls = []

    def fetch(command, endpoint):
        prefix = f"repos/{final.REPOSITORY}/git/"
        assert command == "api" and endpoint.startswith(prefix)
        path = endpoint.removeprefix(prefix)
        calls.append(path)
        return json.dumps(endpoints[path]).encode()

    for key, value in env.items():
        monkeypatch.setenv(key, value)
    output = tmp_path / "packet"
    action_outputs = tmp_path / "action_outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(action_outputs))
    monkeypatch.setattr(sys, "argv", ["finalizer", "--output-dir", str(output)])
    monkeypatch.setattr(final, "datetime", FrozenDatetime)
    monkeypatch.setattr(final, "collect", lambda *a: (records, []))
    monkeypatch.setattr(final, "gh", fetch)

    assert final.main() == 0
    assert calls == list(endpoints)
    assert action_outputs.read_text().splitlines()[0] == "finished=true"
    report = json.loads((output / "summary.json").read_bytes())
    assert report["observed_pairs"] == 168 and report["status"] == status
    claims = report["slot_claim_verification"]
    assert claims["verified_receipts"] == verified and claims["status"] == claim_status
    assert claims["unverified_slots"] == list(range(verified, 168))
    assert (
        f"The claim ledger verified {verified} signed receipts"
        in (output / "summary.md").read_text()
    )


def test_replacement_window_uses_the_bound_setup_and_query_plans():
    folder = final.SETUP_EVIDENCE / "restart-20261115"
    target = json.loads((folder / "observer-target.json").read_bytes())

    info, references = final.bound_setup_references(target)

    assert info["status"] == "matched" and info["query_plan_shapes"] == 15
    assert (
        info["setup_manifest_sha256"]
        == hashlib.sha256((folder / "SHA256SUMS").read_bytes()).hexdigest()
    )
    assert set(references) == {"observer-target.json", "plans.json"}
    assert references["plans.json"] == (folder / "plans.json").read_bytes()
    assert final.bound_setup_references(target | {"host_sha256": "f" * 64}) == (
        {"status": "missing"},
        {},
    )


@pytest.mark.parametrize("change", ["plan_bytes", "foreign_policy", "duplicate_window"])
def test_unverified_window_references_are_not_attached(tmp_path, monkeypatch, change):
    origin = final.SETUP_EVIDENCE / "restart-20261115"
    target = json.loads((origin / "observer-target.json").read_bytes())
    folder = tmp_path / "restart-20261115"
    folder.mkdir()
    for filename in ("observer-target.json", "plans.json", "SHA256SUMS"):
        (folder / filename).write_bytes((origin / filename).read_bytes())
    monkeypatch.setattr(final, "SETUP_EVIDENCE", tmp_path)
    plan = folder / "plans.json"
    if change == "plan_bytes":
        plan.write_bytes(plan.read_bytes() + b"\n")
    elif change == "foreign_policy":
        contents = plan.read_bytes()
        plan.write_bytes(contents.replace(target["policy_sha256"].encode(), b"f" * 64))
        manifest = folder / "SHA256SUMS"
        manifest.write_text(
            manifest.read_text().replace(
                hashlib.sha256(contents).hexdigest(), hashlib.sha256(plan.read_bytes()).hexdigest()
            )
        )
    else:
        later = tmp_path / "restart-copy"
        later.mkdir()
        (later / "observer-target.json").write_bytes((folder / "observer-target.json").read_bytes())

    expected = "ambiguous" if change == "duplicate_window" else "refused"
    assert final.bound_setup_references(target) == ({"status": expected}, {})
