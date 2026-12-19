# Historical checkpoint compatibility preflight

`scripts/audit_historical_checkpoint.py` checks whether an existing checkpoint
can be reused as the fixed historical source. It independently replays the
selected legacy, issuer-proxy, issuer-definition, charter-redesignation or FDIC-bank identity supplement and all
its previous baselines before reading the checkpoint's hash-bound requested
roster. It compares literal issuer and
symbol pairs, retaining multiple share classes with one CIK. A renamed symbol
or another class of the same issuer is not silently substituted. Missing or
later-delisted source members remain in the denominator.

The preflight separately verifies the processed dataset's source-manifest
binding, dataset identity, four asset filenames and actual asset hashes. This
establishes integrity of those bytes, not historical membership or continuity.
Changed manifests, requested rows, feature bytes, duplicate JSON fields,
symlinked paths, hard-linked files and excessive inputs are refused. Only
counts, hashes, operational statuses and blockers enter the report; issuer,
symbol, identifier and provider rows stay private.

Run from an isolated checkout with the existing private inputs:

```sh
python -m scripts.audit_historical_checkpoint \
  --directory data/artifacts/private-identity-capture \
  --identity-result class-redesignation-<sha256>.json \
  --governing-sources data/artifacts/private-legacy-sources \
  --proxy-sources data/artifacts/private-combined-proxy-sources \
  --redesignation-sources data/artifacts/private-redesignation-sources \
  --source-capture data/artifacts/private-candidate-source \
  --retained-checkpoint data/raw/authenticated/2026-07-31 \
  --processed-dataset data/processed/v2-finbert/<dataset-id> \
  --output-dir data/artifacts/historical-checkpoint-preflight
```

The new output directory and content-addressed report are owner-only and
exclusively created. For independent replay, replace `--output-dir` with
`--verify-report data/artifacts/historical-checkpoint-preflight/compatibility-<sha256>.json`.
The supplied paths must be canonical directories without aliases.

Supported result prefixes are `legacy-governance`, `proxy-class`,
`proxy-definition`, `class-redesignation`, `bank-filings`, `capital-definition`
`capital-stock-tags`, `fdic-listed-equity`, `listed-isin`, `issuer-vote`, and `issuer-offering`.
The filename digest, internal stage kind and declared
algorithm identities must match before the selected stage independently
replays. The report binds that stage kind and the replay algorithm-set hash.
For either proxy stage and the redesignation stage, `--proxy-sources` is mandatory and must preserve every
prior/current source pair needed by the chain. For the legacy-only stage, omit
that option; unused proxy inputs are refused. Missing or corrupt current-stage
sources cannot fall back to an earlier result or an attested anchor count.
For `class-redesignation`, `--redesignation-sources` is also mandatory.
That option is refused for all earlier stages, so no source input is silently ignored.

Exit **2** means a valid retained report with historical reuse **blocked**;
exit **1** means invalid or unreadable evidence. This command intentionally has
no successful-admission mode. Even identical literal rosters cannot establish
security continuity, source rights, screen selection, or a complete new study
chain. No HTTP client, provider read, model run, checkpoint write or publication
release occurs. The complete checkpoint's other raw assets are outside this
preflight; the report binds its manifest and requested-roster bytes explicitly.

The original [historical candidate protocol](issue-292-historical-candidate-source.md)
and [identity evidence](issue-292-security-identity.md) remain separate. The
frozen v1, original v2 dataset and append-only forward records are unchanged.

## Retained checkpoint result, November 14, 2026

The actual source contains 503 securities across 500 issuers; the original
checkpoint requests 500 securities across 500 issuers. Only **302 literal
issuer/symbol pairs match**, although **305 issuer CIKs overlap**. There are
**201 historical source securities absent** from the checkpoint and **198
checkpoint securities outside** the fixed source. The three additional
source share-class rows were retained, not collapsed by CIK. These are literal
comparisons, not a count of independently verified security continuities.

The original processed dataset's four assets match their manifest, and that
manifest binds to the original checkpoint. That integrity result does not
repair the different candidate cohort. The identity replay still has 488
anchors and 15 unresolved candidates. Historical continuity and a separately
identified source/selection/checkpoint/processed-dataset/study chain remain
unverified. The preflight records all these blockers and exits 2; no original
dataset is renamed or admitted as the historical cohort.

The [row-free audit](../ops/issue292/checkpoint-compatibility-audit-20261114.json)
binds the content-addressed report, exact verifier code and a private 16-file
packet, including the original processed assets and requested roster. The
preceding 21-file identity packet was rehashed separately. Both complete
preflight invocations independently replayed the identity chain and reproduced
the same report without network requests. A modified copy of the real feature
asset was refused; the original remained unchanged. Validation: 2,521 full-suite
tests passed, 36 skipped, 85.87% coverage, and 42 focused checks passed.

## Issuer-definition identity-chain replay, November 16, 2026

The preflight now accepts the separately content-addressed 490-anchor
issuer-definition result and replays its complete parent chain. The 13
unresolved identities remain blockers. The actual checkpoint still has only
302 literal issuer/symbol matches, with 201 source securities absent and 198
checkpoint securities outside the fixed source. More verified identity anchors
do not repair a different cohort or establish market continuity.

The [current row-free audit](../ops/issue292/checkpoint-compatibility-audit-20261116.json)
binds a new report and independent replay. The November 14 report, its original
algorithm version and all original data remain unchanged. The command still
returns 2 for a valid blocked report and 1 for invalid evidence. Synthetic tests
also demonstrate that even identical rosters and complete identity counts
cannot release the historical continuity or new-study-chain gates.


## Charter-redesignation replay, November 16, 2026

The fourth supported stage independently replays the 491-anchor result and all
its previous baselines. Its [separate row-free audit](../ops/issue292/checkpoint-redesignation-audit-20261116.json)
retains the new report without replacing either earlier checkpoint audit.
Twelve identities remain unresolved. The original requested roster still has
302 literal matches, with 201 source securities absent and 198 checkpoint
securities outside the fixed source. The original processed assets remain
hash verified; historical continuity and a new study chain remain unverified.
A valid blocked report continues to exit 2 and cannot release publication or
mark the issue complete.


## FDIC/SEC bank supplement

The [bank filing supplement](issue-292-bank-filings.md) adds an explicit fifth
replay stage. For `bank-filings-<sha256>.json`, retain both `--bank-sources` and
`--bank-ownership-sources`, plus the full proxy, redesignation and legacy parent
sources. Earlier stages refuse the two bank-only options. The preflight replays
the complete selected stage and binds its decoder and producer versions; no
missing bank source can fall back to an earlier count.

FDIC-periodic/SEC-ownership anchors have their own status. They contribute to the
verified identity total without relabeling their regulator or changing previous
anchor payloads. Historical continuity and a separately identified new study
chain remain independently blocked.

## Explicit capital-definition replay

The [capital-definition supplement](issue-292-capital-definition.md) adds a
sixth stage after the bank result. Select `capital-definition-<sha256>.json`
with `--capital-sources` in addition to all five parent source-family arguments.
Each older stage refuses this new argument; the new stage refuses missing
current or parent sources. Its filename, stage kind, algorithm identities and
independently recomputed payload must all match. There is no fallback to a
previous anchor count.

The new identity total is 493 of 503. The original checkpoint still has 302
literal matches, 201 absent source securities and 198 checkpoint securities
outside the fixed source. Original processed bytes remain separately verified;
continuity, new study binding, publication and issue completion remain blocked.
A valid retained report still exits 2, and invalid evidence exits 1.

## Common-stock tags in issuer filings, November 20, 2026

The `capital-stock-tags` stage accepts a registered capital-stock class when
the same filing uses standard common-stock tags for its printed outstanding
share count and balance-sheet par value. It requires one registered class,
issuer-scoped facts with matching dates and units, and at least two retained
ownership filings that name unqualified common stock and agree on the security
identifier. Capture with `python -m scripts.enrich_historical_capital_stock_tags`
using `--baseline` for the capital-definition result and `--references` for
an owner-only JSON plan in the same capture directory. The plan has
`schema_version` 1, `scope` set to `private_same_filing_capital_stock_tags_only`,
and `snapshot_member_keys` listing the unresolved ownership cases to replay.
To replay in the compatibility audit, select `capital-stock-tags-<sha256>.json`
and supply the same source arguments as for the capital-definition stage.

The retained replay adds one SEC identity and preserves the prior 493 anchors.
The fixed cohort now has 494 anchored identities, eight unresolved ownership
cases and one unresolved periodic registration. The private identity result has
SHA-256 `4d5160d9789bda9c184a854b0ed2f1813a868ea86f5e57a5e42d5a93d58cf68f`.
The replay used retained evidence and made zero provider requests.

## FDIC registration and SEC prospectus replay, November 21, 2026

The `fdic-listed-equity` stage pairs an FDIC quarterly registration with a
pre-cutoff SEC pricing supplement. The prospectus identifies the same bank
by its FDIC certificate and names the bank's common stock, ticker, exchange,
and security identifier in a single overview. The verifier checks the
identifier against filed ownership reports with the requested SEC subject
CIK. The ownership headers and FDIC report disagree on the tax identifier.
The prospectus supplies the certificate-based link, and replay binds the FDIC
registration, prospectus, and ownership receipts separately. The archival price table supplies the labelled equity identifier.
Its price values are outside this check.

Capture with `python -m scripts.enrich_historical_fdic_equity`. Use the
capital-stock-tags result for `--baseline`, an owner-only member and source
plan for `--references`, and the archived SEC submission cache for
`--listed-equity-sources`. To replay through the checkpoint audit, select
`fdic-listed-equity-<sha256>.json` and provide the same source directories.

## Issuer-listed ISIN and SEC fund replay

The `listed-isin` stage binds the same issuer's periodic registration and
archived listing prospectus by registrant, share class, nominal value and
ticker. A public pre-cutoff Form N-PORT submission gives the same ISIN and
a CUSIP for the direct ordinary-share holding. Two authenticated SEC
ownership filings agree on that CUSIP. An exit notice lacking an identifier
is recorded as a refusal.

Capture with `python -m scripts.enrich_historical_listed_isin`. Use the
FDIC-listed-equity result for `--baseline`, the owner-only source plan for
`--references`, and the archived filing cache for `--listed-isin-sources`.
To replay through the checkpoint audit, select `listed-isin-<sha256>.json`
and provide the same source directories.

The retained result verifies 496 of 503 candidate identities, preserves
the prior 495 anchors and leaves seven ownership cases unresolved.
Result SHA-256: `0130ebe6af14f8fab4cf1e341613defd5a952b953ae4ea365936871dde112ee7`.
Both retained full-size checkpoint rosters match only 302 historical
issuer-and-symbol pairs. The identity update leaves market continuity and
the new study binding unresolved.

## Issuer and fund voting-report replay

The `issuer-vote` stage matches the issuer's ordinary-share registration
and annual meeting results to separately filed fund voting reports. It
requires the same ticker, meeting and security identifier in both fund
reports, the issuer's record date in one report, and agreement with the
subject-authenticated ownership filings. Ownership filings that supply
only the corroborated ISIN in a CUSIP field or omit the identifier are
recorded as refusals.

Capture with `python -m scripts.enrich_historical_vote_identity`. Pass the
listed-isin result as `--baseline`, the owner-only plan as `--references`,
and the archived filing cache as `--vote-identity-sources`. The checkpoint
audit accepts `issuer-vote-<sha256>.json` with the same sources.

## Issuer ordinary-share offering replay

The `issuer-offering` stage checks a filed issuer offering against its later
periodic registration. It requires the same registrant, ticker, listing
venue and par value. The ordinary-share terms supply the CUSIP and ISIN in
one labelled row. Subject-authenticated ownership filings corroborate the
CUSIP, including at least one available in the year preceding the cutoff.
Reports for a different SEC subject or notices lacking an identifier are
recorded as refusals.

Capture with `python -m scripts.enrich_historical_offering_identity`. Use the
issuer-vote result as `--baseline`, the owner-only source plan as
`--references`, and the issuer filing cache as `--offering-identity-sources`.
The checkpoint audit accepts `issuer-offering-<sha256>.json` with the same
sources. For `ordinary-holdings-<sha256>.json`, also supply the retained Form
13F source directory using `--ordinary-holdings-sources`.

## Replaying a new fixed-cohort screen

`python -m scripts.replay_historical_market_screen --help` lists the offline
replay options. Supply the private SEC identity result and its original source
directories as for the checkpoint preflight. Provide an independently retained
SHA-256 of the private `review.json` with `--review-sha256`. Keep the package
under ignored `data/artifacts` in owner-only files. The review covers the
market source version, permissions, the source's publication and revision
history, and the transformation from the retained archive to the replay inputs.

- `review.json` uses schema version 4 for replay from unadjusted bars and scope
  `private_historical_market_screen_replay`. It binds
  `identity_result_sha256`, `source_version`, `source_available_by`,
  `source_captured_at`, `source_release_evidence_sha256`,
  `listing_intervals_sha256`, `daily_bars_sha256`, `lookback_start`,
  `maximum_issuers`, `minimum_sessions`, `minimum_price` and
  `split_actions_sha256`. Use
  timezone-aware timestamps. The release is when every source version in
  the package was available and must be at or before the screen cutoff.
  Capture is when the exact archived inputs were acquired and must be at
  or after release.
- `source-release.evidence` contains the independently reviewed publication
  and revision evidence for the exact input archive. Include evidence for
  each source when listings and bars come from different releases. The
  verifier checks the private evidence bytes against the pinned digest.
  Review the evidence and source rights before pinning the package. Older
  review files lacking release evidence are refused.
- The December 2022 fixed cohort also requires the complete SEC submissions
  `successor-0001193125-22-000302.txt` and
  `successor-0001193125-22-232264.txt` in the private input directory.
  The replay pins the exact filings, checks their availability, and reads
  the successor common CUSIPs. Listings for either new CUSIP must begin on
  or after the filed reorganization date. The screen receipt commits to
  both the original identity result and the reconciled identity.
- `listing-intervals.json` is an array of
  `archive_security_id`, `cusip`, `symbol`, `valid_from`, `valid_before` and
  `available_by` objects. The interval is half-open over local market dates.
  Use a null end for an open interval. The reviewed record must support when the
  interval became available by the bound archive release. The cutoff mapping
  must match the issuer filing's share-class CUSIP and the snapshot symbol.
  For schema versions 3 and 4, each interval includes `listing_tape` with `A`, `B`,
  or `C`. Begin a new interval when the primary listing moves to another tape,
  including when the symbol and CUSIP carry forward. Pin the evidence for the
  boundary in the source review. For the fixed December 2022 roster, the
  replay checks the six verified ticker changes below against every closed
  session in the lookback and the cutoff date. It refuses omissions and
  symbol mismatches even when the submitted bars agree with the submitted
  intervals. The liquidity screen admits regular-way listing intervals for
  CEG from February 2 and WBD from April 11. Earlier when-issued series are
  excluded even when their CUSIPs match the later regular-way shares. Version 3
  checks Evergy's Tape A to Tape C change on December 28. For the 120-day
  window it also checks the verified primary listing tapes for CBOE, FDS,
  and VZ. Missing bars are counted separately from listed sessions.
- `daily-bars.json` maps archive security IDs to daily bar arrays. In version 4,
  each bar includes `session`, `symbol`, `available_by`, `source_tape`,
  `unadjusted_close` and `unadjusted_volume`. Supply the USD close and share
  volume as traded. An empty series accounts for a member with no bars.
  Each bar must fall within its listing interval and have been available after
  the session close and by the bound archive release. The replay checks
  `source_tape` against the active listing interval. Versions 2 and 3 still replay
  `close` and `volume` on the supplied cutoff share basis, with tape checks in
  version 3. Their reports retain the original package version.
- `split-actions.json` is a version 4 array of `archive_security_id`,
  `first_adjusted_session`, `pre_split_shares`, `post_split_shares` and
  `available_by` objects. Include splits whose first adjusted session falls
  after the lookback start and through the cutoff session. The date must be a
  trading session within the security's listing, and the action must have been
  available by the bound archive release. The replay checks the fixed cohort's
  verified Copart and Bio-Techne splits and rejects Copart's refuted October 5
  date. It divides earlier closes and multiplies earlier volumes by the
  cumulative share ratio before ranking. The report binds the action input hash
  and counts both actions and adjusted bars. The source review still needs to
  establish the full action inventory and the raw bar provenance.

The replay's `screen_counts` includes the number of candidate-session positions
covered by reviewed listing intervals and closed by the archive release
(`listed_closed_sessions`). It also records validated bars
(`admitted_bar_sessions`), positions without a validated bar
(`missing_bar_sessions`), and candidates with at least one such position
(`candidates_missing_bar_sessions`). Sessions outside a candidate's listing
intervals do not enter the denominator. A zero-volume bar counts when it meets
the input rules. Missing bars do not establish why an archive omitted a row.
The minimum-session and ranking rules still determine selection.

The replay keeps every original candidate and ranks its share classes before
selecting the most liquid eligible class per issuer. The existing liquidity
ranking uses median dollar volume with a ticker tie-break. The issuer cap
applies after deduplication, and aggregate counts account for omitted classes
and inadequate data. `--output-dir` writes the selected members and screen
receipt to a new private directory. The report includes checked dates,
aggregate counts and hashes. Evidence bytes and source rows stay private.

To verify an existing **new** checkpoint and processed dataset, supply
`--checkpoint`, `--processed-dataset` and `--dataset-binding-sha256` together.
The latter pins a `dataset-binding.json` in the private package. It uses schema
version 1 and binds `screen_sha256` (the exact `screen.json` bytes),
`checkpoint_manifest_sha256` and `processed_manifest_sha256`. The checkpoint
must request precisely the selected CIK, ticker and security IDs in screen
order. The replay verifies the processed assets and their source manifest.
The receipt covers the recorded selection and dataset lineage. Evidence of
market continuity across the study, source rights, and the publication decision
remain separate.

## Historical archive availability review, November 26, 2026

The fixed cohort has 503 independently verified share-class identities. A market
archive still has to join all of them to dated listings and account for the
lookback price and volume series. The screening input needs source-version
evidence for the exact observations known by the cutoff and checked permission
to retain and replay the selected export privately.

| Source checked | What the source documents | Remaining gap |
| --- | --- | --- |
| [NYSE Daily TAQ](https://www.nyse.com/data-products/catalog/daily-taq/) | Consolidated trades and a daily security master with published timing in the [client specification](https://www.nyse.com/publicdocs/nyse/data/Daily_TAQ_Client_Spec_v4.3.pdf). | The [public sample directory](https://ftp.nyse.com/Historical%20Data%20Samples/DAILY%20TAQ/) lists July 2026 master and trade samples and selected 2022 administrative files. The complete historical trade and master files require licensed access. |
| [CRSP US Stock Databases](https://www.crsp.org/research__trashed/crsp-us-stock-databases/) | Permanent identifiers, delistings, corporate actions, prices and volume across listed and inactive securities. | An authorized export and documentation for the relevant source releases and revisions are still needed. A recent extract alone does not date the version of its rows. |
| [Kibot daily guest API](https://www.kibot.com/api/history-request.html) | Ticker-keyed historical daily bars with an unadjusted-price option. | The API documentation does not establish the cohort's archived listing identity joins or bar-version availability. |
| [SEC market activity data](https://www.sec.gov/data-research/market-structure-data) | Historical trade-volume and activity metrics by ticker and day. | The [published fields](https://www.sec.gov/opa/data/market-structure/market-structure-data-security-and-exchange.html) include price ranks and volume. The replay requires the prices and dated identifiers themselves. |
| [QuantConnect US Equities](https://www.quantconnect.com/data/algoseek-us-equities) | Free cloud backtesting access and separate local download licensing. | The cloud offering does not establish permission to retain this study's reproducible local source package or supply its pre-cutoff release evidence. |

This review used product documentation and public file listings. A suitable
archive remains unverified within the zero-cost project budget. Keep the
historical membership and publication gates pending until an authorized source
can supply the required files and release evidence.

## DoltHub archive metadata check, November 27, 2026

[DoltHub's public stocks database](https://www.dolthub.com/repositories/post-no-preference/stocks)
is a zero-cost candidate for versioned daily prices and volumes. Its public
commit log returned `0cl0kenipoa5uapcenohfi6rc9q3r5bj` with a recorded commit
time of `2022-12-28 09:46:44.872` and the message `ohlcv 2022-12-27 update`.
The hash pins what DoltHub serves for that revision today. The recorded
commit time still needs independent evidence of when this exact revision
became available. DoltHub's retrospective account describes daily publication
since 2021. [DoltHub publication history](https://www.dolthub.com/blog/2024-09-27-dolt-post-no-preference/)

Two metadata queries returned the archived column definitions and zero data
rows. At the pinned revision, `ohlcv` stores daily close and volume by date
and `act_symbol`. The corresponding `symbol` schema has a security name,
exchange, ticker aliases and a last-seen date. Both schemas lack a permanent
security identifier. The archive still needs a verified dated join from those
tickers to the 503 retained share-class identities and evidence that bars
follow the required close, volume and revision conventions.

To reproduce the metadata check, send these queries to the public
[`master` SQL endpoint](https://www.dolthub.com/api/v1alpha1/post-no-preference/stocks/master)
using the [documented `q` parameter](https://www.dolthub.com/docs/products/dolthub/api/v1alpha1/sql/).

```sql
SELECT commit_hash, date, message FROM dolt_log
WHERE date >= '2022-12-26 00:00:00' AND date <= '2022-12-28 23:23:50'
LIMIT 12;
SELECT * FROM symbol AS OF '0cl0kenipoa5uapcenohfi6rc9q3r5bj' LIMIT 0;
SELECT * FROM ohlcv AS OF '0cl0kenipoa5uapcenohfi6rc9q3r5bj' LIMIT 0;
SELECT COUNT(*) AS ticker_count FROM ohlcv AS OF '0cl0kenipoa5uapcenohfi6rc9q3r5bj'
WHERE date = '2022-12-27';
SELECT date FROM ohlcv AS OF '0cl0kenipoa5uapcenohfi6rc9q3r5bj'
WHERE date = '2022-12-28' LIMIT 1;
```

The current repository includes a CC BY-SA 4.0 license. The publisher's
description applies it to the database's selection and arrangement and
describes the underlying facts as public domain. A query for `LICENSE.md` and
`README.md` at the pinned 2022 revision returned no entries. Upstream bar
provenance and permission for private retention and replay still need review
before an export can enter the historical screen.
[Publisher description](https://www.dolthub.com/api/v2/databases/post-no-preference/stocks)

On December 5, 2026, indexed metadata queries against the same pinned
revision counted **9,578 ticker keys for December 27, 2022** and found
**zero rows for December 28**. The primary key is `(date, act_symbol)`.
The count covers the archive's entire December 27 session. The queries
retrieved only dates, counts and column definitions.
[DoltHub SQL endpoint](https://www.dolthub.com/docs/products/dolthub/api/v1alpha1/sql/)

### Fixed cohort coverage across the lookback

An audit of that same revision found **41,745 of 41,749 expected ticker and
session keys** across the 503 candidates and 83 NYSE sessions from August 30
through December 27. The table's binary collation and unique `(date, act_symbol)`
key make the exact ticker counts comparable across dates. The audit used `NLOK`
before the verified November 8 rename and `GEN` from that date. The other 502
tickers appear on all 83 sessions. The renamed security appears on 79 sessions,
with both spellings absent from November 8 through 11. The FINRA daily files
list `GEN` on all four dates and corroborate the ticker's presence only.
[SEC ticker change](../ops/issue292/sec-ticker-boundaries-20261201.json) ·
[FINRA daily file catalog](https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data/daily-short-sale-volume-files)

The offline audit checks the 53 saved count responses against the fixed roster,
session calendar, and exact queries. The SHA-256 of the sorted session counts is
`71745acae479f454bbb8a1e829b47f10598dbe16077c0628c7d40d6984ffba55`.
Each hashed line is an ISO date, one space, the decimal count and a line feed.
The count measures ticker presence. Prices and volumes require separate validation.
The separate synthetic replay admits 83 prior sessions and records the
December 28 bar as missing when the input release is after the regular close
and within the cutoff. A bar whose release is after the cutoff is rejected.

An October 2022 GitHub reference independently corroborates the public
repository URL. The December 2022 Common Crawl index
contains 310 DoltHub captures from November 29 through December 7, with no
match for the archive URL or revision. The crawl covers only its recorded
dates. The candidate still needs evidence of when the exact revision was
available, permission to retain and replay the underlying bars, and dated
share-class listing intervals. Those inputs are prerequisites for running the
historical screen and binding its result to a checkpoint and processed dataset.
[October 2022 reference](https://github.com/dolthub/dolt/issues/4653) ·
[Common Crawl index](https://index.commoncrawl.org/)

## SEC settlement identity cross-check, November 27, 2026

An offline comparison of the SEC file for the second half of November 2022
corroborated **493 of the 503** retained identities by literal ticker and
CUSIP. On November 30 alone, 221 retained pairs appear. Across the file,
495 retained CUSIPs appear, including two without the exact cohort ticker.
Two cohort tickers also appear with a different CUSIP. The audit retains
those differences and makes no ticker alias substitutions.
[SEC source and field definitions](https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data)

The hash-bound file has 62,696 data records across 11 settlement dates from
November 15 through November 30. The SEC response reports a December 15,
2022 last-modified timestamp, consistent with the ZIP member's local date
and the SEC's release cadence. These metadata were retrieved in 2026.
Independent evidence for the original publication of these exact bytes
remains unavailable. [Public release metadata and aggregate results](../ops/issue292/sec-settlement-corroboration-20261127.json)

The comparison verifies the two input hashes, matches only the settlement
date, ticker and CUSIP fields against the retained identity result, and
checks the file's record-count trailer. An offline rerun reproduced the
aggregate report. Settlement rows record outstanding delivery failures
and omit securities without such a balance. They provide dated point
observations. The remaining work includes market-archive identifier
intervals, availability and revision evidence for the daily closes and
traded volumes, and the resulting screen-to-dataset binding.

## Additional settlement archives and exchange coverage, November 27, 2026

The SEC files for November 1–14 and October 17–31 add six exact ticker
and CUSIP matches. Across the three archives, **499 of 503** candidates
have an exact match and **501 of 503** have a matching CUSIP. The comparison
checks each archive hash and record-count trailer and uses the same fixed
cohort as the initial review. A second offline replay reproduced the counts.
The SEC file for December 1–15 reports a December 30 last-modified date.
The December 28 cutoff excludes that file, which was checked via HEAD only.
[Aggregate receipts and archive hashes](../ops/issue292/sec-settlement-coverage-20261127.json)

Three additional exchange sources leave the historical screen incomplete.

| Source | Availability check | Remaining gap |
| --- | --- | --- |
| [IEX HIST](https://www.iex.io/products/equities/market-data-connectivity) | IEX describes next-trading-day publication and a rolling 12-month direct history. Its [download page](https://iextrading.com/trading/market-data/index.html) currently says the PCAPs are unavailable for direct download. A request to the historical catalog returned HTTP 403. | No 2022 files or exact release receipts were verified. The feed covers trades executed on IEX, so a replay also needs to validate comparability to the intended screen inputs. [IEX feed details](https://iextrading.com/trading/alerts/2017/014/) |
| [Cboe historical volume](https://www.cboe.com/us/equities/market_statistics/historical_market_volume/) | The public 2022 files provide market-volume statistics. Cboe lists daily per-security closes and volume as an [Equity EOD Summary product](https://datashop.cboe.com/equity-eod-summary). | The public files lack the per-security bars and listing identifiers required by the replay. Access to the full historical product within the project budget remains unverified. |
| [Nasdaq Daily List](https://m.nasdaqtrader.com/Trader.aspx?id=DailyListPD) | The historical subscription describes listing changes, delistings and an option to include CUSIPs. | The subscription supplies corporate actions for Nasdaq-listed securities. It does not supply the fixed cohort's daily bars or establish zero-cost access to the CUSIP edition. |

The new matches corroborate discrete identities on settlement dates. The
verified listing intervals and as-of daily close and traded-volume series
needed for the historical replay remain outstanding.

### Dated SEC security reference cross-check, December 3, 2026

All **503 of 503** fixed-cohort security identifiers appear exactly once in
the matched rows of the SEC's third-quarter 2022 Section 13(f) list. The
PDF and the separately parsed text edition both identify one addition and
502 unmarked entries. The report describes
its reference date as September 15. The PDF prints an October 5 run date,
and the SEC response reports an October 5 last-modified time.
The fourth-quarter PDF describes a December 15 reference date and prints a
January 6, 2023 run date, after the research cutoff.
[SEC official list archive](https://www.sec.gov/rules-regulations/staff-guidance/official-list-section-13f-securities) ·
[Third-quarter PDF](https://www.sec.gov/files/investment/13flist2022q3.pdf) ·
[Fourth-quarter printed run date](https://www.sec.gov/files/investment/13flist2022q4.pdf#page=167) ·
[Aggregate receipt](../ops/issue292/sec-13f-directory-corroboration-20261203.json)

The SEC list corroborates reportable-security identities at a reference date.
Primary-exchange intervals, daily closes and volumes require separate sources.
The comparison retained source files privately and publishes only counts and hashes.

On December 5, 2026, the Internet Archive's availability API reported a
successful capture of the SEC PDF URL at **10:45:44 UTC on November 16, 2022**.
That is before the research cutoff. Archived replay and the digest index
returned HTTP 429, so the captured bytes remain unverified against the retained
PDF. The capture time establishes availability of the URL by November 16.
The exact original release time and the provenance of the retained bytes
still require verification.
[Archive availability](https://archive.org/wayback/available?url=https%3A%2F%2Fwww.sec.gov%2Ffiles%2Finvestment%2F13flist2022q3.pdf&timestamp=20221125120000) ·
[Capture receipt](../ops/issue292/sec-13f-q3-publication-20261205.json)

An offline join cross-checked the third-quarter text file's final record
character against two independently dated SEC CIK Mapper snapshots from
August 18 and December 28. The same code-to-venue pairs match all **503**
cohort identifiers in both snapshots. `N` agrees with 351 NYSE rows, `E`
with 151 Nasdaq rows and `S` with one Cboe row. For 492 of these identifiers,
the retained issuer filing anchors also name a matching exchange. The
remaining 11 filing anchors omit the exchange. The December mapper was
published before Evergy's market-open transfer to Nasdaq.

The cross-check establishes agreement at these observations. The official
definition of the text field and the exact text file's publication before
the cutoff remain unverified. The SEC's FAQ dates routine text publication
to the fourth quarter of 2025. The archived PDF timestamp applies to the
PDF URL. Complete listing intervals and market bars still require separate
evidence.
[SEC text publication FAQ](https://www.sec.gov/rules-regulations/staff-guidance/frequently-asked-questions-about-form-13f) ·
[Mapper publication evidence](../ops/issue292/lookback-endpoint-mapping-20261202.json) ·
[Text venue cross-check](../ops/issue292/sec-13f-text-venue-crosscheck-20261205.json)

Internet Archive metadata identifies an October 7 Nasdaq-listed symbol
directory capture. Replay returned HTTP 429. The nearest reported Nasdaq-listed,
other-listed and Nasdaq-traded captures to the research cutoff are on December
30. The exchange identifiers and venue continuity still need a verified
pre-cutoff archive join.
[Nasdaq directory definitions](https://www.nasdaqtrader.com/Trader.aspx?id=symboldirdefs) ·
[October capture metadata](https://archive.org/wayback/available?url=www.nasdaqtrader.com%2Fdynamic%2FSymDir%2Fnasdaqlisted.txt&timestamp=20220901120000)

## DoltHub archive chronology follow-up, November 27, 2026

Dolt's February 28, 2022 release notes show a clone command and an OHLCV
query against the stocks repository. The GitHub release metadata gives the
same date for publication and last update. This corroborates public access
to the repository before the cutoff. The notes do not identify the December
revision. [Dolt v0.37.2 release](https://github.com/dolthub/dolt/releases/tag/v0.37.2)

The public direct-fork API listed 45 entries with last-write times, the
earliest of which was May 10, 2023. These timestamps describe the latest
write to each fork. Creation times and the original publication timestamp for
the exact December revision remain unverified. [DoltHub database and fork API](https://www.dolthub.com/docs/products/dolthub/api/v2/database/)

## Dated listing and share-class changes, December 1, 2026

The four 2022 SEC quarterly master indexes returned 57 Form 25-series filings
for issuers in the hash-bound 503-security cohort through the cutoff. The
audit verified each accession and acceptance time against its complete
submission and identified eight notices describing common shares across six
issuers. A Form 25 is class-specific. The review used contemporaneous
registration and current reports to establish the trading boundaries below.
The receipt binds the cohort, index bytes and filing commitments without
including the private notice manifest.
[SEC index documentation](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) ·
[Delisting audit receipt](../ops/issue292/sec-delisting-notices-20261201.json)

| Issuer | Dated evidence for the archive join |
| --- | --- |
| Evergy | The last NYSE session for EVRG was December 27. Nasdaq approved the same common class for listing and trading moved at the December 28 open. A consolidated bar for the December 28 session belongs to Tape C, with its own release evidence. [Transfer notice](https://www.sec.gov/Archives/edgar/data/1711269/000119312522305429/d367671d8k.htm) · [Nasdaq registration](https://www.sec.gov/Archives/edgar/data/1711269/000119312522312654/d441142d8a12b.htm) · [Exchange certification](https://www.sec.gov/Archives/edgar/data/1711269/000135445722000785/8A_Cert_EVRG.pdf) |
| Federal Realty | The January 1 reorganization introduced a successor common security with a new CUSIP before the first 2022 trading session. The FRT symbol continued on NYSE. [Successor filing](https://www.sec.gov/Archives/edgar/data/34903/000119312522000302/d231372d8k12b.htm) |
| Welltower | The April 1 holding-company reorganization preserved WELL trading on NYSE and kept the common stock's CUSIP. The successor filing documents continuity. [Successor filing](https://www.sec.gov/Archives/edgar/data/766704/000119312522092900/d295886d8k12b.htm) |
| Warner Bros. Discovery | The three Discovery common classes ceased trading after April 8. Nasdaq listed WBDWV when issued from April 4 and switched to regular-way WBD on April 11. Use April 11 for the WBD liquidity series and preserve the separate predecessor histories. [Combination filing](https://www.sec.gov/Archives/edgar/data/1437107/000119312522103051/d328161d8k.htm) · [Nasdaq notice](https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2022-63) |
| Constellation Energy | Nasdaq listed January 19 for the temporary CEGVV market. The company confirmed that regular-way CEG began on February 2 following its separation from Exelon. Use February 2 for the CEG liquidity series. [Nasdaq notice](https://www.nasdaqtrader.com/TraderNews.aspx?id=eca2022-5) · [Issuer filing](https://www.sec.gov/Archives/edgar/data/1868275/000186827522000042/ceg-20220512991.htm) |
| Jacobs Solutions | The successor began trading on August 29 under the same J symbol with a new CUSIP. The cutoff common security's archive join starts with the successor. [Successor filing](https://www.sec.gov/Archives/edgar/data/52988/000119312522232264/d373758d8k12g3.htm) |
| Constellation Brands | The November 10 reclassification removed Class B. The cohort's Class A shares continued trading as STZ. [Reclassification filing](https://www.sec.gov/Archives/edgar/data/16918/000119312522282062/d302868d8k.htm) |

The notice search supplies dated boundaries for these cases. Complete cohort
listing intervals and independently dated, permitted market bars are still
required for the screen. The availability check uses each candidate's listing
date and tape, since point observations from earlier filings can span an
exchange switch.

The same SEC indexes returned 39 Form 8-A12B series submissions for the
cohort through the cutoff. Their Section 12(b) covers identified three
common-share registrations or amendments across two issuers, Warner Bros.
Discovery and Evergy. A registration or exchange approval establishes the
class and venue. The exchange notice and issuer filing establish when the
regular-way series began. The search is limited to the indexed form series.
[Registration audit receipt](../ops/issue292/sec-common-registrations-20261202.json) ·
[Nasdaq WBD certification submission](https://www.sec.gov/Archives/edgar/data/1437107/0001354457-22-000217.txt)

## Mapping snapshots at the 120-day lookback endpoints

Applying the original screen's 120-calendar-day lookback to December 28
starts the replay on August 30. GH Archive records an August 18 public
push of a CIK Mapper revision with 500 literal CIK and ticker matches,
two share-class spelling variants, and the earlier NLOK symbol for GEN.
Together these give a CIK, ticker, and exchange match for all 503 candidates
in the opening-side snapshot.

Independent pushes of the screener's ticker JSON were recorded at
00:23:38 UTC on August 30 and 00:16:42 UTC on December 28. Each directory
corroborates 500 of the 503 mapper venues after applying the dated NLOK/GEN
boundary and share-class spelling normalization. The two December snapshots
predate Evergy's exchange transfer at the opening bell. These point
observations corroborate the mapping at both ends of the lookback.
An archive join still needs dated share-class identifiers and listing
intervals between the observations.
[Endpoint evidence](../ops/issue292/lookback-endpoint-mapping-20261202.json) ·
[August mapper revision](https://github.com/jadchaar/sec-cik-mapper/commit/2d7c25dc17ad78d171e41c5c50b032239317bf47) ·
[August screener revision](https://github.com/rreichel3/US-Stock-Symbols/commit/0b2f7cc19ef9bca9cf9b5c4108377ba2d624009b)

### Directory history and primary listing tapes

The public December 28 push also binds the first-parent history at that
revision. An offline audit verified the NYSE, Nasdaq, and AMEX ticker JSON at
83 revisions from August 30 through that push. Their recorded commit times
follow 82 of the 84 NYSE sessions in the lookback and the August 29 close.
December 21 and December 28 have no corresponding revision. The public push
establishes that the retained ancestry was available by the cutoff. Individual
commit timestamps record the publisher's chronology.

All 83 directories corroborate the same 500 cohort members by ticker and
venue, accounting for the recorded NLOK/GEN change. CBOE, FDS, and VZ are
absent throughout. Issuer and exchange filings identify their primary tapes.
Cboe BZX supplies **Tape B** for CBOE. FDS and VZ were registered on NYSE and
Nasdaq. Nasdaq's dual-listing rule retains CTA reporting for these NYSE
securities, so the replay uses **Tape A** for both.
[Evidence and filing hashes](../ops/issue292/primary-listing-tapes-20261202.json) ·
[Cboe listing notice](https://cdn.cboe.com/resources/release_notes/2018/Reminder-Cboe-Corporate-Listing-Transfer.pdf) ·
[Nasdaq's SEC rule filing](https://www.sec.gov/files/rules/sro/nasdaq/2009/34-59663-ex5a.pdf)

These observations narrow the remaining archive join to dated share-class
continuity and final bar versions. The directory does not supply permanent
security identifiers or market bars.

### Cohort listing-disclosure and settlement cross-check, December 3, 2026

Two SEC full-text searches covered all 500 issuers in the 503-security
cohort. The searches covered six filing families and their indexed
exhibits from August 15 through December 28, 2022. Nine distinct documents
matched. One confirms Gen Digital's November 8 ticker change and one
confirms Evergy's December 28 exchange transfer. A preliminary
announcement refers to the same Gen Digital change. Three matches describe
events before the lookback and three refer to financing or settlement.
The search is limited to the recorded phrases and form families.
[SEC full-text search](https://www.sec.gov/edgar/search/) ·
[Gen Digital filing](https://www.sec.gov/Archives/edgar/data/849399/000110465922115277/tm2229813d1_8k.htm) ·
[Evergy filing](https://www.sec.gov/Archives/edgar/data/1711269/000119312522305429/d367671d8k.htm)

An offline join matched **500 of 503** cohort securities in **14,106**
distinct security-date pairs across **63 sessions**. It matched settlement
CUSIPs against the reconciled common-share identifiers, allowed the two
documented compact share-class spellings and Gen Digital's prior symbol,
and required a positive ticker and venue observation in the directory
associated with that session. Seven SEC release archives supplied the
settlement dates. Two of the 65 directory sessions in this range had no
settlement rows. The three cohort names absent from the directory remain
covered by the separate issuer and exchange filings cited above.
[Aggregate receipt](../ops/issue292/sec-listing-disclosure-and-directory-crosscheck-20261203.json) ·
[SEC settlement data definitions](https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data)

A settlement date can lag the trade date, and a directory captured after
the close can reflect a change for the next session. These matches
corroborate dated identifiers and venues. Full historical listing
intervals and permitted close and traded-volume vintages still require
independent archive evidence.

### FINRA trading activity on the two missing directory dates, December 4, 2026

FINRA's Consolidated NMS files show reported trading activity for all
**503 cohort tickers** on December 21 and December 28. Each file matches 501
tickers literally and two after converting the share-class separator from a
dot to a slash. The files' reported modification times precede the cutoff
and align with FINRA's same-day publication schedule. The exact original
releases still lack independent version evidence.

The `Market` field identifies FINRA reporting facilities. These files leave
primary listings, permanent security identifiers, consolidated market
volume, and closing prices unverified. The public receipt retains counts
and checksums only.
[Aggregate receipt](../ops/issue292/finra-session-corroboration-20261204.json) ·
[FINRA file catalog](https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data/daily-short-sale-volume-files) ·
[FINRA file layout](https://www.finra.org/sites/default/files/DailyShortSaleVolumeFileLayout.pdf)

### Public directory snapshots around the missing sessions

GitHub Archive records the screener directory's December 21 push at
**00:15:48 UTC**, before that day's open. Its next directory revision was
pushed at **00:17:05 UTC on December 23**, after the December 22 close.
The December 23 commit names the December 21 commit as its parent. Replaying
the three venue files in both revisions gave the same **500 ticker and
venue matches** against the fixed cohort. Separate issuer and exchange
filings identify the listings for the three absent securities.
[December 21 archive hour](https://data.gharchive.org/2022-12-21-0.json.gz) ·
[December 23 archive hour](https://data.gharchive.org/2022-12-23-0.json.gz) ·
[Primary-listing receipt](../ops/issue292/primary-listing-tapes-20261202.json)

The December 28 push at **00:16:42 UTC** reports the same 500 ticker and
venue matches. It still places Evergy on NYSE. The SEC filing and exchange
certification establish the move to Nasdaq at that day's open, so a later
December 28 bar for Evergy needs Tape C source evidence. These snapshots
establish which directory versions were publicly available around the missing
sessions. Venue changes between captures, continuous share-class intervals
and historical bar vintages still require separate evidence.
[December 28 archive hour](https://data.gharchive.org/2022-12-28-0.json.gz) ·
[Evergy transfer notice](https://www.sec.gov/Archives/edgar/data/1711269/000119312522305429/d367671d8k.htm) ·
[Aggregate receipt](../ops/issue292/december-directory-publication-anchors-20261204.json)

## Pre-cutoff mapping and successor CUSIPs, December 1, 2026

GH Archive records a public push of the exact SEC CIK Mapper commit at
**08:10:30 UTC on December 28, 2022**. The immutable CSV has 11,399 rows.
It matches 501 of the 503 fixed-cohort members literally on CIK and ticker.
Two more share classes match the same CIK with dash spellings for the
cohort's dotted tickers. The exchange column lists 351 members on NYSE,
151 on Nasdaq, and one on CBOE at that observation. The record shows
Evergy on NYSE before the documented Nasdaq opening transfer later that
day. The mapping provides a dated issuer, ticker, and exchange observation.
The market replay still needs security-class CUSIPs and dated listings.
[Public commit](https://github.com/jadchaar/sec-cik-mapper/commit/abfbca8f4b28ef779d068c97802970020cb82408) ·
[SEC source and reuse guidance](https://www.sec.gov/about/webmaster-frequently-asked-questions)

The full eligible SEC settlement audit spans **228 settlement dates**
through November 30 and checks 1,354,517 records from 22 archives.
All 503 anchored CUSIPs appear, and 501 literal ticker/CUSIP pairs appear.
The two dotted tickers use compact share-class symbols in this source.
Two literal ticker pairs earlier in the year point to predecessor CUSIPs
for Federal Realty and Jacobs. Their 2022 successor filings and later
settlement observations substantiate different cutoff CUSIPs. The private
reconciliation changed those two anchors and preserved all 503 candidates.
Source headers and settlement records supply discrete observations.
Complete listing intervals and the original trading-bar vintages still
require separate evidence. [SEC settlement archive](https://www.sec.gov/data/foiadocsfailsdatahtm) ·
[Evidence commitments](../ops/issue292/successor-and-mapping-20261201.json)

GH Archive also records a push of a Nasdaq website screener snapshot at
**00:16:42 UTC on December 28**. The publisher's workflow captures the
website screener, whose output would need separate data-use clearance for
this research. That push was earlier than the nominal final Tape C summary
for the December 27 trading session. The replay needs a source with verified
consolidated close and volume definitions and release times. The corroboration
used the workflow and publication metadata only.
[Source workflow](https://github.com/rreichel3/US-Stock-Symbols/blob/e4a80146649935d7b7104efd586a8cb83721c14d/.github/workflows/fetch-stocks.yml) ·
[Nasdaq terms](https://www.nasdaq.com/legal) ·
[UTP output specification](https://www.utpplan.com/DOC/UtpBinaryOutputSpec-1.2a.pdf)

### Ticker changes and symbol reuse

Nine SEC submissions accepted before the cutoff corroborate six effective
ticker changes in the fixed cohort. The retained SEC settlement timeline
contains observations under both symbols for each share-class CUSIP.
Use the filed first session under the new ticker when building the half-open
listing intervals. Settlement dates can lag the associated trade dates.

| Previous ticker | New ticker | First session under new ticker | Filed evidence |
| --- | --- | --- | --- |
| WLTW | WTW | 2022-01-10 | [Willis Towers Watson 10-K](https://www.sec.gov/Archives/edgar/data/1140536/000095017022001932/wtw-20211231.htm) |
| VIAC | PARA | 2022-02-17 | [Paramount 8-K, Class B](https://www.sec.gov/Archives/edgar/data/813828/000081382822000011/viac-20220216.htm) |
| BLL | BALL | 2022-05-10 | [Ball 8-K](https://www.sec.gov/Archives/edgar/data/9389/000000938922000010/bll-20220427x8k.htm) |
| FB | META | 2022-06-09 | [Meta Platforms 8-K exhibit, Class A](https://www.sec.gov/Archives/edgar/data/1326801/000132680122000070/may312022-exhibit991.htm) |
| ANTM | ELV | 2022-06-28 | [Elevance Health 10-Q](https://www.sec.gov/Archives/edgar/data/1156039/000115603922000084/elv-20220930.htm) |
| NLOK | GEN | 2022-11-08 | [Gen Digital 8-K exhibit](https://www.sec.gov/Archives/edgar/data/849399/000110465922115277/tm2229813d1_ex99-01.htm) |

The earlier January 2022 settlement observations for the literal ticker
META match the Roundhill Ball Metaverse ETF's security identifier. That fund
started trading as METV on January 31. Exclude the fund's bars when
reconstructing Meta Platforms' Class A history. Before June 9, join that
Class A security under FB. [Fund ticker notice](https://www.sec.gov/Archives/edgar/data/1683471/000089418922000256/meta497etickerchange.htm) ·
[Contemporaneous security identifier](https://www.sec.gov/Archives/edgar/data/1695664/000169566422000005/q12022.13f.xml) ·
[Meta Platforms 8-K exhibit](https://www.sec.gov/Archives/edgar/data/1326801/000132680122000070/may312022-exhibit991.htm)

Two compact share-class spellings match the dotted cutoff symbols through
the same CUSIPs. The [original receipt](../ops/issue292/sec-ticker-boundaries-20261201.json)
pins the original submissions, the cutoff identity result, and the private
settlement timeline.

The August 30 settlement label `JXXXX` appears once in the retained archive.
Its CUSIP matches the Jacobs Engineering Group predecessor. The August 29 8-K
records that Jacobs Solutions started NYSE trading as `J` that day and that
the predecessor stopped trading. The replay requires `J` throughout the
successor's listing intervals. The predecessor settlement record cannot
establish a successor listing or supply a price or volume bar.
[SEC settlement archive](https://www.sec.gov/files/data/fails-deliver-data/cnsfails202208b.zip) ·
[Jacobs succession filing](https://www.sec.gov/Archives/edgar/data/52988/000119312522232264/d373758d8k12g3.htm)

The retained archive SHA-256 is
`054e40fb1609d56df18caee06063dafbdf50ad9f2af8f1675ac55b0af7e0f946`.
The full 8-K submission SHA-256 is
`6d7541d3d2b2318f4fdddec4bbf56876b3edb3b674f31832ef08e3947ced7290`.
The replay still requires complete listing intervals and permitted,
independently dated market bars.

## Market archive vintage and field audit, December 4, 2026

The retained SEC MIDAS Q3 2022 ZIP has an October 21, 2022 response
last-modified date and a ZIP member timestamp from the same day. The
actual CSV includes a price rank and lit and odd-lot volume metrics.
Its header lacks both the numerical closing price and the total
trade-volume field listed in the current catalog. Across all 23 Q3
sessions within the lookback, it contains the same 447 cohort tickers,
including the documented earlier NLOK symbol and all three tickers absent
from the retained venue directory. These 10,281 matches corroborate
ticker activity. The CSV lacks security identifiers and primary venues.
[SEC per-security files](https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security) ·
[SEC methodology](https://www.sec.gov/featured-topics/market-structure-analytics/market-activity-report-methodology)

A 64 KiB ZIP footer obtained from the Q4 per-security file gives its CSV
a January 24, 2023 timestamp. The HTTP header for that file returns the
Unix epoch and supplies no credible release date. The separate Q4
security-by-exchange ZIP reports a January 26, 2023 last-modified date.
The Q4 checks used metadata only and provide no pre-cutoff bar vintage.
[SEC security-by-exchange files](https://www.sec.gov/data-research/sec-markets-data/market-structure-data-security-exchange)

The HistoricalData.net evaluation sample supplied daily and minute
files for four securities, with two ticker matches in the fixed cohort.
Its eight data files match the bundled manifest. There are 168 matched
daily rows in the lookback, including 84 with different raw and adjusted
closes. The stock methodology describes whole-day consolidated volume
and revisions to historical raw and adjusted fields. The sample's
latest trading date is December 30, its ZIP member timestamps are
December 31, and the included license text is dated 2026. This verifies
the bytes of a later evaluation sample and leaves the exact bar versions
available at the cutoff unverified. The sample daily files lack CUSIPs,
archive security identifiers, primary tapes, and bar availability times.
The other cohort securities would require a separate archive.
[Evaluation sample](https://historicaldata.net/samples.html) ·
[Stock methodology](https://historicaldata.net/methodology.html) ·
[Sample evaluation terms](https://historicaldata.net/terms.html#data-license)

The [aggregate receipt](../ops/issue292/market-archive-vintage-audit-20261204.json)
records the hashes and field checks. Neither source qualifies for the
fixed-cohort screen.

## IEX archive review, December 1, 2026

The retained July 31, 2026 screen audit records the IEX feed, a 120-calendar-day
lookback, a 40-session minimum, a $5 last-price floor and a 500-candidate cap.
The current Alpaca client requests daily bars adjusted for splits and resolves
symbols as of the requested end date. Original IEX trade captures are a
feed-aligned candidate for a separately identified historical screen. A screen
using consolidated closes and volumes would use a different liquidity measure.
[Alpaca daily-bars reference](https://docs.alpaca.markets/us/reference/stockbars)

IEX documented T+1 public release of TOPS and DEEP in its 2021 rule filing.
Its current download page reports that direct PCAP downloads are unavailable.
A metadata-only request for the December 27, 2022 catalog returned HTTP 403.
The Internet Archive reported a January 2024 capture of the general catalog,
after the December 2022 research cutoff. Replay returned HTTP 429. The exact
2022 PCAP versions and their release times remain unverified.
[IEX rule filing](https://www.sec.gov/files/rules/sro/iex/2021/34-93505.pdf) ·
[IEX download notice](https://iextrading.com/trading/market-data/) ·
[IEX historical data terms](https://www.iex.io/legal/hist-data-terms)

The current HF Data Library inventory contains 1,253 ticker files. Of 503
fixed-cohort ticker spellings, 490 appear literally and 13 are absent. The
catalog lists NLOK and FB and omits the renamed tickers GEN and META.
The available file metadata reports modifications in October and November
2026. It establishes the current inventory; each series still needs a dated
share-class join and evidence of the original messages available by the cutoff.
The publisher's methodology reports a fixed intraday window, retrospective
split adjustments, and trade breaks omitted from aggregation. These choices can
change daily close, volume, or eligibility under the price floor. Only public
catalog metadata was read. [HF Data Library API](https://hfdatalibrary.com/pages/api) ·
[Methodology](https://hfdatalibrary.com/pages/docs) ·
[Known limitations](https://hfdatalibrary.com/pages/issues) ·
[Hashed review receipt](../ops/issue292/iex-archive-review-20261201.json)

For an IEX-based replay, bind the exact capture bytes and exchange publication
evidence, review source rights for private use, and specify the trading-session,
trade-condition, cancellation and cutoff-available split rules before ranking.
Join each session to its dated listing and share-class identity. Treat archive
gaps and missing observations explicitly. The current IEX derivatives are
insufficient for that replay.

### Split adjustment through the cutoff

The retained 503-security roster and five complete SEC submissions establish
the following boundaries. Each submission's acceptance time is before the
December 28 cutoff. The first split-adjusted trading session determines the
share basis for a daily close.

| Security | First split-adjusted session | Ratio | Effect on the fixed screen |
| --- | --- | --- | --- |
| NDAQ | 2022-08-29 | 3 for 1 | The lookback starts August 30 on the new share basis. [Nasdaq 8-K](https://www.sec.gov/Archives/edgar/data/1120193/000119312522197571/d346485d8k.htm) |
| CPRT | 2022-11-04 | 2 for 1 | Convert bars from earlier sessions to the cutoff share basis. [OCC notice](https://infomemo.theocc.com/infomemos?number=51286) |
| TECH | 2022-11-30 | 4 for 1 | Convert bars from earlier sessions to the cutoff share basis. [Bio-Techne filing](https://www.sec.gov/Archives/edgar/data/842023/000155837022015710/tmb-20221027xex99d2.htm) |
| PCAR | 2023-02-08 | 3 for 2 | December bars use the share basis in effect before the February split. [PACCAR 8-K](https://www.sec.gov/Archives/edgar/data/75362/000119312522300014/d425318d8k.htm) · [OCC notice](https://infomemo.theocc.com/infomemos?number=51729) |
| PANW | 2022-09-14 | 3 for 1 | The June 2023 index addition falls after the fixed cohort cutoff. [S&P announcement](https://press.spglobal.com/2023-06-02-Palo-Alto-Networks-Set-to-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) |

For a raw bar before an eligible split, divide its close by the share ratio
and multiply its volume by the same ratio. This preserves close times volume
before rounding and puts the last-price filter on the cutoff share basis.
The archive review needs the effective dates and the adjustment basis for
both fields. Alpaca documents its `asof` parameter as a symbol-identity date
and documents the price and volume adjustment separately.
[Alpaca historical bars](https://docs.alpaca.markets/us/reference/stockbars)

The [split evidence receipt](../ops/issue292/sec-split-boundaries-20261202.json)
binds the disclosures to the fixed cohort. The full corporate-action inventory
and the underlying market bars still require verification.

DoltHub's pinned December 28 revision returned 161 split entries across the
lookback. A literal comparison against all 503 cohort tickers found entries
for Copart only. Its November 4 date matches the clearing notice. Its other
date, October 5, precedes the required October 31 shareholder approval.
Bio-Techne's confirmed November 30 split was absent. A targeted query of a
later revision returned the same results for both issuers. Use independently
verified corporate actions when assessing this archive's adjustment basis.
[DoltHub cross-check](../ops/issue292/dolt-split-crosscheck-20261202.json) ·
[Copart quarterly filing](https://www.sec.gov/Archives/edgar/data/900075/000090007522000065/cprt-20221031.htm)

### SEC filing index cross-check

The SEC full-text index search covered all 500 issuer CIKs across the 503
securities. It searched August 1 through December 28, 2022 for stock split,
share split, or split-adjusted basis in six filing families and their indexed
exhibits. The ten issuer batches returned 132 distinct documents from 115
submissions. The audit hashed the index responses and every matched document
and checked the surrounding text for the issuer, ratio, and effective date.
[SEC full-text search](https://www.sec.gov/edgar/search/) ·
[Audit receipt](../ops/issue292/sec-split-notice-index-20261202.json)

Copart and Bio-Techne were the two confirmed splits within the lookback in
the returned documents. Tesla's three-for-one split began trading on August
25, before the August 30 lookback. Incyte's 10-Q describes a September split
for Syros shares that Incyte held, so that action does not apply to Incyte
shares. Other matches included prior-period disclosures and language about
possible future events. The query depends on the filing families and phrases
searched. A complete corporate-action inventory and the price and volume
archive are still required for the replay.
[Tesla split exhibit](https://www.sec.gov/Archives/edgar/data/1318605/000156459022028207/tsla-ex991_6.htm) ·
[Incyte quarterly filing](https://www.sec.gov/Archives/edgar/data/879169/000087916922000010/incy-20220930.htm)

## Dated price archive metadata, December 2, 2026

Kaggle's file-listing API identifies `sp500_stocks.csv` in
`andrewmvd/sp-500-stocks` version **312** with a December 28, 2022 creation time
of **00:57:45.863 UTC** and a size of **177,767,769 bytes**. The adjacent
version 311 file was created on December 27. Version 313's file was created
on December 29, after the cutoff. The timestamps describe the listed files.
The download route returned HTTP 302 for both the pinned and current versions
on GET. The redirects were left unfollowed. The exact version 312 bytes, file
hash, and columns remain unverified.
[Kaggle version 312](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks/versions/312) ·
[Versioned file-listing documentation](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets.md)

The dataset's author describes using yfinance, and Kaggle's current listing
displays CC0. The upstream data sources, permissions for this replay, share
basis, and coverage by security and session require verification for version
312. Qualification also requires the exact file bytes, release evidence, and
dated share-class joins. [Author's source description](https://www.reddit.com/r/datasets/comments/rkgnl4/selfpromotion_sp_500_stock_and_company_data_daily/) ·
[Yahoo Finance data providers and terms](https://help.yahoo.com/kb/SLN2310.html)

GitHub Archive independently records a public push of Stonks revision
`486d75f9428604ba27f194a722180a790ba8a948` on December 28, 2022 at
**02:27:59 UTC**. Its tree has 500 literal filename matches among the 503
cohort symbols. Two cohort symbols have more than one match. The pinned
collector writes date and open, high, low and close fields and leaves out
volume, so the archive cannot supply the liquidity screen. The upstream URL
was supplied at runtime and the tree lists no dataset license. The audit
inspected only file and source metadata for both candidates.
[Pinned collector](https://github.com/Stonks/tickers/blob/486d75f9428604ba27f194a722180a790ba8a948/index.js) ·
[GitHub Archive hour](https://data.gharchive.org/2022-12-28-2.json.gz) ·
[Aggregate receipt](../ops/issue292/historical-price-snapshot-metadata-20261202.json)

### Kaggle archive object verification, December 3, 2026

The version 312 download now resolves to a **40,518,759-byte** Google Cloud
Storage ZIP with generation `1672189089428295` and a last-modified time of
**December 28, 2022 at 00:58:09 UTC**. Two bounded ranges returned the ZIP
end record and central directory. The ZIP64 directory sizes for all three CSV
members match the Kaggle file-listing sizes. The receipt hashes the directory
and end record and records the member checksums. No CSV contents were requested.
[Kaggle version 312](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks/versions/312) ·
[Google Cloud Storage object metadata](https://cloud.google.com/storage/docs/metadata) ·
[Archive verification receipt](../ops/issue292/kaggle-archive-object-metadata-20261203.json)

The object timestamp precedes the December 28 regular-session open by more
than 13 hours. This snapshot cannot supply that day's observed close and
volume. Version 313's catalog timestamp falls after the research cutoff.
The original public release, complete CSV contents, source-use permission
and comparability with IEX remain unverified.

The verified version 312 object has `Date`, `Symbol`, `Adj Close`, `Close`,
`High`, `Low`, `Open`, and `Volume` as its stock CSV fields. The header check
decoded through the first newline and retained zero market rows. A separately
archived public comment linked to the dataset at **19:52:20 UTC on December 28**,
before the cutoff. The link identifies the dataset without a version. A replay
still requires the exact release and field semantics, source-use clearance,
and a join to dated security identifiers and listing venues.
[Dated public reference](https://www.reddit.com/r/literaciafinanceira/comments/zxgun1/comment/j20j44y/) ·
[Header and publication reference receipt](../ops/issue292/kaggle-v312-header-and-reference-20261205.json)

## Consolidated tape archive coverage, November 30, 2026

The public CTA closing-summary index lists files for all **248 NYSE
sessions** from January 3 through December 27, 2022. The CTA specification
describes per-symbol consolidated closing prices and volumes, with a prior-close
indicator when the last price is carried forward. A replay must check that
indicator before treating a price as a fresh session close.
[CTA summary files](https://www.ctaplan.com/files) ·
[CTS specification](https://www.ctaplan.com/publicdocs/ctaplan/CTS_Pillar_Output_Specification.pdf)

The December 27 file reports an HTTP last-modified time of December 28 at
02:11:44 UTC. The December 28 file reports December 29 at 02:18:35 UTC, after
the screen cutoff of December 28 at 23:23:50 UTC. The archive metadata lists a
successful directory capture dated December 7, 2022. The replay returned HTTP
429. The exact December 27 file's original availability remains unverified.
The public CTA symbol-file index begins in May 2025.
[CTA symbol files](https://www.ctaplan.com/symbol-file) ·
[Archived directory metadata](https://archive.org/wayback/available?url=https%3A%2F%2Fftp.nyse.com%2Fcts_summary_files%2F&timestamp=20221228232350)

The hash-verified 503-security identity result contains **351 securities**
whose pre-cutoff filings name only CTA exchanges, **151** whose filings name
only Nasdaq, and **one** whose filings name exchanges in both groups. Those
are venue counts at the filing dates. Dated listing intervals and matching
archive rows are needed for the market replay. The CTA archive is a candidate
for Tapes A and B. Nasdaq Tape C requires a separate source, and the 2022
Daily TAQ specification describes licensed access to the combined historical
files. Research and retention rights for the CTA files still need review.
[CTA coverage](https://www.ctaplan.com/index) · [UTP coverage](https://www.utpplan.com/) ·
[Daily TAQ v3.3c](https://beta.nyse.com/publicdocs/nyse/data/Daily_TAQ_Client_Spec_v3.3c.pdf) ·
[Aggregate metadata](../ops/issue292/cta-archive-coverage-20261130.json)

### Contemporaneous CTA directory capture

Common Crawl captured the NYSE directory at **19:35:30 UTC on December 7,
2022**. The archived listing contains the exact CTA end-of-day summary
filenames for **234 of 248** NYSE sessions, from January 3 through December 6.
The WARC record flags a length-truncated response. All 234 sessions in that
date range are present. The last listed 2022 summary file's size also matches
its current HTTP HEAD response.

The archive records that these filenames were publicly listed by the capture
time. The replay still needs publication evidence for the final 14 sessions
from December 7 through December 27, verified file contents and revision history,
data-use permission, and dated listings. Only the directory HTML and current
file headers were read. The receipt records the WARC byte range and hashes
so the date and filename count can be replayed.
[CTA file format](https://www.ctaplan.com/files) ·
[Common Crawl index](https://index.commoncrawl.org/) ·
[Archive receipt](../ops/issue292/cta-directory-capture-20261130.json)

### December 22 CTA file corroboration

A firsthand report posted on December 28, 2022 at **02:40:50 UTC** linked the
exact December 22 CTA end-of-day CSV on the historical NYSE host and described
reading it. The archived comment records no edit and was collected on January
6, 2023. The current NYSE file returns HTTP 200 on HEAD with a 35,158,759-byte
content length and a December 23, 2022 02:22:53 UTC last-modified time.
[Contemporaneous report](https://www.reddit.com/r/algotrading/comments/zwwufb/finding_accurate_historical_data_is_hard/j1xepdf/) ·
[Archived comment metadata](https://api.pullpush.io/reddit/search/comment/?ids=j1xepdf) ·
[CTA archive](https://ftp.nyse.com/cts_summary_files/)

The report corroborates availability of the named file on one of the 14 dates
beyond the Common Crawl capture. Verifying the exact bytes and revision history
for the replay still requires independent archive evidence and a source-use
decision. The public receipt contains timestamp metadata, file headers and
the digest of the privately retained archive response.
[Corroboration receipt](../ops/issue292/cta-dec22-corroboration-20261201.json)

### Nasdaq volume archives and Tape C

Nasdaq Trader lists one Nasdaq-listed volume workbook for each month of 2022.
On November 30, 2026, HTTP HEAD returned 200 for January, November and
December. Their last-modified timestamps were September 21, 2026 at
08:54:35, 08:54:36 and 08:54:36 UTC respectively. These headers establish
current access. The original release dates, daily closing prices, and
permission to retain and replay the data remain unverified. The index mentions
historical FTP access and lists terms for commercial and academic use.
[Nasdaq volume index and terms](https://www.nasdaqtrader.com/trader.aspx?ID=marketsharedaily)

Nasdaq Fundamental Data documents a T+1 file with security classes, optional
CUSIPs, previous consolidated close and share volume. The previous close is
corporate-action adjusted and can carry forward when the stock did not trade.
Nasdaq describes secure subscriber downloads for the current business month.
Access to the original 2022 issues within the project budget remains unverified.
[Nasdaq Fundamental Data](https://www.nasdaqtrader.com/Trader.aspx?id=FD) ·
[Field definitions](https://nasdaqtrader.com/content/technicalSupport/specifications/dataproducts/fdcompletespec.pdf)

The SEC's public MIDAS files contain daily volume metrics and a price rank.
The published metrics omit closing prices and generally exclude off-exchange
trades, opening and closing auctions, and off-hours trading. The replay still
needs consolidated share volume and closing prices.
[SEC dataset fields](https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security) ·
[SEC volume methodology](https://www.sec.gov/securities-topics/market-structure-analytics/midas-feedback)

For Tape C, the UTP specification identifies the final Closing Trade Summary
(category A, type Z) as the message with per-symbol consolidated close and
volume. The nominal 20:10 Eastern final release for December 28 would fall at
01:10 UTC on December 29, after the cutoff. Earlier summaries that day carry
preliminary figures. The remaining acquisition target is an authorized archive
of the original final messages or a source with equivalent fields and
independently verifiable releases. The 2022 listing intervals must also tie
each symbol to the retained share class through the lookback. This review
used documentation and response headers only.
[UTP binary output specification](https://www.utpplan.com/DOC/UtpBinaryOutputSpec-1.2a.pdf) ·
[UTP message processing notice](https://www.nasdaqtrader.com/TraderNews.aspx?id=UTP2019-17)

### All-tape Nasdaq summaries and the December 28 cutoff

Nasdaq Last Sale Plus is a candidate for a consolidated replay across
Tapes A, B and C. Nasdaq's May 2021 update added consolidated open, high,
low and close to the existing consolidated volume. It documents three
cumulative summary transmissions. On December 28, 2022, the nominal
16:15 and 17:00 New York transmissions fall at 21:15 and 22:00 UTC,
before the 23:23:50 UTC cutoff. The 20:15 final transmission falls at
01:15 UTC on December 29, after the cutoff. These times describe the
schedule. The actual release and revision of each archived observation
still need verification.
[Nasdaq technical notice](https://classic.nasdaqtrader.com/TraderNews.aspx?id=dtn2021-7) ·
[SEC implementation filing](https://www.sec.gov/files/rules/sro/nasdaq/2021/34-91526.pdf)

Databento's `EQUS.SUMMARY` daily `ohlcv-1d` bars represent the final 20:15
summary, including post-market volume. Its `statistics` schema identifies
the earlier releases separately. A final-summary replay targets December 27
as the latest possible eligible session under this schedule. Using a
preliminary December 28 summary requires a separately specified policy,
its exact archived release, and a fresh screen-to-dataset binding. The
consolidated measure also differs from the retained IEX-only screen.
Authorized 2022 archive access within the project budget remains unverified.
[Databento summary specification](https://databento.com/docs/datasets/equs-summary#end-of-day-summary)

Databento's separate raw CTA and UTP packet-capture archive starts on
**April 24, 2024**, after the 2022 lookback. Databento lists a minimum
price of $1,400 per month for each archive. Its normalized Equities Summary
was introduced in January 2025, and preliminary close statistics were added
to that product in August 2025. Those product dates leave the historical
coverage and exact release of any backfilled NLS+ statistics unverified.
[Raw capture announcement](https://databento.com/blog/cta-utp-sip-pcaps) ·
[Equities Summary launch](https://databento.com/blog/introducing-databento-us-equities) ·
[Preliminary-summary release notes](https://databento.com/docs/release-notes/release-notes-data#2025-08-26)
