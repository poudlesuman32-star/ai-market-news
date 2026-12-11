# PPI R11 Batch-4 Progress Status

**Status date:** December 11, 2026 UTC  
**Program:** PPI R11 cumulative shadow validation  
**Batch-4 state:** **REGISTERED — countable under contract revision R3 and merged into the authoritative registry after a validated immutable dossier**  
**Authoritative R11 registry:** **16 / 80 approved tickers and 4 / 20 countable batches**

## Frozen batch-4 scope

Batch 4 remains the exact frozen queue cohort:

`STM, ON, NXPI, MCHP`

The cumulative batch-4 cohort is:

`AAPL, MU, NVDA, AMD, AVGO, INTC, TSM, ARM, QCOM, MRVL, GFS, TXN, STM, ON, NXPI, MCHP`

The frozen boundary is unchanged: 64 evidence bundles, 66 retained package paths, 65 provider operations, and four deterministic four-ticker shards. Those 65 operations are:

- 16 recognition operations;
- 16 Yahoo/yfinance expectation-history operations;
- 17 MarketData daily-candle operations, including `QQQ`;
- 16 MarketData option-chain operations.

Public raw storage and all production, publication, broker, order, trading, MMM and R12 authority remain disabled.

## Contract revisions since October 1

- **R2 (recognition provider).** Alpha Vantage `NEWS_SENTIMENT` was refused as a premium-only endpoint, so recognition evidence moved to the Massive (formerly Polygon.io) `v2/reference/news` endpoint under a new contract revision (`PPI-R11-PUBLIC-ACQUISITION-004-R2` / `PPI-R11-BATCH-EVIDENCE-004-R2`). Only the provider binding changed.
- **R3 (recognition window, owner-approved).** Under R2, GFS, STM, ON and MCHP had fewer than three exact-ticker recognition records, with at least one strong record, inside 168 hours. The repository owner then chose a 168-hour primary window with a 720-hour fallback. The rules are:
  - the fallback applies only when the primary window cannot meet that minimum;
  - the two windows are never mixed;
  - every recognition artifact records `recognition_window_hours`;
  - scoring uses `PPI-R11-SHADOW-POLICY-002`, which differs from `-001` only by allowing recognition records up to 720 hours old;
  - all artifacts and all other categories stay at 168 hours.

  R3 was frozen before execution and judged only a new collection. The R2 package (public run `48709332619`) was never re-analysed or credited. Contracts: `PPI-R11-PUBLIC-ACQUISITION-004-R3`, `PPI-PUBLIC-COLLECTOR-004-R3`, `PPI-R11-BATCH-EVIDENCE-004-R3`.

A point-in-time backtest on the R2 package informed the R3 choice:

- 7-day coverage was about 35% and 30-day coverage about 85%;
- the fallback left every 7-day-covered score unchanged;
- information coefficients were unstable in sign across 5, 10 and 20-day horizons.

This is disclosed as a coverage decision, not evidence of predictive edge.

## Successful protected producer evidence

- repository: `MarketMakingLFG/ppi-data-acquisition` (ID `1312286476`);
- run: `48715211858/1`, head `f75808e5d681d0b4dca4529f771e414bfdd83265` (PR #34);
- autonomous deployment protection: approved; protected-environment preflight: passed;
- provider operations: `65`; bundles: `64`; retained package paths: `66`; shards: `4 / 4`, all recomputed;
- public raw package upload: false;
- private handoff ZIP SHA-256: `fe808a5c8773b1022b804c34a830ed7cc62d0e7c5739db1da910f9aa8cb25775`, with a verified provenance attestation;
- private release ID `477688220`, asset ID `863759632`;
- public-safe success artifact `16488611027`, digest `sha256:b4cf28534e86448b3b4dece00069bebc1c4550be43ce77eb96bd55aed4508085`;
- job-log scan artifact `16488476748`, digest `sha256:7d508f16c02a2cefa80c5f5fd111e95a3eba5f417fbcc032ef503850944671fe`, with zero exact, encoded, authorization-header and credential-query matches.

## Private exact-run analysis

- run: `48715816112/1`, private head `05125a01fb5f77162e02fe4fa673471c16b6e0a1`;
- success artifact `16488236116`, digest `sha256:b061ffb254c0a6ca5b6fe67f58dcfe67a1bc9bca0310b73284e72c1f16b03a77`;
- policy `PPI-R11-SHADOW-POLICY-002`; analysis as-of `2026-12-11T04:46:22Z`;
- recognition window:
  - the 720-hour fallback was used by GFS, STM, ON and MCHP;
  - the 168-hour primary window was used by the other 12 tickers;
- disposition `countable_candidate` with no reasons;
- score artifact SHA-256 `ff8edbf9020cf276dc15bd97cd4a2854ccd979504b188f799fff74ff25212fc0`;
- retained secret findings: `0`; replay and registry-mutation authorization: false.

An independent local replay at the same head reproduced the exact registry proposal hash and private analysis identity `ce28548fd968241ed4eb6d4c33889ec7ef900356f669aac63c49b4eef29595c3`.

Score trading date is `2026-12-09`, distinct from every registered date. It is one session behind the as-of time because MarketData returned delayed (HTTP 203) daily candles whose last bar is `2026-12-09`. The lag is conservative and involves no look-ahead.

Shadow labels for the four new tickers are all neutral:

| Ticker | Score |
| --- | --- |
| STM | 0.095 |
| ON | 0.246 |
| NXPI | 0.103 |
| MCHP | 0.204 |

These are shadow-validation outputs, not trading signals.

## Registration and immutable dossier

The registry update followed three steps.

**1. One-file registry PR.**
- `musksuman3/ai-signal-engine#293` changed only `audit/r11_shadow_validation_registry.json`.
- Base SHA-256: `5c9b5a3679854c2b95b20592c178f24acd523aa52d9361b5bd63bf1155de7f39`.
- Proposed SHA-256: `e8b1a6d6310cd8266e7749a9e9c22121ca4315b2b40118221b54a7959deb6fc0`. The PR head bytes are identical to the retained proposal.
- The change is append-only.

**2. Candidate dossier before the merge.**
- The dossier tools came from `musksuman3/ai-signal-engine#294`. They derive all 16 receipts from retained artifacts, which are verified by digest, rather than restating values.
- Evidence run `48718074175` and finalize run `48718119031` produced a validated `COUNTABLE_CANDIDATE` dossier `sha256:b52d5364032efad1feb40af6f732ffd7fa4bb983fcb459bc20a52aae3e4c2a67`.
- On the exact PR head `20f526916614adc9200a19a4f018e697f74023e1`, all seven required CI suites were green.
- There were no unresolved review findings, and the 106-case negative test matrix passed.

**3. Merge and registered dossier.**
- With the owner's approval, #293 merged as `d994cd29ed81e5b0d8d137401f06244860404067`. The post-merge registry SHA-256 equals the proposal.
- Evidence run `48718219343` and finalize run `48718262731` produced a validated `REGISTERED` dossier `sha256:c2ed00638e9ac2920f0582ab92deedee7ed21d27bd51ecbc5b726392c3b3d4c5`.
- Artifact: `ppi-r11-batch4-registered-dossier-48718219343-1`, retained for 30 days.

## Registry effect

The authoritative registry is now:

- accepted countable batches: **4 / 20**;
- approved tickers: **16 / 80**;
- status: `collecting`;
- `r12_authorized: false`.

## Known limitations

- Recognition evidence for GFS, STM, ON and MCHP is up to 30 days old under the approved fallback. Their recognition signal is therefore less timely than for the other 12 tickers.
- Massive's free plan returns at most the 50 newest articles per ticker. Its insight sentiment is three-valued (positive, neutral, negative).
- MarketData daily candles are delayed by one session on the current plan.
- The legacy batch-1 and batch-2 candidate-collection workflows still trigger on registry pushes. They fail closed at their frozen-registry preflight assertions before any provider call, as they also did when batch 3 merged.

## Next permitted action

Batch 5 is the next frozen queue cohort: `ADI, MPWR, LSCC, AMBA`. It needs its own frozen public and private batch-5 contracts and collector release. It also needs a fresh protected collection on a trading date distinct from `2026-12-09`. It must then clear the same producer, private-analysis, countability, CI, registry-governance and immutable-dossier gates before R11 can advance to **5 / 20 batches and 20 / 80 tickers**.
