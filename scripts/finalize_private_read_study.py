"""Collect body-free scheduled receipts after the fixed week; no provider reads.

Uses only the current public repository's read-only Actions credential. Manual
setup runs are excluded by event, and missing/failed/duplicate hourly slots are
reported rather than replayed. This command never closes an issue or sets an SLO.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import stat
import subprocess
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from time import sleep
from typing import Any

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.admit_study_observation import (  # noqa: E402
    CLAIM_DIRECTORY,
    CLAIM_REF,
    HOUR,
    SLOT_MINUTE,
    AdmissionError,
    active_slot,
    observation_event,
    observation_message,
    read_claim,
)
from scripts.observe_external_study_delivery import FORMAT  # noqa: E402

REPOSITORY = "hoangnguyen2003/edgar-moe"
WORKFLOW = "observe-private-read-study.yml"
ROOT = Path(__file__).resolve().parents[1]
BASELINE = (
    ROOT
    / "ops/private-read-study/evidence/performance-preparation-20261106/prepared-local-baseline.json"
)
ORIGINAL_BENCHMARK = ROOT / "reports/forward_read_path_benchmark.json"
SETUP_EVIDENCE = ROOT / "ops/private-read-study/evidence"
ROUTES = ("status", "forecasts", "ticker-filter", "performance")
# Match the observation job timeout and the accepted server timing header.
MAX_HTTP_ELAPSED_US = 5 * 60 * 1_000_000
MAX_ORIGIN_TIMING_US = 20_000_000
ORIGIN_TIMINGS = (
    "preparation_us",
    "observer_connect_us",
    "reader_connect_us",
    "integrity_us",
    "service_us",
    "snapshot_us",
    "lifecycle_us",
)
FILES = {
    "observation.json",
    "correlated-observation.json",
    "neon-before.json",
    "neon-after.json",
    "SHA256SUMS",
}
_GH_HTTP_ERROR = re.compile(rb"gh: (?:HTTP (\d{3})|[^\r\n]* \(HTTP (\d{3})\))")
_RETRYABLE_GH_STATUSES = {500, 502, 503, 504}
CLOSEOUT_GRACE = timedelta(minutes=5)


class Refusal(ValueError):
    pass


class ResourceGone(Refusal):
    pass


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def window(env: dict[str, str]) -> tuple[datetime, datetime]:
    try:
        start = datetime.fromisoformat(env["STUDY_STARTS_AT"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(env["STUDY_EXPIRES_AT"].replace("Z", "+00:00"))
        if (
            env.get("GITHUB_REPOSITORY", REPOSITORY) != REPOSITORY
            or start.utcoffset() != timedelta(0)
            or end.utcoffset() != timedelta(0)
            or end - start != timedelta(days=7)
            or any(
                not re.fullmatch(r"[a-f0-9]{64}", env[key])
                for key in ("STUDY_POLICY_SHA256", "STUDY_DEPLOYMENT_HOST_SHA256")
            )
        ):
            raise ValueError()
        return start, end
    except Exception:
        raise Refusal("finalization_configuration_refused") from None


def final_observation_claimed(
    env: dict[str, str], start: datetime, end: datetime, now: datetime
) -> bool:
    run = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_bytes())["workflow_run"]
    created = datetime.fromisoformat(run["created_at"])
    last_slot = end - HOUR + timedelta(minutes=SLOT_MINUTE)
    if (
        env.get("GITHUB_EVENT_NAME") != "workflow_run"
        or env.get("STUDY_DELIVERY_MODE") != "cloudflare"
        or run["event"] != "workflow_dispatch"
        or run["head_branch"] != "main"
        or run["path"] != f".github/workflows/{WORKFLOW}"
        or run["head_repository"]["full_name"] != REPOSITORY
        or run["conclusion"] != "success"
        or type(run["run_attempt"]) is not int
        or run["run_attempt"] != 1
        or type(run["id"]) is not int
        or run["id"] <= 0
        or created.utcoffset() != timedelta(0)
        or not last_slot <= created < end
        or created > now
    ):
        return False
    stamp = last_slot.strftime(FORMAT)
    message = observation_message(
        start, end, env["STUDY_POLICY_SHA256"], env["STUDY_DEPLOYMENT_HOST_SHA256"], stamp
    )
    claim = json.loads(read_claim(env, hashlib.sha256(message).hexdigest()))
    return isinstance(claim, dict) and claim == {"run_id": run["id"], "scheduled_at": stamp}


def gh(*args: str, retry_transient: bool = False) -> bytes:
    """Read GitHub metadata with an optional single retry for the weekly finalizer."""
    for timeout in (60, 15) if retry_transient else (60,):
        try:
            run = subprocess.run(["gh", *args], capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            if not retry_transient:
                raise
            continue
        if run.returncode == 0:
            return run.stdout
        error = _GH_HTTP_ERROR.fullmatch(run.stderr.strip())
        status = int(error[1] or error[2]) if error else None
        if status == 410:
            raise ResourceGone("actions_metadata_or_download_refused")
        if status not in _RETRYABLE_GH_STATUSES:
            break
    raise Refusal("actions_metadata_or_download_refused")


def first_attempt(run: dict[str, Any], fetch: Callable[..., bytes]) -> dict[str, Any]:
    """Recover original metadata when the run listing points to a later attempt."""
    run_id, attempt = run["id"], run["run_attempt"]
    if type(run_id) is not int or run_id <= 0 or type(attempt) is not int or attempt < 1:
        raise Refusal("run_provenance_refused")
    if attempt == 1:
        return run
    original: dict[str, Any] = json.loads(
        fetch("api", f"repos/{REPOSITORY}/actions/runs/{run_id}/attempts/1")
    )
    identity = ("id", "event", "workflow_id", "head_branch", "head_sha", "created_at")
    if (
        not isinstance(original, dict)
        or type(original.get("run_attempt")) is not int
        or original["run_attempt"] != 1
        or any(original.get(key) != run[key] for key in identity)
    ):
        raise Refusal("first_attempt_provenance_refused")
    return original


def archive_files(raw: bytes) -> dict[str, bytes]:
    """Validate a tiny flat receipt archive without extracting paths or links."""
    if len(raw) > 4_194_304:
        raise Refusal("artifact_size_refused")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = [entry.filename for entry in archive.infolist()]
        if len(names) != len(set(names)) or set(names) - FILES or "SHA256SUMS" not in names:
            raise Refusal("artifact_inventory_refused")
        if any(
            entry.file_size > 1_048_576
            or stat.S_ISLNK(entry.external_attr >> 16)
            or entry.flag_bits & 1
            or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            for entry in archive.infolist()
        ):
            raise Refusal("artifact_member_refused")
        files = {name: archive.read(name) for name in names}
    expected = {}
    for line in files["SHA256SUMS"].decode().splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  reports/private-read-study/([a-z-]+\.json)", line)
        if not match or match[2] in expected:
            raise Refusal("artifact_manifest_refused")
        expected[match[2]] = match[1]
    if set(expected) != set(files) - {"SHA256SUMS"} or any(
        hashlib.sha256(files[name]).hexdigest() != digest for name, digest in expected.items()
    ):
        raise Refusal("artifact_digest_refused")
    return files


def verify_slot_claims(report: dict[str, Any], start: datetime, end: datetime) -> dict[str, Any]:
    """Match each retained signed run to a claim in one immutable Git tree."""
    runs = report["observation_runs"]

    def api(path: str) -> Any:
        return json.loads(gh("api", f"repos/{REPOSITORY}/git/{path}"))

    try:
        ref = api(f"ref/{CLAIM_REF.removeprefix('refs/')}")
        commit = ref["object"]["sha"]
        if (
            ref["ref"] != CLAIM_REF
            or ref["object"]["type"] != "commit"
            or not re.fullmatch(r"[a-f0-9]{40}", commit)
        ):
            raise Refusal("claim_ledger_ref_refused")
        commit_data = api(f"commits/{commit}")
        tree_sha = commit_data["tree"]["sha"]
        if commit_data["sha"] != commit or not re.fullmatch(r"[a-f0-9]{40}", tree_sha):
            raise Refusal("claim_ledger_commit_refused")
        tree = api(f"trees/{tree_sha}")
        (directory,) = [entry for entry in tree["tree"] if entry["path"] == CLAIM_DIRECTORY]
        ledger_sha = directory["sha"]
        if (
            tree["sha"] != tree_sha
            or tree["truncated"] is not False
            or directory["type"] != "tree"
            or not re.fullmatch(r"[a-f0-9]{40}", ledger_sha)
        ):
            raise Refusal("claim_ledger_tree_refused")
        ledger = api(f"trees/{ledger_sha}")
        entries = {entry["path"]: entry for entry in ledger["tree"]}
        if (
            ledger["sha"] != ledger_sha
            or ledger["truncated"] is not False
            or len(entries) != len(ledger["tree"])
        ):
            raise Refusal("claim_ledger_inventory_refused")
    except (KeyError, OSError, TypeError, ValueError, subprocess.TimeoutExpired):
        return {
            "status": "unavailable",
            "verified_receipts": 0,
            "unverified_slots": sorted({run["hourly_slot"] for run in runs}),
        }

    unverified = []
    for run in runs:
        slot = run["hourly_slot"]
        scheduled = (start + slot * HOUR + timedelta(minutes=SLOT_MINUTE)).strftime(FORMAT)
        message = observation_message(
            start, end, report["policy_sha256"], report["host_sha256"], scheduled
        )
        filename = hashlib.sha256(message).hexdigest() + ".json"
        # Match the exact JSON bytes written by admission, including the key order.
        payload = json.dumps({"run_id": run["id"], "scheduled_at": scheduled}).encode()
        blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload, usedforsecurity=False)
        entry = entries.get(filename, {})
        if (entry.get("type"), entry.get("mode"), entry.get("sha"), entry.get("size")) != (
            "blob",
            "100644",
            blob.hexdigest(),
            len(payload),
        ):
            unverified.append(slot)
    return {
        "status": "mismatch" if unverified else "verified",
        "ledger_commit": commit,
        "ledger_tree": ledger_sha,
        "verified_receipts": len(runs) - len(unverified),
        "unverified_slots": sorted(set(unverified)),
    }


def bound_setup_references(
    report: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Select verified setup receipts for this exact observation window."""
    binding = {
        key: report[key] for key in ("starts_at", "expires_at", "policy_sha256", "host_sha256")
    }
    candidates = []
    for path in sorted(SETUP_EVIDENCE.glob("restart-*/observer-target.json")):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        try:
            raw = path.read_bytes()
            target = json.loads(raw)
        except (OSError, ValueError):
            continue
        if isinstance(target, dict) and all(
            target.get(key) == value for key, value in binding.items()
        ):
            candidates.append((path, raw, target))

    if len(candidates) != 1:
        return {"status": "ambiguous" if candidates else "missing"}, {}

    path, raw, target = candidates[0]
    plan_path = path.with_name("plans.json")
    manifest_path = path.with_name("SHA256SUMS")
    try:
        if plan_path.is_symlink() or manifest_path.is_symlink():
            raise Refusal("setup_reference_symlink_refused")
        references = {path.name: raw, plan_path.name: plan_path.read_bytes()}
        manifest = manifest_path.read_bytes()
        for name, contents in references.items():
            matches = re.findall(
                rb"^([a-f0-9]{64})  " + re.escape(name.encode()) + rb"$", manifest, re.M
            )
            if matches != [hashlib.sha256(contents).hexdigest().encode()]:
                raise Refusal("setup_reference_digest_refused")

        plans = json.loads(references[plan_path.name])
        if (
            target.get("issue") != 290
            or target.get("status") != "passed"
            or not isinstance(plans, dict)
            or plans.get("issue") != 290
            or plans.get("status") != "passed"
            or plans.get("policy_sha256") != binding["policy_sha256"]
            or plans.get("select_only_plans_verified") is not True
            or plans.get("measurement_samples") != 0
            or plans.get("response_bodies_retained") is not False
            or not isinstance(plans.get("plans"), list)
            or not plans["plans"]
        ):
            raise Refusal("setup_reference_binding_refused")
    except (OSError, ValueError):
        return {"status": "refused"}, {}

    return {
        "status": "matched",
        "setup_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "query_plan_shapes": len(plans["plans"]),
    }, references


def quantiles(values: list[int]) -> dict[str, int] | None:
    if not values:
        return None
    ordered = sorted(values)
    return {"n": len(values)} | {
        name: ordered[math.ceil(fraction * len(values)) - 1]
        for name, fraction in (("p50", 0.5), ("p95", 0.95), ("p99", 0.99))
    }


def _validate_observation(
    meta: dict[str, Any],
    receipt: dict[str, Any],
    env: dict[str, str],
    start: datetime,
    end: datetime,
) -> tuple[datetime, int, str]:
    if (
        meta["head_branch"] != "main"
        or meta["run_attempt"] != 1
        or not re.fullmatch(r"[a-f0-9]{40}", meta["head_sha"])
        or receipt.get("scope") != "separate_portfolio_study290_observation"
        or receipt.get("schema_version") != 2
        or receipt.get("host_sha256") != env["STUDY_DEPLOYMENT_HOST_SHA256"]
        or receipt.get("policy_sha256") != env["STUDY_POLICY_SHA256"]
        or receipt.get("response_bodies_retained") is not False
        or receipt.get("database_credentials_in_probe") is not False
    ):
        raise Refusal("observation_identity_or_provenance_refused")
    stamp = datetime.fromisoformat(receipt["observed_at"])
    slot = receipt["hourly_slot"]
    if (
        stamp.utcoffset() != timedelta(0)
        or not start <= stamp < end
        or type(slot) is not int
        or slot != int((stamp - start).total_seconds() // 3600)
    ):
        raise Refusal("observation_window_refused")
    if meta["event"] == "workflow_dispatch":
        try:
            active_slot(start, end, receipt["scheduled_at"], stamp)
        except (AdmissionError, KeyError, TypeError):
            raise Refusal("signed_observation_slot_refused") from None

    lifecycle = receipt.get("database_lifecycle", {})
    if not isinstance(lifecycle, dict) or not isinstance(
        database := lifecycle.get("cohort", "unobserved"), str
    ):
        raise Refusal("database_cohort_refused")
    samples = receipt["samples"]
    if not isinstance(samples, list) or len(samples) not in (1, 2):
        raise Refusal("sample_count_refused")
    for sample, phase in zip(samples, ("first", "paired"), strict=False):
        if not isinstance(sample, dict) or sample.get("phase") != phase:
            raise Refusal("sample_phase_refused")
        if sample.get("route") != ROUTES[slot % 4]:
            raise Refusal("rotating_route_refused")
        if not isinstance(sample.get("edge_cache"), str) or not isinstance(
            sample.get("status"), str
        ):
            raise Refusal("sample_outcome_refused")
        platform = sample.get("platform_start_type")
        if not isinstance(platform, str) or platform not in {"cold", "warm", "unobserved"}:
            raise Refusal("platform_cohort_refused")
        provider = sample.get("provider_trace", {})
        if not isinstance(provider, dict):
            raise Refusal("platform_attribution_refused")
        if platform != "unobserved" and (
            provider.get("status") != "passed" or provider.get("classification") != platform
        ):
            raise Refusal("platform_attribution_refused")
        timings = sample.get("origin_timing")
        if timings is not None and (
            not isinstance(timings, dict)
            or not isinstance(timings.get("process", "unobserved"), str)
        ):
            raise Refusal("numeric_timing_refused")
        if sample["status"] == "passed":
            if (
                type(sample.get("http_elapsed_us")) is not int
                or not 0 <= sample["http_elapsed_us"] <= MAX_HTTP_ELAPSED_US
                or not isinstance(timings, dict)
                or not set(ORIGIN_TIMINGS) <= timings.keys()
                or any(
                    type(v) is not int or not 0 <= v <= MAX_ORIGIN_TIMING_US
                    for k, v in timings.items()
                    if k != "process"
                )
            ):
                raise Refusal("numeric_timing_refused")
        elif not isinstance(sample.get("reason", "unclassified"), str):
            raise Refusal("sample_outcome_refused")
    return stamp, slot, database


def summarize(
    records: list[dict[str, Any]], env: dict[str, str], now: datetime, baseline: dict[str, Any]
) -> dict[str, Any]:
    start, end = window(env)
    event = observation_event(env.get("STUDY_DELIVERY_MODE", ""))
    slots: dict[int, list[int]] = defaultdict(list)
    groups: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    failures: Counter[str] = Counter()
    dates: set[str] = set()
    attempts = errors = 0
    source_commits: set[str] = set()
    edge_counts: Counter[str] = Counter()
    platform_counts: Counter[str] = Counter()
    database_counts: Counter[str] = Counter()
    trace_counts: Counter[str] = Counter()
    workflow_counts: Counter[str] = Counter()
    observation_runs: list[dict[str, Any]] = []
    degraded_pairs = 0
    pair_starts: list[datetime] = []
    for record in records:
        meta, receipt = record["run"], record["receipt"]
        if meta["event"] != event:
            continue
        stamp, slot, database = _validate_observation(meta, receipt, env, start, end)
        slots[slot].append(meta["id"])
        pair_starts.append(stamp)
        degraded_pairs += receipt.get("status") == "degraded"
        conclusion = meta.get("conclusion")
        if conclusion not in {"success", "failure", "cancelled", "timed_out"}:
            conclusion = "unobserved"
        workflow_counts[conclusion] += 1
        observation_runs.append(
            {
                "id": meta["id"],
                "hourly_slot": slot,
                "event": event,
                "head_branch": meta["head_branch"],
                "head_sha": meta["head_sha"],
                "run_attempt": meta["run_attempt"],
                "conclusion": conclusion,
            }
        )
        dates.add(stamp.date().isoformat())
        source_commits.add(meta["head_sha"])
        database_counts[database] += 1
        for sample in receipt["samples"]:
            attempts += 1
            passed = sample["status"] == "passed"
            errors += not passed
            if not passed:
                failures[sample.get("reason", "unclassified")] += 1
            provider = sample.get("provider_trace", {})
            trace_status = provider.get("status")
            trace_counts[
                trace_status if trace_status in ("passed", "refused") else "unobserved"
            ] += 1
            platform = sample["platform_start_type"]
            platform_counts[platform] += 1
            edge_counts[sample["edge_cache"]] += 1
            process = (sample.get("origin_timing") or {}).get("process", "unobserved")
            # Keep code, route, phase, edge, platform, DB state and process apart.
            key = (
                meta["head_sha"],
                sample["route"],
                sample["phase"],
                sample["edge_cache"],
                platform,
                database,
                process,
            )
            groups[key].append(sample)
    cohorts = []
    for group_key, samples in sorted(groups.items()):
        good = [sample for sample in samples if sample["status"] == "passed"]
        metrics = {"http_elapsed_us": quantiles([x["http_elapsed_us"] for x in good])}
        for metric in ORIGIN_TIMINGS:
            metrics[metric] = quantiles([x["origin_timing"][metric] for x in good])
        cohorts.append(
            dict(
                zip(
                    (
                        "collector_commit",
                        "route",
                        "phase",
                        "edge_cache",
                        "platform",
                        "database_pair_cohort",
                        "process",
                    ),
                    group_key,
                    strict=True,
                )
            )
            | {
                "attempts": len(samples),
                "errors": len(samples) - len(good),
                "error_rate": (len(samples) - len(good)) / len(samples),
                "quantiles_us": metrics,
            }
        )
    missing = sorted(set(range(168)) - set(slots))
    duplicates = {str(slot): ids for slot, ids in sorted(slots.items()) if len(ids) > 1}
    elapsed = now >= end
    # Completion here describes collection coverage, never automatic issue closure.
    complete = elapsed and not missing and not duplicates and attempts == 336
    return {
        "schema_version": 1,
        "scope": "portfolio_study290_final_report",
        "status": "coverage_complete" if complete else "incomplete",
        "starts_at": start.isoformat(),
        "expires_at": end.isoformat(),
        "generated_at": now.isoformat(),
        "window_hours": 168,
        "window_elapsed": elapsed,
        "observed_utc_date_count": len(dates),
        "first_pair_started_at": min(pair_starts).isoformat() if pair_starts else None,
        "last_pair_started_at": max(pair_starts).isoformat() if pair_starts else None,
        "pair_start_span_seconds": (max(pair_starts) - min(pair_starts)).total_seconds()
        if pair_starts
        else None,
        "host_sha256": env["STUDY_DEPLOYMENT_HOST_SHA256"],
        "policy_sha256": env["STUDY_POLICY_SHA256"],
        "expected_pairs": 168,
        "expected_measurement_requests": 336,
        "observed_pairs": sum(len(ids) for ids in slots.values()),
        "actual_http_attempts": attempts,
        "http_or_contract_errors": errors,
        "attempt_error_rate": errors / attempts if attempts else None,
        "failure_reasons": dict(failures),
        "platform_trace_status_counts": dict(trace_counts),
        "degraded_observation_pairs": degraded_pairs,
        "workflow_conclusion_counts": dict(workflow_counts),
        "edge_cache_counts": dict(edge_counts),
        "edge_hit_count": edge_counts["HIT"],
        "platform_counts": dict(platform_counts),
        "database_pair_counts": dict(database_counts),
        "acceptance_automatically_asserted": False,
        "missing_slots": missing,
        "duplicate_slots": duplicates,
        "utc_dates": sorted(dates),
        "collector_commits": sorted(source_commits),
        "observation_runs": sorted(
            observation_runs, key=lambda run: (run["hourly_slot"], run["id"])
        ),
        "manual_setup_runs_included": False,
        "application_requests_by_finalizer": 0,
        "percentile_method": "nearest_rank_successful_requests_only_with_n",
        "cohorts": cohorts,
        "local_native_reference": {
            "environment": baseline["environment"],
            "quantiles_us": baseline["quantiles_us"],
            "total_samples": baseline["total_native_read_samples"],
            "query_plan_shapes": len(baseline["local_select_only_query_plans"]),
        },
        "comparison_limits": [
            "Native local Unix-socket timings exclude HTTP, TLS and provider startup; never pool them with hosted latency.",
            "Database resume attribution is pair-level endpoint state, not an exact per-request resume timestamp.",
            "Private no-store routes do not intentionally exercise edge hits; report zero observed hits explicitly.",
            "Preparation CPU remains in HTTP/lifecycle time; bootstrap cache state is not separately reported.",
            "Small per-cohort tail samples are descriptive and do not justify an SLO or alert threshold.",
            "An elapsed policy window is not proof of seven days of observations; HTTP/contract errors exclude separate trace and workflow failures.",
        ],
        "slo_established": False,
        "issue_closed": False,
        "response_bodies_retained": False,
        "database_credentials_in_finalizer": False,
    }


def markdown(report: dict[str, Any]) -> str:
    setup = report.get("window_setup_evidence", {"status": "missing"})
    setup_text = (
        f"The setup receipts include {setup['query_plan_shapes']} query shapes matched to this window."
        if setup["status"] == "matched"
        else f"Setup receipts matching this window are unavailable ({setup['status']})."
    )
    lines = [
        "# Issue 290: hosted read observation",
        "",
        f"Collection status: **{report['status']}**. Fixed window: {report['starts_at']} through {report['expires_at']}.",
        "",
        f"Observed {report['observed_pairs']}/168 scheduled pairs and {report['actual_http_attempts']}/336 modeled requests; {report['http_or_contract_errors']} HTTP/contract errors. Manual setup runs are excluded.",
        f"Actual observations cover {report['observed_utc_date_count']} UTC dates, from {report['first_pair_started_at']} through {report['last_pair_started_at']} (pair-start span: {report['pair_start_span_seconds']} seconds). The policy window elapsing does not fill missing observations.",
        f"Platform trace statuses: {report['platform_trace_status_counts']}; degraded pairs: {report['degraded_observation_pairs']}; workflow conclusions: {report['workflow_conclusion_counts']}. These are separate from HTTP/contract errors.",
        f"Missing slots: {report['missing_slots']}. Duplicate slots: {report['duplicate_slots']}.",
        setup_text,
    ]
    if claims := report.get("slot_claim_verification"):
        lines.append(
            f"The claim ledger verified {claims['verified_receipts']} signed receipts. "
            f"Verification status is **{claims['status']}**. "
            f"Unverified slots: {claims['unverified_slots']}."
        )
    lines += [
        "The JSON maps each observation run ID to its hourly slot and collector revision. The corresponding receipt is under that run ID in the evidence packet.",
        "",
        "Successful hosted HTTP latency (milliseconds, nearest-rank; each row retains its own sample count):",
        "",
        "| Collector | Route | Phase | Edge | Provider | Database pair | Process | N | p50 | p95 | p99 | HTTP/contract errors |",
        "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["cohorts"]:
        q = row["quantiles_us"]["http_elapsed_us"]
        values = (
            [str(q["n"]), *(f"{q[key] / 1000:.3f}" for key in ("p50", "p95", "p99"))]
            if q
            else ["0", "—", "—", "—"]
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    row["collector_commit"][:7],
                    row["route"],
                    row["phase"],
                    row["edge_cache"],
                    row["platform"],
                    row["database_pair_cohort"],
                    row["process"],
                    *values,
                    f"{row['errors']}/{row['attempts']} ({row['error_rate']:.1%})",
                ]
            )
            + " |"
        )
    if benchmark := report.get("original_sqlite_reference"):
        lines += [
            "",
            f"Original #289 local SQLite benchmark ({benchmark['date']}, after optimization). Compare only with the hosted performance route above.",
            "",
            "| Performance series | N | p50 (ms) | p95 (ms) | p99 (ms) | Exceptions |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for series in benchmark["series"]:
            timings = [
                f"{series[key]:.3f}" if series[key] is not None else "—"
                for key in ("p50_ms", "p95_ms", "p99_ms")
            ]
            rate = series["exception_rate"]
            errors = (
                f"{series['exceptions']}/{series['samples']} ({rate:.1%})"
                if rate is not None
                else "—"
            )
            lines.append(
                "| "
                + " | ".join([series["label"], str(series["samples"]), *timings, errors])
                + " |"
            )
        lines += ["", *("- " + limit for limit in benchmark["comparison_limits"])]
    lines += [
        "",
        "The JSON retains preparation, connection, integrity, service, snapshot and lifecycle distributions separately. Preparation CPU is included in HTTP/lifecycle latency.",
        "",
        "Local native reference (milliseconds; Unix socket without HTTP/TLS, separate from the hosted rows):",
        "",
        "| Route | Service p50 | Service p95 | Service p99 | N |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for route, metrics in report["local_native_reference"]["quantiles_us"].items():
        q = metrics["service"]
        lines.append(
            f"| {route} | {q['p50'] / 1000:.3f} | {q['p95'] / 1000:.3f} | {q['p99'] / 1000:.3f} | {q['n']} |"
        )
    lines += [
        "",
        *("- " + limit for limit in report["comparison_limits"]),
        "",
        "No SLO/alert threshold is established and no issue is automatically closed. Review coverage, attribution, errors and the retained safe query plans before deciding whether the acceptance criteria are met.",
        "",
    ]
    return "\n".join(lines)


def list_study_runs(
    start: datetime, end: datetime, event: str, fetch: Callable[..., bytes]
) -> list[dict[str, Any]]:
    # GitHub's filtered run index can lag behind this workflow's unfiltered feed.
    # Check window and provenance locally before looking up any artifacts.
    selected = []
    seen = set()
    previous = None
    for page in range(1, 6):
        raw = fetch(
            "api",
            "--method",
            "GET",
            f"repos/{REPOSITORY}/actions/workflows/{WORKFLOW}/runs",
            "-f",
            "per_page=100",
            "-f",
            f"page={page}",
        )
        runs = json.loads(raw)["workflow_runs"]
        for run in runs:
            run_id = run["id"]
            created = datetime.fromisoformat(run["created_at"])
            if (
                type(run_id) is not int
                or run_id <= 0
                or run_id in seen
                or created.utcoffset() != timedelta(0)
                or (previous is not None and created > previous)
            ):
                raise Refusal("run_listing_order_or_identity_refused")
            seen.add(run_id)
            previous = created
            if start <= created < end and run["event"] == event and run["head_branch"] == "main":
                selected.append(run)
        if len(runs) < 100 or (previous is not None and previous < start):
            return selected
    raise Refusal("run_listing_bound_exceeded")


def collect(
    env: dict[str, str], destination: Path
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    start, end = window(env)
    event = observation_event(env.get("STUDY_DELIVERY_MODE", ""))
    fetch = partial(gh, retry_transient=True)
    records, missing = [], []
    for listed in list_study_runs(start, end, event, fetch):
        run = first_attempt(listed, fetch)
        name = f"private-read-study-{run['id']}-1"
        artifacts = json.loads(
            fetch("api", f"repos/{REPOSITORY}/actions/runs/{run['id']}/artifacts?per_page=100")
        )["artifacts"]
        match = [a for a in artifacts if a["name"] == name and not a["expired"]]
        raw_archive = None
        if len(match) == 1:
            with suppress(ResourceGone):
                raw_archive = fetch(
                    "api", f"repos/{REPOSITORY}/actions/artifacts/{match[0]['id']}/zip"
                )
        if raw_archive is None:
            missing.append(
                {
                    "run_id": run["id"],
                    "conclusion": run["conclusion"],
                    "reason": "retained_artifact_missing",
                }
            )
            continue
        try:
            files = archive_files(raw_archive)
            receipt_name = (
                "correlated-observation.json"
                if "correlated-observation.json" in files
                else "observation.json"
            )
            receipt = json.loads(files[receipt_name])
            if not isinstance(receipt, dict):
                raise Refusal("artifact_receipt_refused")
            if receipt.get("scope") == "separate_portfolio_study290_observation":
                _validate_observation(run, receipt, env, start, end)
        except (KeyError, TypeError, ValueError, RecursionError, zipfile.BadZipFile, zlib.error):
            missing.append(
                {
                    "run_id": run["id"],
                    "conclusion": run["conclusion"],
                    "reason": "retained_artifact_invalid",
                }
            )
            continue
        directory = destination / str(run["id"])
        directory.mkdir(mode=0o700)
        for filename, contents in files.items():
            (directory / filename).write_bytes(contents)
        if receipt.get("scope") != "separate_portfolio_study290_observation":
            missing.append(
                {
                    "run_id": run["id"],
                    "conclusion": run["conclusion"],
                    "reason": "observation_not_admitted",
                }
            )
            continue
        meta = {
            key: run[key]
            for key in ("id", "event", "head_branch", "head_sha", "run_attempt", "conclusion")
        }
        records.append({"run": meta, "receipt": receipt})
    return records, missing


def original_sqlite_reference(benchmark: dict[str, Any]) -> dict[str, Any]:
    after = benchmark["after"]
    environment = benchmark["environment"]
    cold_samples = environment["cold_interval_samples"]
    cold_exceptions = after["performance_cold_interval_errors"]
    return {
        "date": benchmark["date"],
        "scope": benchmark["scope"],
        "hosted_route_for_context": "performance",
        "environment": environment,
        "series": [
            {
                "label": "Bootstrap cache cleared",
                "samples": cold_samples,
                "p50_ms": after["performance_cold_interval_p50_ms"],
                "p95_ms": after["performance_cold_interval_p95_ms"],
                "p99_ms": None,
                "exceptions": cold_exceptions,
                "exception_rate": cold_exceptions / cold_samples,
            },
            {
                "label": "Bootstrap cache warm",
                "samples": environment["warm_samples_per_route"],
                "p50_ms": after["performance_warm_p50_ms"],
                "p95_ms": None,
                "p99_ms": None,
                "exceptions": None,
                "exception_rate": None,
            },
        ],
        "comparison_limits": [
            "The archive reports local performance timings only. Dashes indicate unreported statistics, including p99 and warm exception counts.",
            "Clearing the local bootstrap cache measures interval computation. Hosted startup, edge, and database-resume labels measure different events.",
            "SQLite ran sequentially in process on synthetic rows. Its interval p95 uses interpolation and its exceptions count differs from hosted HTTP/contract errors.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir", type=Path)
    mode.add_argument("--wait-for-final-observation", action="store_true")
    args = parser.parse_args()
    env = dict(os.environ)
    try:
        start, end = window(env)
        now = datetime.now(UTC)
        if args.wait_for_final_observation:
            if final_observation_claimed(env, start, end, now):
                remaining = (end + CLOSEOUT_GRACE - datetime.now(UTC)).total_seconds()
                if remaining > 0:
                    sleep(remaining)
                print("ready=true")
            return 0
        if now < end + CLOSEOUT_GRACE:
            print(json.dumps({"status": "collecting", "application_requests": 0}))
            return 0
        os.umask(0o077)
        args.output_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
        records, missing = collect(env, args.output_dir)
        if BASELINE.is_symlink() or ORIGINAL_BENCHMARK.is_symlink():
            raise Refusal("reference_symlink_refused")
        baseline = BASELINE.read_bytes()
        benchmark = ORIGINAL_BENCHMARK.read_bytes()
        report = summarize(records, env, now, json.loads(baseline))
        report["original_sqlite_reference"] = original_sqlite_reference(json.loads(benchmark))
        report["runs_without_valid_observation"] = missing
        if missing:
            report["status"] = "incomplete"
        if env.get("STUDY_DELIVERY_MODE") == "cloudflare":
            claims = verify_slot_claims(report, start, end)
            report["slot_claim_verification"] = claims
            if claims["status"] != "verified":
                report["status"] = "incomplete"
        references = args.output_dir / "references"
        references.mkdir(mode=0o700)
        report["window_setup_evidence"], matched = bound_setup_references(report)
        reference_files = {
            BASELINE.name: baseline,
            ORIGINAL_BENCHMARK.name: benchmark,
        } | matched
        for name, contents in reference_files.items():
            (references / name).write_bytes(contents)
        report["reference_sha256"] = {
            name: hashlib.sha256(contents).hexdigest() for name, contents in reference_files.items()
        }
        (args.output_dir / "summary.json").write_bytes(canonical(report) + b"\n")
        (args.output_dir / "summary.md").write_text(markdown(report))
        # The caller validates redaction before either upload or stop action.
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with Path(output).open("a") as stream:
                stream.write("finished=true\n")
                stream.write(f"starts_at={start.strftime(FORMAT)}\n")
                stream.write(f"expires_at={end.strftime(FORMAT)}\n")
                stream.write(f"policy_sha256={env['STUDY_POLICY_SHA256']}\n")
                stream.write(f"host_sha256={env['STUDY_DEPLOYMENT_HOST_SHA256']}\n")
        print(
            json.dumps(
                {"status": report["status"], "application_requests": 0, "issue_closed": False}
            )
        )
        return 0
    except Exception as error:
        print(
            json.dumps(
                {
                    "status": "refused",
                    "reason": str(error) if isinstance(error, Refusal) else "finalization_failed",
                    "values_withheld": True,
                }
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
