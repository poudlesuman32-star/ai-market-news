# PPI R11 Batch-5 Progress Status

**Status date:** December 11, 2026 UTC  
**Program:** PPI R11 cumulative shadow validation  
**Batch-5 state:** **REGISTERED: countable under contract revision R2, merged into the authoritative registry after a validated immutable dossier**  
**Authoritative R11 registry:** **20 / 80 approved tickers and 5 / 20 countable batches**

## Frozen batch-5 scope

Batch 5 is the exact frozen queue cohort (queue receipt `afd074a959c2c612f6dd5f6c91ed66ce2346144167c73b4d21999005e9a049b3`):

`ADI, MPWR, LSCC, AMBA`

The cumulative cohort is:

`AAPL, MU, NVDA, AMD, AVGO, INTC, TSM, ARM, QCOM, MRVL, GFS, TXN, STM, ON, NXPI, MCHP, ADI, MPWR, LSCC, AMBA`

The frozen boundary is 80 evidence bundles, 82 retained package paths, 81 provider operations, and five deterministic four-ticker shards. The 81 operations are:

- 20 Massive ticker-news (recognition) operations;
- 20 Yahoo/yfinance expectation-history operations;
- 21 MarketData daily-candle operations, including `QQQ`;
- 20 MarketData option-chain operations.

Public raw storage and all production, publication, broker, order, trading, MMM and R12 authority remain disabled. Recognition rules are unchanged from batch 4 R3: a 168-hour primary window and a 720-hour fallback, under `PPI-R11-SHADOW-POLICY-002`.

## Batch-parameterized pipeline

Batch 5 is the first batch collected and analysed by one reusable pipeline for batches 5-20. Earlier batches cloned about 30 files per batch.

- **Public side.** One collector, resumable runner, handoff publisher, checkpoint store and protected workflow. Everything batch-specific lives in `config/r11_batches/batch_NNN.json`, its licensing file, and the frozen contracts that pin their SHA-256 values. This shipped in `MarketMakingLFG/ppi-data-acquisition#35`.
- **Private side.** One attestation verifier, downloader, handoff/timestamp validator, materializer, scorer, registry proposer, and dossier builder/validator. Each is bound to a frozen `config/r11_batches/batch_NNN.json` and its pinned evidence contract. This shipped in `musksuman3/ai-signal-engine#295` (contract) and `#296` (code), merged as separate PRs per the separation policy.

## Contract revision R2 (workflow path)

The 005-R1 contracts pinned the new workflow path `.github/workflows/collect-r11-public-evidence-batch.yml`. The live independent deployment-protection worker never picked up that allowlist entry. Every protected dispatch was rejected with `live_workflow_invalid` before any secret or provider access: runs `48721262764`, `48721587593`, `48723817010`, `48749105227`, plus two later probes.

The owner chose to reuse the already-allowlisted batch-3 path rather than wait for a Render redeploy.

- The generic workflow now lives at `.github/workflows/collect-r11-public-evidence.yml`, byte-identical to the former generic file.
- The completed batch-3 workflow is preserved byte-for-byte at `archive/workflows/collect-r11-public-evidence-batch3.yml`, which does not execute. Batch-3 attestations stay bound to their own signer commit.
- New frozen contracts `PPI-R11-PUBLIC-ACQUISITION-005-R2` (`69580cb5…`) and `PPI-PUBLIC-COLLECTOR-005-R2` change only the workflow path and identifiers. A test enforces that exact diff set (`ppi-data-acquisition#36`).
- On the private side, `PPI-R11-BATCH-EVIDENCE-005-R2` (`0e0cf46c…`, `#299`) and the rebound batch config (`8d26240e…`, `#300`) follow. Every 005-R1 assertion is otherwise carried forward.

R2 was frozen before any target collection, so no R1 package exists. The worker still lists the unused generic path; it is harmless and should be removed at the next worker redeploy.

## Successful protected producer evidence

- repository: `MarketMakingLFG/ppi-data-acquisition` (ID `1312286476`);
- run: `48890686019/1`, head `5c46529a6d8a74dee8b7de62054e505c9f653018` (PR #36), request ID `r11-batch5-f9df4fa7`;
- autonomous deployment protection: approved; protected-environment preflight: passed;
- provider operations: `81`; bundles: `80`; retained package paths: `82`; shards: `5 / 5`, all collected fresh;
- public raw package upload: false;
- private handoff ZIP SHA-256: `669268b97900baf8b77de1d15575d29acfa68549aca3f79896649e0069560f5b`, with a verified provenance attestation (signer: the reused workflow path at the run head);
- private release ID `478939703`, asset ID `867581547`;
- public-safe success artifact `16578875457`, digest `sha256:c56f5caa1908aa8dae7b990dcc92e053c4c85dce1cfcaee511db66d94af04001`;
- job-log scan artifact `16579530589`, digest `sha256:630ee4f6c5b4c4545c674b8e0a8cf72ad6fbb5be98db73854c963bc9a577d63d`. The scan job passed, and it fails on any credential match.

## Private exact-run analysis

- run: `48892261363/1`, private head `76b01115e16f5d8fe056937d8479af76b0a8bc56`;
- success artifact `16578961834`, digest `sha256:3b97f53316621e1de382d4a36a653912527ebca3c37455a70a6ee35f16a3cd2b`;
- policy `PPI-R11-SHADOW-POLICY-002`; analysis as-of `2026-12-11T22:42:56Z`;
- recognition window:
  - the 720-hour fallback was used by GFS, STM, ON, MCHP, MPWR, LSCC and AMBA;
  - the 168-hour primary window was used by the other 13 tickers;
- disposition `countable_candidate` with no reasons;
- missing values, provider failures and future-information violations: `0`;
- score artifact SHA-256 `bad167ecfd721fc216cf7343470d6b3baba6df4257cd59cb0d40275dbc14f5f9`;
- materialization identity `b6b15f5578fcf61b8dcd30d4fc261b0c999dbacc9d83d4ca9e7a1adbb8a3025c`; private analysis identity `f365737cfb26205cd3d62ad1cbc870cd0e1377f62f7abdc4fc3fe0fadeb4ecfa`.

An independent local replay at the same head reproduced the exact score artifact, materialization identity and registry proposal hash. The replay used the attested release asset.

The score trading date is `2026-12-10`, distinct from every registered date (`2026-07-21`, `2026-07-22`, `2026-09-30`, `2026-12-09`). It is one session behind the as-of time because MarketData daily candles are delayed one session on the current plan. The lag is conservative and involves no look-ahead.

Shadow labels for the four new tickers:

| Ticker | Score | Label |
| --- | --- | --- |
| ADI | 0.240 | neutral |
| MPWR | 0.468 | positive |
| LSCC | 0.551 | positive |
| AMBA | -0.885 | negative |

AMBA's score is negative on all four components: contract activity -0.25, expectation revision -0.99, independent sentiment -1.0, relative strength -1.0. Its recognition evidence uses the 720-hour fallback. These are shadow-validation outputs, not trading signals. Single-run labels carry no demonstrated predictive edge.

## Registration and immutable dossier

**1. Frozen dossier identities.** `musksuman3/ai-signal-engine#302` froze `config/r11_batches/batch_005_dossier.json`. It holds the exact producer, private, artifact, package, score, identity, registry and controller identities. The controller is `poudlesuman32-star/ai-market-news` at `29ddd415fb48343928a93f7c77ec05191dd0a91a` (PR #164).

**2. One-file registry PR.**
- `musksuman3/ai-signal-engine#303` changed only `audit/r11_shadow_validation_registry.json`. It replaces closed #301, which had the same bytes and was closed so the dossier config could land first on the same branch.
- Base SHA-256: `e8b1a6d6310cd8266e7749a9e9c22121ca4315b2b40118221b54a7959deb6fc0`.
- Proposed SHA-256: `a8f263311d94ad0c8c42d1171ec3d6b9ce5d37d94adb2ac64b7bc4eaeaa5828a`, byte-identical to the retained proposal.
- The change is append-only; batches 1-4 are unchanged.

**3. Candidate dossier before the merge.**
- Evidence run `48893220676` and finalize run `48893274897` produced a validated `COUNTABLE_CANDIDATE` dossier.
- Artifact `ppi-r11-batch5-countable-candidate-dossier-48893220676-1`, digest `sha256:9c49146cf92bfbf6262453b260e92744573c5d9c1355ad8644dce35e75c1dc91`.
- On the exact PR head `91ecfe140c8a0aceda08c5ae5e321f10de32c8c6`, all seven CI suites were green and the automated review had no findings.

**4. Merge and registered dossier.**
- With the owner's approval, #303 merged as `a822c1c4935bfc18ea140e823dd368def4d1bb82`. The post-merge registry SHA-256 equals the proposal.
- Evidence run `48893708136` and finalize run `48893761828` produced a validated `REGISTERED` dossier.
- Artifact `ppi-r11-batch5-registered-dossier-48893708136-1`, digest `sha256:2658a49c0fe4ffa4e676257818cd2d036aca34ebf1af6283bbfa839063e0e07e`.

## Registry effect

The authoritative registry is now:

- accepted countable batches: **5 / 20**;
- approved tickers: **20 / 80**;
- status: `collecting`;
- `r12_authorized: false`.

## Known limitations

- Seven of 20 tickers (GFS, STM, ON, MCHP, MPWR, LSCC, AMBA) relied on the 720-hour recognition fallback, so their recognition evidence is up to 30 days old. Fallback use is growing as the cohort moves to smaller issuers with less news coverage.
- Massive's free plan returns at most the 50 newest articles per ticker, and its insight sentiment is three-valued.
- MarketData daily candles are delayed one session on the current plan.
- The deployment-protection worker on Render did not auto-deploy PR #35. Batches 5-20 depend on the reused allowlisted path until the worker is redeployed and verified.

## Next batch

Batch 6 is the frozen queue cohort `CRUS, SOUN, RMBS, SITM`. It needs only these new frozen files, with no new pipeline code:

- `config/r11_batches/batch_006.json` and `licensing_batch_006.json`;
- contracts `PPI-R11-PUBLIC-ACQUISITION-006-R1` and `PPI-PUBLIC-COLLECTOR-006-R1` in the public repository;
- `config/r11_batches/batch_006.json` and `PPI-R11-BATCH-EVIDENCE-006-R1` in the private repository, with recognition aliases and official domains for the four issuers.

Collection must run on a trading date after `2026-12-10`.
