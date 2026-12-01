"""Resolve two documented security replacements in the December 2022 cohort."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup

from edgar_moe.data.historical_identity import instant, source_metadata, valid_cusip
from edgar_moe.utils.time import NEW_YORK

SOURCE_ROSTER_SHA256 = "9d9637f631c05d2bc4dbb3cb2d865ea44bc99bdb1bd047f7c2326f8e0554f1d6"
_MAX_SUBMISSION_BYTES = 2 * 1024**2
_HEADER = re.compile(rb"<SEC-HEADER>.*?</SEC-HEADER>", re.DOTALL)


@dataclass(frozen=True)
class SuccessorFiling:
    issuer_cik: str
    symbol: str
    effective_date: str
    accession: str
    form: str
    sha256: str
    cusip_pattern: str

    @property
    def filename(self) -> str:
        return f"successor-{self.accession}.txt"


_FILINGS = (
    SuccessorFiling(
        issuer_cik="0000034903",
        symbol="FRT",
        effective_date="2022-01-01",
        accession="0001193125-22-000302",
        form="8-K12B",
        sha256="284fe835a96117128ad2911998eae9a4853de7d7b80cd14e7d39c652dc8d8d97",
        cusip_pattern=(
            r"New FRT Common Shares will trade on the New York Stock Exchange.{1,400}?"
            r"under the new CUSIP number of ([0-9A-Z]{9})\b"
        ),
    ),
    SuccessorFiling(
        issuer_cik="0000052988",
        symbol="J",
        effective_date="2022-08-29",
        accession="0001193125-22-232264",
        form="8-K12G3",
        sha256="6d7541d3d2b2318f4fdddec4bbf56876b3edb3b674f31832ef08e3947ced7290",
        cusip_pattern=r"The new CUSIP number for the shares of common stock will be ([0-9A-Z]{6} [0-9A-Z]{3})\b",
    ),
)


def _successor(filing: SuccessorFiling, payload: bytes, cutoff: datetime) -> dict[str, Any]:
    if hashlib.sha256(payload).hexdigest() != filing.sha256:
        raise ValueError("historical_successor_filing_digest_mismatch")
    header = _HEADER.search(payload)
    if header is None:
        raise ValueError("historical_successor_missing_filing_header")
    raw_header = header[0]
    accepted = re.search(rb"<ACCEPTANCE-DATETIME>([0-9]{14})\b", raw_header)
    if (
        accepted is None
        or not re.search(rb"ACCESSION NUMBER:\s*" + filing.accession.encode() + rb"\b", raw_header)
        or not re.search(
            rb"CONFORMED SUBMISSION TYPE:\s*" + filing.form.encode() + rb"\b", raw_header
        )
        or not re.search(
            rb"CENTRAL INDEX KEY:\s*" + filing.issuer_cik.encode() + rb"\b", raw_header
        )
    ):
        raise ValueError("historical_successor_filing_header_mismatch")

    timestamp = datetime.strptime(accepted[1].decode(), "%Y%m%d%H%M%S").replace(tzinfo=NEW_YORK)
    metadata = source_metadata(
        {
            "cik": filing.issuer_cik,
            "form": filing.form,
            "accessionNumber": filing.accession,
            "acceptanceDateTime": timestamp.isoformat(),
        },
        cik=filing.issuer_cik,
        cutoff=cutoff,
        forms={filing.form},
    )
    primary = re.search(
        rb"<DOCUMENT>\s*<TYPE>" + filing.form.encode() + rb"\s.*?</DOCUMENT>",
        payload,
        re.DOTALL,
    )
    if primary is None:
        raise ValueError("historical_successor_primary_document_missing")
    text = " ".join(BeautifulSoup(primary[0], "html.parser").get_text(" ", strip=True).split())
    identifiers = re.findall(filing.cusip_pattern, text)
    if len(identifiers) != 1 or not valid_cusip(cusip := identifiers[0].replace(" ", "")):
        raise ValueError("historical_successor_common_cusip_refused")
    return metadata | {
        "effective_date": filing.effective_date,
        "source_sha256": filing.sha256,
        "successor_security_id": f"cusip:{cusip}",
    }


def reconcile_successor_identities(
    identity: dict[str, Any], read_submission: Callable[[str, int], bytes]
) -> dict[str, Any]:
    binding = identity["binding"]
    if binding.get("source_roster_sha256") != SOURCE_ROSTER_SHA256:
        return identity
    cutoff = instant(binding["cutoff"])
    filings = {(filing.issuer_cik, filing.symbol): filing for filing in _FILINGS}
    results = []
    for result in identity["results"]:
        anchor = result.get("anchor")
        filing = (
            filings.pop((anchor["issuer_cik"], anchor["symbol_at_cutoff"]), None)
            if anchor is not None
            else None
        )
        if filing is None:
            results.append(result)
            continue
        evidence = _successor(
            filing, read_submission(filing.filename, _MAX_SUBMISSION_BYTES), cutoff
        )
        corrected = anchor | {
            "security_id": evidence["successor_security_id"],
            "available_by": max(
                instant(anchor["available_by"]), instant(evidence["available_by"])
            ).isoformat(),
            "successor_evidence": evidence | {"prior_security_id": anchor["security_id"]},
        }
        results.append(result | {"anchor": corrected})
    if filings:
        raise ValueError("historical_successor_cohort_members_missing")
    return identity | {"results": results}
