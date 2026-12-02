"""Replay a fixed-cohort liquidity screen from independently reviewed archive inputs."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from fractions import Fraction
from typing import Any

import pandas_market_calendars as mcal

from edgar_moe.data.historical_identity import instant, valid_cusip
from edgar_moe.data.historical_successor_identity import SOURCE_ROSTER_SHA256
from edgar_moe.data.refresh import UniverseMember
from edgar_moe.data.universe import screen_liquid_universe
from edgar_moe.utils.time import NEW_YORK

_SYMBOL = re.compile(r"[A-Z][A-Z0-9.-]{0,14}")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,100}")
_ANCHORED = {"pre_cutoff_SEC_identity_anchored", "pre_cutoff_FDIC_SEC_identity_anchored"}
_TAPES = {"A", "B", "C"}
# Source commitments are retained in ops/issue292/sec-ticker-boundaries-20261201.json
# and ops/issue292/sec-delisting-notices-20261201.json.
_FIXED_TICKER_CHANGES = {
    "WTW": ("WLTW", date(2022, 1, 10)),
    "PARA": ("VIAC", date(2022, 2, 17)),
    "BALL": ("BLL", date(2022, 5, 10)),
    "META": ("FB", date(2022, 6, 9)),
    "ELV": ("ANTM", date(2022, 6, 28)),
    "GEN": ("NLOK", date(2022, 11, 8)),
}
# Exclude when-issued intervals even when they share the regular-way CUSIP.
# See ops/issue292/sec-common-registrations-20261202.json.
_FIXED_FIRST_REGULAR_SESSIONS = {
    "CEG": date(2022, 2, 2),
    "WBD": date(2022, 4, 11),
}
# The primary listing determines the consolidated tape for these issuers.
# See ops/issue292/primary-listing-tapes-20261202.json.
_FIXED_PRIMARY_TAPES = {"CBOE": "B", "FDS": "A", "VZ": "A"}
_FIXED_TAPE_LOOKBACK_START = date(2022, 8, 30)
_EVERGY_TRANSFER = date(2022, 12, 28)
# Independent boundaries and the rejected archive date are documented in
# ops/issue292/sec-split-boundaries-20261202.json and dolt-split-crosscheck-20261202.json.
_FIXED_SPLITS = {
    "CPRT": (date(2022, 11, 4), Fraction(2)),
    "TECH": (date(2022, 11, 30), Fraction(4)),
}
_REFUTED_SPLIT = ("CPRT", date(2022, 10, 5))


def _date(value: Any) -> date:
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None:
        raise ValueError("historical_market_invalid_date")
    return date.fromisoformat(value)


def _number(value: Any, *, minimum: float, inclusive: bool = False) -> bool:
    return (
        type(value) in (int, float)
        and abs(value) <= 1e20
        and math.isfinite(value)
        and (value >= minimum if inclusive else value > minimum)
    )


@dataclass(frozen=True)
class Listing:
    cusip: str
    symbol: str
    start: date
    end: date
    tape: str | None

    def includes(self, session: date) -> bool:
        return self.start <= session < self.end


def _cohort(identity: dict[str, Any], cutoff: datetime) -> dict[str, UniverseMember]:
    cohort: dict[str, UniverseMember] = {}
    resolved: dict[str, dict[str, Any]] = {}
    for result in identity["results"]:
        key = result["snapshot_member_key"]
        if key in resolved or result["status"] not in _ANCHORED:
            raise ValueError("historical_market_incomplete_identity_replay")
        resolved[key] = result["anchor"]
    seen_symbols: set[str] = set()
    for source in identity["binding"]["members"]:
        anchor = resolved.pop(source["snapshot_member_key"], None)
        if anchor is None:
            raise ValueError("historical_market_incomplete_identity_replay")
        security_id = anchor["security_id"]
        symbol = source["symbol_at_snapshot"]
        if (
            not isinstance(security_id, str)
            or not security_id.startswith("cusip:")
            or not valid_cusip(security_id[6:])
            or security_id[6:] in cohort
            or not isinstance(symbol, str)
            or _SYMBOL.fullmatch(symbol) is None
            or symbol in seen_symbols
            or instant(anchor["available_by"]) > cutoff
            or anchor["issuer_cik"] != source["cik"]
            or anchor["symbol_at_cutoff"] != symbol
        ):
            raise ValueError("historical_market_identity_mismatch")
        cohort[security_id[6:]] = UniverseMember(
            cik=source["cik"], symbol=symbol, security_id=security_id
        )
        seen_symbols.add(symbol)
    if not cohort or resolved or len(cohort) != identity["binding"]["source_count"]:
        raise ValueError("historical_market_incomplete_identity_replay")
    return cohort


def _disjoint(periods: list[Listing]) -> None:
    periods.sort(key=lambda period: period.start)
    if any(
        previous.end > current.start
        for previous, current in zip(periods, periods[1:], strict=False)
    ):
        raise ValueError("historical_market_overlapping_listing_intervals")


def _listing_intervals(
    raw: Any,
    cohort: dict[str, UniverseMember],
    archive_release: datetime,
    screen_date: date,
    *,
    require_tape: bool,
) -> dict[str, list[Listing]]:
    if not isinstance(raw, list) or not len(cohort) <= len(raw) <= 10 * len(cohort):
        raise ValueError("historical_market_listing_count")
    by_security: dict[str, list[Listing]] = defaultdict(list)
    by_symbol: dict[str, list[Listing]] = defaultdict(list)
    fields = {
        "archive_security_id",
        "cusip",
        "symbol",
        "valid_from",
        "valid_before",
        "available_by",
    }
    if require_tape:
        fields.add("listing_tape")
    for row in raw:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("historical_market_listing_fields")
        archive_id, cusip, symbol = (row[k] for k in ("archive_security_id", "cusip", "symbol"))
        tape = row.get("listing_tape")
        if require_tape and (not isinstance(tape, str) or tape not in _TAPES):
            raise ValueError("historical_market_invalid_listing_tape")
        start = _date(row["valid_from"])
        end = date.max if row["valid_before"] is None else _date(row["valid_before"])
        if (
            not isinstance(archive_id, str)
            or _ID.fullmatch(archive_id) is None
            or not isinstance(cusip, str)
            or cusip not in cohort
            or not isinstance(symbol, str)
            or _SYMBOL.fullmatch(symbol) is None
            or not start < end
            or start > screen_date
            or instant(row["available_by"]) > archive_release
        ):
            raise ValueError("historical_market_invalid_or_late_listing")
        period = Listing(cusip, symbol, start, end, tape)
        by_security[archive_id].append(period)
        by_symbol[symbol].append(period)
    for periods in by_symbol.values():
        _disjoint(periods)
    matched: set[str] = set()
    for periods in by_security.values():
        _disjoint(periods)
        current = [period for period in periods if period.includes(screen_date)]
        cusips = {period.cusip for period in periods}
        if len(current) != 1 or len(cusips) != 1:
            raise ValueError("historical_market_ambiguous_security_continuity")
        issuer = current[0]
        if issuer.cusip in matched or issuer.symbol != cohort[issuer.cusip].symbol:
            raise ValueError("historical_market_cutoff_listing_mismatch")
        matched.add(issuer.cusip)
    if matched != set(cohort):
        raise ValueError("historical_market_missing_listing")
    return by_security


def _verify_fixed_listing_history(
    symbol: str, periods: list[Listing], listing_days: set[date], *, require_tape: bool
) -> None:
    # The Jacobs successor kept J. The August 30 settlement label JXXXX
    # belongs to the predecessor CUSIP, whose stock had ceased trading.
    if symbol == "J" and any(period.symbol != symbol for period in periods):
        raise ValueError("historical_market_fixed_ticker_history_mismatch")

    if change := _FIXED_TICKER_CHANGES.get(symbol):
        previous, effective = change
        if any(
            not any(
                period.includes(day) and period.symbol == (previous if day < effective else symbol)
                for period in periods
            )
            for day in listing_days
        ):
            raise ValueError("historical_market_fixed_ticker_history_mismatch")

    first_session = _FIXED_FIRST_REGULAR_SESSIONS.get(symbol)
    if first_session is not None and any(period.start < first_session for period in periods):
        raise ValueError("historical_market_fixed_listing_predates_first_session")

    if not require_tape:
        return
    fixed_tape = _FIXED_PRIMARY_TAPES.get(symbol)
    if fixed_tape is None and symbol != "EVRG":
        return
    for day in listing_days:
        if symbol == "EVRG":
            expected_tape = "A" if day < _EVERGY_TRANSFER else "C"
        elif fixed_tape is not None and day >= _FIXED_TAPE_LOOKBACK_START:
            expected_tape = fixed_tape
        else:
            continue
        if not any(
            period.includes(day) and period.symbol == symbol and period.tape == expected_tape
            for period in periods
        ):
            raise ValueError("historical_market_fixed_listing_tape_mismatch")


def _split_factors(
    actions: Any,
    listings: dict[str, list[Listing]],
    cohort: dict[str, UniverseMember],
    sessions: set[date],
    lookback: date,
    archive_release: datetime,
    *,
    verify_fixed_history: bool,
) -> dict[str, dict[date, Fraction]]:
    if not isinstance(actions, list) or len(actions) > 10 * len(listings):
        raise ValueError("historical_market_invalid_split_actions")
    factors: dict[str, dict[date, Fraction]] = defaultdict(dict)
    fields = {
        "archive_security_id",
        "first_adjusted_session",
        "pre_split_shares",
        "post_split_shares",
        "available_by",
    }
    for action in actions:
        if not isinstance(action, dict) or set(action) != fields:
            raise ValueError("historical_market_invalid_split_actions")
        archive_id = action["archive_security_id"]
        day = _date(action["first_adjusted_session"])
        before, after = action["pre_split_shares"], action["post_split_shares"]
        periods = listings.get(archive_id) if isinstance(archive_id, str) else None
        if (
            not periods
            or day <= lookback
            or day not in sessions
            or not any(period.includes(day) for period in periods)
            or day in factors[archive_id]
            or instant(action["available_by"]) > archive_release
            or any(
                type(value) is not int or not 1 <= value <= 1_000_000 for value in (before, after)
            )
            or before == after
        ):
            raise ValueError("historical_market_unbound_duplicate_or_late_split")
        symbol = cohort[periods[0].cusip].symbol
        if verify_fixed_history and (symbol, day) == _REFUTED_SPLIT:
            raise ValueError("historical_market_fixed_split_mismatch")
        factors[archive_id][day] = Fraction(after, before)

    if verify_fixed_history:
        for archive_id, periods in listings.items():
            expected = _FIXED_SPLITS.get(cohort[periods[0].cusip].symbol)
            if expected is None:
                continue
            day, ratio = expected
            if day > lookback and day in sessions and factors.get(archive_id, {}).get(day) != ratio:
                raise ValueError("historical_market_fixed_split_mismatch")
    return factors


def _screen_bars(
    raw: Any,
    listings: dict[str, list[Listing]],
    cohort: dict[str, UniverseMember],
    lookback: date,
    archive_release: datetime,
    screen_date: date,
    *,
    require_tape: bool,
    verify_fixed_history: bool,
    use_raw_bars: bool,
    split_actions: Any,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    if not isinstance(raw, dict) or set(raw) != set(listings):
        raise ValueError("historical_market_incomplete_bar_inputs")
    by_symbol: dict[str, list[dict[str, Any]]] = {}
    calendar = mcal.get_calendar("NYSE")
    schedule = calendar.schedule(start_date=lookback, end_date=screen_date)
    factors = (
        _split_factors(
            split_actions,
            listings,
            cohort,
            {session.date() for session in schedule.index},
            lookback,
            archive_release,
            verify_fixed_history=verify_fixed_history,
        )
        if use_raw_bars
        else {}
    )
    closes = {
        session.date(): close.to_pydatetime()
        for session, close in schedule["market_close"].items()
        if close <= archive_release
    }
    listing_days = set(closes) | {screen_date}
    listed_closed_sessions = 0
    admitted_bar_sessions = 0
    candidates_missing_bar_sessions = 0
    adjusted_bar_sessions = 0
    close_field, volume_field = (
        ("unadjusted_close", "unadjusted_volume") if use_raw_bars else ("close", "volume")
    )
    fields = {"session", "symbol", "available_by", close_field, volume_field}
    if require_tape:
        fields.add("source_tape")
    for archive_id, periods in listings.items():
        symbol = cohort[periods[0].cusip].symbol
        if verify_fixed_history:
            _verify_fixed_listing_history(symbol, periods, listing_days, require_tape=require_tape)
        series = raw[archive_id]
        if not isinstance(series, list) or len(series) > (screen_date - lookback).days + 1:
            raise ValueError("historical_market_invalid_bar_count")
        days: set[date] = set()
        bars = []
        security_factors = factors.get(archive_id, {})
        for bar in series:
            if not isinstance(bar, dict) or set(bar) != fields:
                raise ValueError("historical_market_invalid_bar_fields")
            day, available = _date(bar["session"]), instant(bar["available_by"])
            close, volume = bar[close_field], bar[volume_field]
            if (
                day in days
                or day not in closes
                or not closes[day] <= available <= archive_release
                or not _number(close, minimum=0)
                or not _number(volume, minimum=0, inclusive=True)
                or not any(
                    period.includes(day)
                    and period.symbol == bar["symbol"]
                    and period.tape == bar.get("source_tape")
                    for period in periods
                )
            ):
                raise ValueError("historical_market_unbound_duplicate_or_late_bar")
            if security_factors:
                factor = math.prod(
                    ratio for effective, ratio in security_factors.items() if day < effective
                )
                if factor != 1:
                    adjusted_close = Fraction(close) / factor
                    adjusted_volume = Fraction(volume) * factor
                    if max(adjusted_close, adjusted_volume) > 1e20 or float(adjusted_close) == 0:
                        raise ValueError("historical_market_invalid_adjusted_bar")
                    close, volume = float(adjusted_close), float(adjusted_volume)
                    adjusted_bar_sessions += 1
            days.add(day)
            bars.append({"t": day.isoformat(), "c": close, "v": volume})
        by_symbol[symbol] = bars
        listed_sessions = sum(any(period.includes(day) for period in periods) for day in closes)
        listed_closed_sessions += listed_sessions
        admitted_bar_sessions += len(days)
        candidates_missing_bar_sessions += int(len(days) < listed_sessions)
    coverage = {
        "listed_closed_sessions": listed_closed_sessions,
        "admitted_bar_sessions": admitted_bar_sessions,
        "missing_bar_sessions": listed_closed_sessions - admitted_bar_sessions,
        "candidates_missing_bar_sessions": candidates_missing_bar_sessions,
    }
    if use_raw_bars:
        coverage["admitted_split_actions"] = sum(map(len, factors.values()))
        coverage["split_adjusted_bar_sessions"] = adjusted_bar_sessions
    return by_symbol, coverage


def replay_historical_screen(
    identity: dict[str, Any],
    listings: Any,
    bars: Any,
    policy: dict[str, Any],
    *,
    split_actions: Any = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    cutoff = instant(identity["binding"]["cutoff"])
    archive_release = instant(policy["source_available_by"])
    captured_at = instant(policy["source_captured_at"])
    if archive_release > cutoff or captured_at < archive_release:
        raise ValueError("historical_market_archive_release_chronology")
    screen_date = cutoff.astimezone(NEW_YORK).date()
    lookback = _date(policy["lookback_start"])
    cohort = _cohort(identity, cutoff)
    maximum, sessions, price = (
        policy["maximum_issuers"],
        policy["minimum_sessions"],
        policy["minimum_price"],
    )
    if (
        not 1 <= (screen_date - lookback).days <= 366
        or type(maximum) is not int
        or not 1 <= maximum <= len({member.cik for member in cohort.values()})
        or type(sessions) is not int
        or not 1 <= sessions <= (screen_date - lookback).days + 1
        or not _number(price, minimum=0)
    ):
        raise ValueError("historical_market_screen_policy")
    require_tape = policy.get("schema_version") in (3, 4)
    intervals = _listing_intervals(
        listings, cohort, archive_release, screen_date, require_tape=require_tape
    )
    successor_starts = {
        result["anchor"]["security_id"][6:]: _date(
            result["anchor"]["successor_evidence"]["effective_date"]
        )
        for result in identity["results"]
        if "successor_evidence" in result["anchor"]
    }
    if any(
        period.start < successor_starts.get(period.cusip, date.min)
        for periods in intervals.values()
        for period in periods
    ):
        raise ValueError("historical_market_listing_predates_successor")
    normalized, coverage = _screen_bars(
        bars,
        intervals,
        cohort,
        lookback,
        archive_release,
        screen_date,
        require_tape=require_tape,
        verify_fixed_history=identity["binding"].get("source_roster_sha256")
        == SOURCE_ROSTER_SHA256,
        use_raw_bars=policy.get("schema_version") == 4,
        split_actions=split_actions,
    )
    ranked, counts = screen_liquid_universe(
        list(cohort.values()),
        normalized,
        candidate_count=len(cohort),
        minimum_sessions=sessions,
        minimum_price=price,
        as_of=screen_date,
    )
    issuers: set[str] = set()
    selected: list[dict[str, Any]] = []
    counts["additional_share_class"] = 0
    for item in ranked:
        if item["cik"] in issuers:
            counts["additional_share_class"] += 1
            continue
        issuers.add(item["cik"])
        if len(selected) < maximum:
            selected.append(item | {"screen_liquidity_rank": len(selected) + 1})
    if not selected:
        raise ValueError("historical_market_empty_selection")
    counts["below_candidate_cutoff"] = len(issuers) - len(selected)
    counts["selected"] = len(selected)
    return selected, counts | coverage
