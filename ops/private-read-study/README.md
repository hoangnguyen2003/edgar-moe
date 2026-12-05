# Separate personal-portfolio hosted read study (#290)

The replacement setup binds **November 29 at 20:00 UTC** through
**December 6 at 20:00 UTC** to a new protected Hobby preview and SELECT-only
reader. Setup verified four native query paths, 15 redacted query plans
and a pre-start trace. Those requests contribute zero measurement samples.
[Replacement setup evidence](evidence/restart-20261129/)

On December 4, Vercel's token inventory confirmed that the existing
project-scoped trace credential expires at **05:29:13.361 UTC on December 6**.
The project, deployment host and token metadata matched the existing study
configuration. The GitHub expiry guard now uses that timestamp. Under the
hourly schedule, the correction makes six more pairs eligible for trace
attribution. The last 14 scheduled pairs fall after expiry. If they run
with this credential, the observer records their HTTP and database evidence
with platform startup marked unobserved.
[Redacted expiry verification](evidence/trace-expiry-20261204.json)

The November 27 study stopped after 11 of 168 pairs. All 22 HTTP reads
passed. One provider trace was unavailable, and the correlation command
returned a failure after writing a valid degraded receipt. GitHub disabled
the observer and the dedicated Worker Cron was removed. The replacement
counts only the pairs in its own window. [Interrupted-window summary](evidence/interrupted-20261127/summary.json) · [Failed run](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/46115948158) · [Cron shutdown](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/46282484534)

The 24-hour delivery pilot closed with 24 confirmed slots and zero duplicates
or missing slots. Its finalizer verified Cron removal and then disabled
itself. The new observer uses a dedicated GitHub branch for atomic slot
claims. GitHub confirmed that the first setup write succeeded and preserved
its contents when the duplicate was refused. [Delivery closeout](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/45979796196) · [Ledger verification](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/46037838828)

The November 15–22 measurement window ended with 17 of 168 scheduled pairs.
The [November 22 closeout](#november-22-final-result) preserves that window's
coverage and latency cohorts. Its [restart packet](evidence/restart-20261115/)
retains the previous setup verification and query plans.

The earlier setup chronology below describes the original November study.
See [the November 6 free-plan recovery](FREE-PLAN-RECOVERY.md) for the verified
Hobby cold/warm metadata path, credential dependencies and alternatives reviewed. The new service and
observer do not reopen the expired #361 pilot, reset its ledger, or touch #156's
active scheduler. The public application continues serving its synthetic fixture
and withholding prospective research routes.

## Backlog choice

The November 5 review found three open issues:

| Issue | Remaining dependency | Effort / earliest completion |
| --- | --- | --- |
| #156 | Already activated finite observation; real forecast margins still required. | November 5–7 observations, then evidence review; continue separately. |
| #290 | A fresh isolated SELECT-only target and protected hosted service, provider attribution, seven real days and comparisons. | Bounded implementation/setup plus at least seven days; existing account access makes this the next practical candidate. |
| #292 | Historically available listing/security identifiers, source-version evidence and the complete research chain. | External historical evidence remains unavailable; duration cannot be honestly estimated. |

#290 is the quickest remaining issue to advance without acquiring a historical
data source. It cannot be closed immediately or by substituting local/synthetic
timestamps for seven hosted days. The completed work for #275/#288 is separate.

## Account observations and access boundary

On November 5, the official pinned Vercel CLI refreshed existing account
authentication. Fixed-target read-only API checks verified the separately named
private project's identity, Singapore region, deployment protection on **all**
deployments, and the owner's active **Hobby** plan. No application request,
deployment or project mutation occurred. Private account/project identifiers and
credentials are retained only in ignored owner-only preflight files.

After fresh owner authorization, fixed-target Neon metadata checks verified the
intended PostgreSQL 18 project in Singapore. The owner then supplied the current
organization Billing page: **Free Plan**, 1 GB storage, 100 compute hours and ten
branches per project. The organization-details API returned HTTP 404, so its
response is not used as plan evidence. Project inventory returned four existing
branches and four idle endpoints, three of them disabled.

Actual schema-only creation checks exposed two constraints that the general
branch count did not establish. Neon requires a read-write endpoint to load a
schema-only branch. With the required endpoint fixed at 0.25 CU and default
scale-to-zero, both documented schema-only initialization modes returned
`ROOT_BRANCHES_LIMIT_EXCEEDED`. The setup did not fall back to cloning data or
remove an existing branch. An attempted fresh empty project in the same bound
organization was also refused with HTTP 404 under the saved access.

The owner then completed fresh organization-scoped sign-in. API checks confirmed
the Free plan and a separate empty PostgreSQL 18 project was created in Singapore,
with one endpoint fixed at 0.25 CU and default scale-to-zero. It contains the
invented fixture below and a dedicated SELECT-only reader with a two-connection
limit. Existing project data, roles, branches and endpoint settings stayed
unchanged. This new setup does not extend the old pilot.

Five native setup reads now passed all four real routes, including a repeated
performance read, using verified TLS and required channel binding. Postflight
confirmed unchanged schema/fixture and zero remaining reader sessions. An earlier
attempt refused when remote backend cleanup had not finished at the first
post-close check; that failure remains retained. The adapter now polls for up to
one second, with the observer query timeout still enforced, and returns success
only after absence is actually observed. Persistent sessions still refuse; no
application read or connection is retried. These are setup reads, not a hosted
HTTP observation week. The measurement policy and observer remain inactive.

Four further native setup reads captured fifteen parameter-free, redacted
`EXPLAIN (ANALYZE, BUFFERS)` plans for the real status/page/filter/performance
SELECTs. All four routes passed, the fixture/schema stayed unchanged, and the
postflight reader count was zero. These plans were warm (all shared-block reads
were zero); their execution times ranged up to 12.736 ms. They are database-plan
evidence, not hosted request latency percentiles or cold-start evidence.

A new, empty Vercel project on the existing Hobby account now runs the unbound
service in Singapore, protected on **all** deployments. It has a fresh application
bearer and platform automation bypass, but **no database URL or study policy**.
The first CLI deployment automatically became this new project's production
deployment; its alias is protected, and no existing project's alias changed.
Three setup requests verified platform sign-in (302), application authentication
(401), and refusal of authenticated unconfigured reads (503), with no-store
responses. The eventual study deployment must explicitly select preview.

The provider events API returned the three request records but no runtime log
entries for this setup. Function start type was **unobserved in that initial events-API check**.
The November 6 session-trace verification now supplies provider startup evidence
without the paid invocation-event query; see the recovery note above. The existing
OAuth CLI credential was refused when minting a project-scoped automation token
(403, `Cannot create tokens for this app.`). The local helper is prepared to take
a new temporary classic setup token through hidden Terminal input, request an
eight-day token for only this new project, verify access, and revoke only the
specifically named temporary bootstrap token. It does not enable the observer.
The project scope and expiry still require final inspection before any credential
is placed in the observation environment. No CLI refresh credential is exported.

Before activation, complete provider start/resume capture, bind a fresh whole-hour
168-hour policy and matching database-reader expiry, deploy the SELECT-only URL
only to the protected study service, and verify the HTTP path. The current reader
has only a provisional one-day setup expiry. There are **zero hosted measurement
days**; neither setup HTTP responses nor native route reads count toward the week.

## Proposed workload and hosting scope

For this personal portfolio, the proposed planning workload is **10,000 invented
forecast records and 5,000 settled labels**, representing 500 fictional issuers,
four filing events per year and five years of retained observations. This is a
declared capacity assumption, not measured user traffic or an alpha result.
Keep ordinary small expert dictionaries and the real status/page/fixed-filter/
performance methods; include the 5,000-pair uncertainty branch. The older
120k/60k wide-row local experiment remains a separate stress case, not a baseline
to pool with this profile.

The declared volume has now passed an actual disposable local PostgreSQL 18
check: 10,000 invented forecasts and 5,000 labels across twenty filing quarters,
using 10,706,944 bytes for public table/index relations. Half the fictional
issuers are labeled in every quarter, exercising the real uncertainty branch
across twenty nonempty calendar months. All four real application routes passed,
as did a second performance read. Fifteen SELECT query shapes have redacted
`EXPLAIN (ANALYZE, BUFFERS)` plans after planner statistics were prepared. Each
reader closed; postflight found zero reader sessions and unchanged fixture/schema.
Only the newly created local cluster was removed. These five route samples are
not a hosted observation, percentile baseline, provider-start/resume proof or SLO.
The source/hash-bound operational packet is retained in ignored owner-only
artifacts. Current included headroom must still be checked before live setup.

The intended study deployment is a **new protected preview** in the new isolated
Vercel project, staged from the minimal service bundle. Its synthetic-only Neon
database/reader must be bound to the study window before activation. Existing
databases, branches, roles, old deployments, P0
namespaces, records and retained copies stay unchanged. Do not copy provider
research rows into the study or reuse the expired pilot role/allowance. If that
isolated target is unavailable under current included allowances, stop before
creation; no paid plan, upgrade, fallback vendor or keep-warm loop is authorized.

## Implemented source boundary

`scripts/stage_private_read_study.py` stages a new ignored owner-only bundle. It
reuses the existing reviewed 15-file portable kernel/application closure from
Git commit `3077310593bdaa1f4ac0087d207d565936c73a6f` and its fixed SQL. It adds
the new FastAPI adapter, Singapore preview config and an explicit Python 3.12
version. The entire runtime dependency closure is pinned to `uv.lock` versions
and distribution hashes with `--require-hashes`. No credentials, target policy,
dotenv file, research dataset or deployment authority is included. Staging is
not deployment and does not prove current hosted compatibility.

The service receives only a dedicated SELECT-only native Postgres URL and new
study bearer. It rejects old pilot names, writer-environment fallback, poolers,
libpq environment overrides, unverified TLS and disabled channel binding. Both
hosted connections explicitly use the hash-pinned `certifi` CA bundle; a
serverless image does not need an operator-created `~/.postgresql/root.crt`.
No environment-selected CA path or weaker TLS mode is accepted. Its separately
bound policy fixes an absolute **168-hour** window and complete kernel target/
schema/fixture/SQL hashes. Before/after that window it refuses without a database
connection. All paths authenticate; no public health/docs/CORS route or arbitrary
query/SQL is exposed. Responses remain private and non-cacheable.

The reader uses the existing same-snapshot integrity/role/fixture checks and
actual application DTO/query methods. A second connection with the **same
SELECT-only credential** checks reader presence and disappearance. Every request
rolls back, closes its reader and observer, and returns success only after
absence is verified. Driver text, connection strings, rows and identities never
enter failure bodies or timing headers. Reader errors stop that process.
Connection-acquisition, integrity, service and whole-lifecycle times remain
separate; the observer's database-wakeup overhead is included in HTTP/lifecycle
time rather than hidden as query performance.

This is a different study profile, not the old P0 global admission controller.
GitHub serializes the observer; the dedicated database role must enforce two
connections and the kernel enforces statement/transaction bounds. The app's
single-process semaphore is **not** a deployment-wide HTTP/read ceiling. The
published 360-attempt traffic model is an observer budget, not a claim that all
authenticated callers share a persistent global counter. No old global-limit
claim is transferred to this profile.

## Observation and stop contract

The new workflow is dormant unless the explicit repository activation flag is
set. It receives only HTTP bearer/platform-bypass credentials, never any database
credential. Each hourly invocation makes at most two fixed-route requests, 30
seconds apart, rotating status/page/ticker-filter/performance. It does not retry
the first failure or backfill missing hours. The declared full week has 168
pairs (336 measurement requests) plus 24 separately reserved setup verification
reads. A failed probe or redacted receipt disables **only this observer** through
a separate job with no study/provider/database secrets. #156 is unaffected.

The probe retains status, body size, edge-cache category, policy/host hashes and
bounded numeric timings. It discards response bodies, redirect destinations and
driver messages. It refuses cached responses on the private no-store routes.
Vercel consumes `Vercel-CDN-Cache-Control` before sending responses to clients,
so the external probe validates the client policy and any forwarded CDN policy
without requiring that internal header. See [Vercel's cache contract](https://vercel.com/docs/caching/cdn-cache).

`process=first` means only the first admitted read in that app process. It is
**not** Vercel cold-start evidence. Provider startup evidence now comes from complete, matching free session traces,
with request-time boot/init distinguished from complete invocations without
startup. Neon endpoint metadata is captured in separate steps before/after the
read pair; its idle-to-active label is pair-level evidence. Missing evidence
remains `unobserved`. The signed observer keeps collecting after an exhausted
transient trace lookup only when both admitted HTTP reads pass and each trace
is either valid or refused for delayed ingestion or temporary unavailability.
It retains the degraded receipt in the final report. Authorization, trace
integrity, HTTP or database-state validation failures still stop the observer.
The existing public synthetic cache baseline is a separate
environment/cohort and cannot supply missing private database-read days.

After seven actual consecutive dates, retain all failed/missing/duplicate slots,
separate cache/process/provider/route and commit cohorts, and compare p50/p95/p99,
sample sizes and transport/contract/semantic error rates with a matched local
baseline. Safe representative-volume plans must use the freshly audited reader
and fixed bounded EXPLAIN tool. Small samples can justify **no SLO decision**;
do not manufacture an alert threshold. Source/publication holds, frozen v1 and
append-only forward records remain unchanged.

Live setup receipts and the active window, when enabled, are recorded separately.
Setup checks are not seven-day observations and do not establish issue completion.

## Synthetic performance preparation

A free-preview setup attempt returned HTTP 503 at `snapshot_postcheck_refused`.
The original 5,000-pair / 1,000-draw uncertainty bootstrap took longer than the
unchanged five-second idle-transaction limit on hosted compute. The separate
study adapter now supports a policy-pinned `study-preparation.json` containing
only the already public invented inputs. No final interval is packaged.

For the performance route, the **original frozen algorithm executes during the
HTTP request before either database connection opens**. Its existing bounded
process cache is then used by the real same-snapshot registry read. The kernel
must report exactly one cache hit and no cache miss; otherwise the adapter
refuses. The fixture, schema, SQL, DTO, bootstrap count/seed and all database
limits remain unchanged. Exact float/time/order equality with the SELECT-only
fixture was checked before deployment. Inputs are serialized during staging
rather than regenerated on Linux, avoiding platform `sin`/`cos` rounding drift.

`preparation_us` retains this CPU cost. It is included in `lifecycle_us` and
client HTTP time, and excluded from connection/query/snapshot time. Initial
performance preparation and subsequent cache reuse must be reported separately;
the lower snapshot service time must never be advertised as total latency.
The adapter adds preparation overhead even on warm requests. This is a distinct
instrumented synthetic cohort, not a claim that the original public application
has this optimization or that arbitrary changing datasets can be preloaded.

The matched native local baseline now also uses this adapter. It has 100 warm
samples per route plus four initial-route samples, a disposable PostgreSQL 18
Unix socket without TLS, and fifteen bounded SELECT plans. It must remain
separate from hosted HTTP/TLS/provider-start and database-resume cohorts.

The 168-hour policy may start on a UTC minute boundary. Hourly slots are still
relative to that absolute start; no missing slot is replayed. A manually
triggered setup verification run must be marked and excluded from scheduled
measurement totals, with its run ID retained.

## November 6 study setup

The corrected preview passed all four real routes, including the original
performance uncertainty work (about 6.0 seconds of measured preparation and
8.5 seconds of full HTTP latency on its initial check). The first authenticated
Actions pair and its provider/database metadata passed. See the
[redacted activation packet](evidence/activated-study-20261106/).
The manual verification run `42186545986` is excluded from scheduled totals.

That policy ran from **2026-11-06 08:15 UTC through 2026-11-13 08:15 UTC**.
Its GitHub-scheduled observer targeted 168 hourly pairs and 336 reads, rotating
the four routes. See the [November 13 result](#november-13-final-result) for
the observed counts.

## Automatic report and shutdown

`finalize-private-read-study.yml` checks the absolute end without contacting the
application, Postgres or either hosting provider. After the window and a
five-minute in-flight grace, it uses a read-only Actions credential to collect
main-branch, first-attempt artifacts from the configured window.
For Cloudflare delivery it selects signed `workflow_dispatch` observations
and reconciles their claims against one pinned ledger commit. For the earlier
GitHub delivery it selects `schedule` runs. It retrieves original attempt
metadata after reruns, validates ZIP paths and receipt hashes, and separates
collector commit, route, pair phase, cache, provider startup, database-pair
state and process cohorts. Manual setup runs contribute zero measurements.

The final packet contains Markdown and JSON p50/p95/p99 summaries, per-cohort
HTTP/contract error counts and rates, and the original receipts. The local
references include the native Postgres service timings for all four routes
and the [original #289 SQLite benchmark](../../reports/forward_read_path_benchmark.json)
for performance. The SQLite archive reports five cache-cleared samples with
p50, p95 and exception count, and twenty warm samples with p50. The report
leaves unrecorded statistics blank, including SQLite p99. It describes the
different percentile methods and error definitions for those samples and
hosted HTTP. Clearing the local bootstrap cache gives no evidence about
serverless startup or database resume.

The finalizer attaches hosted setup plans when a `restart-*` setup packet supplies an
`observer-target.json` matching the start, expiry, policy hash and deployment
host hash, and its `SHA256SUMS` verifies both that receipt and `plans.json`.
The plans must carry the same policy and verify SELECT-only setup with zero
measurement samples. A missing, ambiguous or invalid match leaves timing
collection available with the setup evidence status recorded in the report.
The packet is redaction-checked and retained for 90 days. For the November 29
window, the earliest closeout is **December 6 at 20:05 UTC**. The completion of
the final signed observation can queue the finalizer. Scheduled and manual
finalization remain available after the grace period if that trigger fails.

1. Open the [finalizer runs](https://github.com/hoangnguyen2003/edgar-moe/actions/workflows/finalize-private-read-study.yml)
   and locate the run with an uploaded `private-read-study-final-<run-id>`
   artifact. Successful pre-expiry runs can finish without producing a report.
2. Verify `SHA256SUMS` for the JSON files and review `summary.json`. Match the
   November 29 and December 6 window, check the receipt count against 168
   signed pairs and 336 modeled reads, review missing and duplicate slots,
   and confirm `slot_claim_verification.status` is `verified` and
   `window_setup_evidence.status` is `matched`. Review the actual latency,
   error and startup cohorts and the attached SELECT-only plans before
   deciding whether the issue can close.
3. Verify that the **Remove Cron only for the retained study window** step
   reported `cron_active: false` and that both
   `observe-private-read-study.yml` and `finalize-private-read-study.yml`
   are disabled. The Cloudflare stop runs only after the report is retained,
   and the GitHub shutdown runs after the Cloudflare stop succeeds. The app's
   absolute window and reader credential expiry independently stop reads.

The report preserves incomplete coverage and separately records observation
failures. Shutdown still runs after an incomplete report is retained.

This automation neither asserts acceptance nor closes the issue prematurely.
Coverage and metadata quality require review after seven real days; no alert
threshold is invented for small tail samples. Bootstrap cache state is not
separately emitted, so preparation timing is retained without inferring cache
state from its duration. The dedicated Neon metadata key has no native expiry;
revoke it after the study. Set `STUDY_TRACE_EXPIRES_AT` in the hosted study environment to the
scoped Vercel token's reviewed UTC expiration when it is known. After that
time the signed observer skips trace requests, retains valid HTTP and Neon
evidence, and marks platform startup as unobserved. A temporary provider
session error follows the same evidence path. Authentication and identity
refusals outside those cases still stop collection.

## November 9 interrupted collection

The observer stopped after a failed platform metadata lookup, despite two
successful native reads. See the [recovery evidence and unchanged-window
rules](evidence/recovery-20261109/). A bounded transient metadata retry and
independent database-pair correlation fix are prepared; activation must use
the tested code on main. Already missing hourly slots remain missing, and the
current run cannot attain its predeclared complete-coverage target. Waiting
alone cannot repair this interruption or replace those observations.

## November 13 final result

The window expired and finalizer run `43425554275` retained the final packet
and disabled both observer/finalizer workflows. The actual result is
**incomplete: 12 pairs, 24 reads, three observed UTC dates and 156 missing hourly
slots**. Zero HTTP/contract errors coexist with one refused platform trace,
one degraded pair and one failed workflow. See the
[separately bound reanalysis](evidence/closeout-20261113/summary.md) and
[all-open-issue recovery review](../../docs/open-issue-closeout-20261113.md).
At that closeout, no expired slot was replayed and no replacement window had
started. The separately bound November 15 restart is described above.

## November 22 final result

The replacement window ended at 15:00 UTC on November 22. The
[retained GitHub Actions report](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/45329321540)
records **17 of 168 scheduled pairs and 34 of 336 modeled reads** with zero
HTTP or response-contract errors. One platform trace was refused, all reads
bypassed the edge cache, and 151 hourly slots were missing. Observations
spanned just under six and a half days. The report keeps its latency cohorts
and local comparison, and issue #290 remains open.

The report upload succeeded. The shutdown job then failed when GitHub rejected
the request to disable the observer that had already stopped. The expired
finalizer was disabled separately and both workflow states were verified. The
shutdown job now checks each workflow's state before disabling it and confirms
the state again if a disable request fails.

A [scheduled observer run after expiry](https://github.com/hoangnguyen2003/edgar-moe/actions/runs/45039493088)
made two Neon endpoint metadata requests. The application probe reported zero
HTTP requests. The observer now checks its absolute window before any step
that uses provider credentials. A first attempt outside the window or any
rerun skips observation and leaves the expired study for the finalizer to
report. In-window attempts retain their existing failure and evidence handling.

## Scheduled delivery preflight

The [delivery preflight workflow](../../.github/workflows/study-delivery-preflight.yml)
uses a standard GitHub runner in this public repository. It checks whether
scheduled jobs reach all 24 hourly slots when GitHub has four candidate trigger
times per hour. It records the actual UTC step time in a log receipt. A manual
dispatch verifies the job setup and carries no scheduled slot. The job loads
no secrets, uploads no artifacts and makes no application or hosting-provider
requests. The separate shutdown job disables only this preflight.

For a finite test, set the repository variable `ISSUE290_DELIVERY_STARTS_AT` to
an upcoming UTC hour in `YYYY-MM-DDTHH:00:00Z` form. The first run after 24 hours
disables the preflight. Count distinct slot numbers from first-attempt scheduled
receipts. Count repeated slots, missing slots and the delay from the beginning
of each slot separately. Any missing slot leaves this delivery test incomplete.
A complete preflight would support another study window after a separate
at-most-once per-slot guard is in place. Its receipts carry zero measurements
for issue #290.

### Independent delivery preflight

Use a separate Worker, configured from
[`wrangler.study-delivery.toml.example`](../scheduler/wrangler.study-delivery.toml.example),
and the [external delivery workflow](../../.github/workflows/study-external-delivery.yml).
The example starts with Cron disabled. Provision the Worker with a
repository-scoped GitHub Actions dispatch token and a newly generated
64-character lowercase hex HMAC key. The same HMAC key belongs in the
`hosted-study-delivery` GitHub environment. The repository start variable
`ISSUE290_EXTERNAL_DELIVERY_STARTS_AT` and Worker variable
`STUDY_DELIVERY_STARTS_AT` use the same upcoming UTC hour in
`YYYY-MM-DDTHH:00:00.000Z` form.

A one-day trial uses `17 * * * *` after configuration and allows time for
Cron propagation. The Worker sends one signed dispatch per invocation and
rejects timestamps outside the window. Review one authenticated receipt per
hour, with duplicates and missing hours visible. The receiver has no
application, hosting or database credential and
each receipt records zero study measurements.

For GitHub-managed setup, the
[management workflow](../../.github/workflows/manage-study-delivery.yml)
reads `STUDY_DELIVERY_CLOUDFLARE_ACCOUNT_ID` and
`STUDY_DELIVERY_CLOUDFLARE_TOKEN` from `hosted-study-delivery`. Create the
dedicated Worker first and scope the Cloudflare token to that Worker.
`VERIFY` reads only its status. `START` also reads
`STUDY_DELIVERY_GITHUB_TOKEN` and `STUDY_DELIVERY_SIGNING_KEY`. It uses the
same GitHub start variable as the receiver and requires at least 20 minutes
before the selected start to allow Cron propagation. It refuses an already
active Worker. `STOP` removes the known Cron and verifies the result.

The [delivery finalizer](../../.github/workflows/finalize-study-delivery.yml)
records the 24-slot result in its Actions log after the trial and a ten-minute
grace period. It then verifies the active Worker's start matches the recorded
window, removes that Cron, and disables its own schedule. Incomplete trials
produce a report and follow the same shutdown path. If the report or Worker
check fails, the finalizer remains enabled for the next attempt. Enable this
workflow again before a future trial.

GitHub can delay or miss scheduled workflow runs. The [completion-triggered
backup](../../.github/workflows/trigger-study-delivery-closeout.yml) uses a
successful receiver run created during the final slot to queue the same
finalizer after its grace period. Earlier completions exit promptly. If the
last receiver run is missing or fails, the scheduled and manual closeout
paths remain available.

If the schedule is active but GitHub receives no signed receipt, run
`DIAGNOSE` during the configured trial. It observes the next existing
scheduled invocation through a temporary Worker tail, then deletes the tail.
The run reports only event timing, outcome, and a predefined error category.
It needs no GitHub dispatch token or signing key and does not redeploy the
Worker, modify its Cron, or trigger any application or database reads.

`CHECK_GITHUB` isolates the dispatch credential from the Cloudflare runtime.
It uses that credential to request a setup-only receipt from the existing
receiver on main. The setup job reads no secrets, records zero study requests,
and contributes no scheduled slot.

#### Reconcile delivery receipts

Run the report from the repository after authenticating `gh` with Actions read
access. Use the exact start from the management receipt.

```sh
python3 -m scripts.report_study_delivery --starts-at 2026-11-26T05:00:00.000Z
```

Each of the 24 slots has a confirmed, duplicate, missing, or pending status.
The report records rerun IDs and keeps the evidence from the original attempt.
For a verified receipt the report joins the nominated time to GitHub's run
creation, job start, and verification times. It lists runs without usable
proof by run ID and excludes setup checks. An elapsed hour without a receipt
is missing evidence. Provider-side trigger timing still requires a Worker
trace. The report retains only selected identifiers and timing fields. Each
receipt contributes zero hosted-read samples.

The offline [admission ledger](../private-read-admission/README.md) includes an
atomic slot-claim contract for a future seven-day observer. Live use requires
the previously planned protected target, a fresh window, and a trusted
integration that verifies the signed dispatch before acquiring the claim.

#### Seven-day observer intake

The November 29 study uses `ISSUE290_STUDY_DELIVERY_MODE=cloudflare`. Each
activation binds a dedicated measurement sender, a fresh UTC-hour-aligned
168-hour policy, a protected fixture deployment and reviewed credentials.
The one-day delivery Worker signs preflight receipts.

The [measurement Worker](../scheduler/study-observation-worker.mjs) dispatches
`observe-private-read-study.yml` on main with `scheduled_at` and `signature`.
Its start, expiry, policy and host commitments use
`STUDY_OBSERVATION_STARTS_AT`, `STUDY_OBSERVATION_EXPIRES_AT`,
`STUDY_OBSERVATION_POLICY_SHA256` and `STUDY_OBSERVATION_HOST_SHA256`.
It uses a repository-scoped `STUDY_OBSERVATION_GITHUB_TOKEN` and the signing
secret. The signature is lowercase hex
HMAC-SHA256 over six newline-separated fields, with no trailing newline:
`edgar-moe/private-study-observation/v1`, the start, the expiry, the policy
SHA-256, the deployment host SHA-256, and the nominal minute-17 timestamp.
Use UTC timestamps in `YYYY-MM-DDTHH:mm:ss.000Z` form and the UTF-8 text of
the dedicated 64-character lowercase hex `STUDY_OBSERVATION_SIGNING_KEY`.

The admission job uses its short-lived GitHub Actions token to add a file to
the dedicated `ops/study-observation-claims` branch. The filename is a hash
of the policy, target, window and slot commitments. The file records only the
run ID and nominal time. The GitHub Contents API requires an existing blob
SHA for updates. Admission sends a create request without a blob SHA and
accepts only a newly created file. The observer can access its hosted endpoint
or provider metadata after admission succeeds. A reserved slot stays spent if
work fails or returns late. Retain the ledger branch through closeout. The
finalizer selects first-attempt signed-observer runs and checks each recorded
timestamp against its slot. [GitHub Contents API](https://docs.github.com/en/rest/repos/contents#create-or-update-file-contents)

The [observation schedule manager](../../.github/workflows/manage-study-observation.yml)
reuses the isolated delivery Worker after the 24-slot pilot closes. The start
job verifies complete pilot coverage, disabled pilot closeout, enabled study
workflows and a working claim ledger. `CHECK_CLAIM_STORE` creates the ledger
branch if needed and tests a scratch claim before the study is configured. The
first write must succeed, the second must be refused, and readback must match
the first record. The check retains the setup record and uses only the GitHub
Actions token. The start job then uploads both Worker
modules with Cron absent and checks the active window and target commitments
before enabling the hourly trigger. The finalizer removes that Cron after
retaining the seven-day report and verifying the same expired bindings.

Completion of the last signed observation triggers the existing finalizer.
The report job checks that the workflow run owns the final slot's claim for
the configured window, policy and target. It waits through expiration and the
in-flight grace before reading artifacts. Earlier observations exit before
reading the claim store. The scheduled and manual finalization paths remain
available if the final observation fails or its completion event is late.

At closeout, the report also pins one immutable snapshot of the claim branch
and checks the Git blob for every retained signed receipt. The report records
the ledger commit, matched receipt count, and any unverified slots. Missing
or mismatched claims, or an unavailable ledger, leave the report incomplete.
The finalizer still retains the available measurements before handing off
to shutdown.

`VERIFY_ACTIVE` reads the active Worker version with the existing scoped
token and reports whether it exposes a scheduled handler and the expected
bindings. It prints booleans only for the bindings and makes no deployment
or scheduling changes. A successful metadata check establishes deployment
configuration. Delivery still requires a real scheduled receipt.

`CHECK_EXPIRY` reads GitHub's dispatch-token expiration header and
Cloudflare's account-token verification metadata. Its result retains only
HTTP status, the enumerated Cloudflare token status, and any provider-reported
expiration timestamps. Both requests use read-only metadata endpoints.
An absent expiration is shown as unknown.
[Cloudflare token verification](https://developers.cloudflare.com/api/resources/accounts/subresources/tokens/methods/verify/)

Cloudflare may report a trigger timestamp later than the nominal Cron
minute. The Worker accepts in-window timestamps within five minutes of
the slot and signs the canonical minute-17 time. A late trigger beyond
that bound, or one received before its reported time, still makes zero
dispatch requests. Tail diagnostics record the bounded time offset and
the dispatch outcome when available.
