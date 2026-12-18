# M-1 Test Baseline (Issue #28)

- Issue: WNYG0317/lecture_slack_inspection#28 "[M-1.4] Verify existing tests" (Tester role)
- Date: 2026-12-18 (JST, +09:00)
- Commit under test: `ddfcc718d8bfd38b011be1ec5e78a610ccf60ee2`
  (`Merge pull request #45 from WNYG0317/chore/25-ignore-local-data`, 2026-12-18 22:07 +09:00)
- Branch / worktree: `test/28-existing-tests` in
  `C:\Users\yasuh\orca\workspaces\lecture_slack_inspection\m1-28-tests`
  (working tree clean at start; verified with `git status --porcelain`)
- Prior evidence source (read-only, not re-run here):
  `C:/Users/yasuh/orca/workspaces/lecture_slack_inspection/m1-26-env/docs/setup/local-development.md` (Issue #26 / M-1.2)

> This document strictly separates **evidence from #26** (executed 2026-12-18 in the
> `m1-26-env` worktree) from **checks executed for #28** (in this worktree). A result is
> only called "passed/failed" for the environment and commit it was actually executed on.

## Summary

| Suite | Source | Environment | Result |
| --- | --- | --- | --- |
| `pytest tests/` (170 tests) | #26 evidence | Python 3.12.16, root `requirements.txt` | **170 passed** in 3.65s |
| `pytest tests/` (170 tests) | #26 evidence | Python 3.13.18 (temp venv) | **170 passed** in 5.18s |
| `pytest tests/ --collect-only` | #28 (this work) | Python 3.12.16, isolated temp venv | **170 collected**, exit 0 (execution intentionally not repeated — see below) |
| `pytest infra/tests/unit/test_infra_stack.py` (3 tests) | #28 (this work) | Python 3.12.16, Node v26.14.0, aws-cdk-lib 2.199.0 / jsii 1.126.0 | **3 failed, 0 passed**, exit 1 — all fail at stack construction with `EINVAL` before any assertion (see "Infra test failure") |
| CDK synth (`npx aws-cdk@2 synth` in `infra/`) | #26 evidence | Windows / Node 26.14.0 | **Failed**, exit 1, same `EINVAL` on `lambda/Dockerfile` fingerprint |
| promptfoo eval (`npm run eval` in `evals/`) | — | — | **Not run** (needs API keys + external dataset) |

Baseline verdict for commit `ddfcc71`:

- `tests/` (unit + repro + integration, 170 tests): **green** per #26 execution on this
  exact commit (the #26 branch started from `origin/main = ddfcc71` and its only change
  was its setup document). #28 confirms only that this commit collects the same 170
  test count; collection counts do not establish identical test identities or node
  membership.
- `infra/tests/` (3 tests): **red in this local environment, assertions unresolved**.
  An observed Windows/Node 26 `EINVAL` asset-fingerprint failure was reported
  in #26 for CDK synth and is now also observed in the infra unit tests during
  `InfraStack` construction; its root cause is not proven. Whether the assertions
  themselves pass can be investigated in another environment, for example Node 20/Linux
  or WSL, but that combination is a possible validation path, not the sole remedy.
  Static inspection additionally indicates the
  infra test expectations are stale relative to the current stack (see below);
  that is a hypothesis, **not** an executed verdict.

## Environments

### #26 evidence environment (from `local-development.md`, not re-measured in #28)

- Windows 11 Pro 10.0.26300 (AMD64), PowerShell 7.7.1, `uv 0.13.6`
- Python 3.12.16 (root `.venv`, 38 pinned packages from root `requirements.txt`) and
  Python 3.13.18 (temporary venv, removed afterwards)
- Node.js v26.14.0 / npm 11.21.3, Docker 29.10.1 (presence only), git 2.56.1, gh 2.106.1
- The selected credential check found no values for `OPENAI_API_KEY`,
  `SLACK_BOT_TOKEN`, `NOTION_API_KEY`, or `AWS_ACCESS_KEY_ID`; it did not inspect the
  full AWS credential chain. `tests/conftest.py` supplies dummy application values.

### #28 environment (measured in this worktree)

- Same host/toolchain family: `uv 0.13.6`, Node `v26.14.0`, npm `11.21.3`,
  git `2.56.1.windows.1`, gh `2.106.1`
- Python 3.12.16 (uv-managed CPython) for both isolated venvs
- Credential check at start (names only, no values printed):
  `OPENAI_API_KEY`, `SLACK_BOT_TOKEN`, `NOTION_API_KEY`, `AWS_ACCESS_KEY_ID`,
  `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` all **absent**
- Isolated venvs were created **outside** the worktree under
  `C:\Users\yasuh\AppData\Local\Temp\opencode\` (`m1-28-root-venv`, `m1-28-infra-venv`)
  so no repository file was created or modified by test execution
  (`PYTHONDONTWRITEBYTECODE=1`, pytest `-p no:cacheprovider`; `infra/cdk.out` was not
  produced and `git status` remained clean)

## Evidence from #26 (not re-run in #28)

Quoted from `docs/setup/local-development.md` in the `m1-26-env` worktree (read-only).
These runs are the pass/fail baseline for `tests/`; #28 deliberately did not repeat them.

| Check | Command (per #26) | Result |
| --- | --- | --- |
| Main suite, Python 3.12.16 | `uv venv --python 3.12 .venv`; `uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt`; `.\.venv\Scripts\python.exe -m pytest tests/ -v` | **170 passed in 3.65s**, pytest 9.0.2, 38 pinned packages exactly as in `requirements.txt` |
| Main suite, Python 3.13.18 | same with `--python 3.13` (temp venv `.venv313check`, deleted after) | **170 passed in 5.18s** |
| Infra install + import | `uv venv --python 3.12 infra/.venv`; `uv pip install -r infra\requirements.txt`; `python -c "import aws_cdk"` | Success (38 packages); jsii warns Node v26.14.0 is untested (supported: `^18/^20/^22`, `^24` planned) |
| CDK synth | in `infra/`: `npx --yes aws-cdk@2 synth` | **Failed, exit 1**: `EINVAL: invalid argument, open '...\lambda\Dockerfile'` during asset fingerprint of `DockerImageFunction` at `infra/stacks/infra_stack.py` |
| Evals Python env | `uv venv --python 3.12 evals/.venv`; install `lambda\requirements.txt` + `pyyaml` (6.0.5, unpinned) | `harness.py` import and `load_dataset.py --help` / `summarize.py --help` OK; transitive deps float (documented in #26) |
| promptfoo | in `evals/`: `npm ci`; `npx promptfoo --version` | `0.120.19` OK (873 packages; 40 audit vulnerabilities reported, not addressed in #26). Eval itself **not run** |

Caveats carried over from #26 (still open, not resolved by #28):

- Python version references are inconsistent across the repo: 3.12 (`lambda/Dockerfile`),
  3.13 (`.github/workflows/test_lambda.yml`, `evals/README.md` example),
  3.11 (CDK workflows, `infra/README.md`). #26 verified 3.12 and 3.13 only.
- CI's `test_lambda.yml` additionally runs `pip install -U pytest pytest-mock jsonschema`
  (unpinned upgrade after `requirements.txt`); that exact CI mix was **not** reproduced
  locally in #26 or #28.
- `infra/requirements-dev.txt` pins only `pytest==6.2.5`, which conflicts with the
  root-pinned pytest 9.0.2 and is suspected incompatible with Python 3.12/3.13.
  It was not installed in #26 (and not in #28; see deviation note below).
- `gh` default remote is upstream (`matsuolab/...`); fork issues need
  `--repo WNYG0317/lecture_slack_inspection`. (Issue #28 itself was read with that flag.)

## Checks executed in #28 (this worktree, commit `ddfcc71`)

Only the missing checks were executed. The 170-test suite was **not** re-run (per task
instruction to not needlessly repeat the #26 suites; 170 passed twice on this commit in
#26). Instead, a matching collection count was verified, and the one suite #26 never
executed — `infra/tests/` — was run in an isolated environment.

### 1. Collection count for `tests/` (count only, not execution or identity proof)

```powershell
uv venv --python 3.12 C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv
uv pip install --python C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv\Scripts\python.exe -r requirements.txt
# -> 38 packages installed, versions exactly as pinned (pytest 9.0.2, pytest-mock 3.15.1, ...)

$env:PYTHONDONTWRITEBYTECODE='1'
& C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv\Scripts\python.exe -m pytest tests/ --collect-only -q -p no:cacheprovider
# -> Python 3.12.16
# -> 170 tests collected in 2.49s, exit 0
```

Result: **170 collected** — the count matches the 170 executed in #26 on both Python
3.12 and 3.13. Matching counts do not prove that collection and execution covered identical
test identities or parameter sets.
Per-file collection counts are in the scope table below (128 unit + 41 repro + 1 integration).

### 2. Infra unit tests (first execution; #26 explicitly left them unrun)

Environment deviation, recorded honestly: `infra/requirements.txt` contains no pytest
(the only infra test runner pin is `pytest==6.2.5` in `infra/requirements-dev.txt`,
untested on Python 3.12 per #26). To execute the infra tests at all, the isolated venv
installed the pinned infra requirements **plus** `pytest==9.0.2` and
`pytest-mock==3.15.1` (the root-pinned runner versions). This tests the stack logic;
it does **not** verify `requirements-dev.txt` compatibility.

```powershell
uv venv --python 3.12 C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv
uv pip install --python C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -r infra\requirements.txt pytest==9.0.2 pytest-mock==3.15.1
# -> 44 packages installed (aws-cdk-lib 2.199.0, jsii 1.126.0, constructs 10.4.5, ...)

cd infra
$env:PYTHONDONTWRITEBYTECODE='1'
& C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -m pytest tests/unit/test_infra_stack.py -v -p no:cacheprovider
# -> 3 failed in 20.52s, exit 1
```

Result per test:

| Test | Result | Failure point |
| --- | --- | --- |
| `test_lambda_functions_created` | FAILED | `EINVAL` while constructing `InfraStack` (first `DockerImageFunction`), before assertions |
| `test_lambda_a_environment_variables` | FAILED | same `EINVAL`, same construction path |
| `test_apigw_created` | FAILED | same `EINVAL`, same construction path |

All three collected (3 items) and failed identically:

```
jsii.errors.JavaScriptError:
  Error: EINVAL: invalid argument, open '...\m1-28-tests\lambda\Dockerfile'
      at Object.openSync (node:fs:785:18)
      at contentFingerprintMiss (...aws-cdk-lib\core\lib\fs\fingerprint.js...)
      at AssetStaging.calculateHash (...aws-cdk-lib\core\lib\asset-staging.js...)
...
RuntimeError: EINVAL: invalid argument, open '...\m1-28-tests\lambda\Dockerfile'
  stacks\infra_stack.py:186: in __init__
    lambda_a = _lambda.DockerImageFunction(
```

Notes:

- This is the **same** `EINVAL` fingerprint blocker #26 hit with CDK synth, now proven
  to also block `Template.from_stack()` in the infra unit tests. `lambda/Dockerfile`
  exists in this worktree as a regular file (458 bytes, not a symlink), so the failure
  is associated with jsii/Node 26 asset fingerprinting in the observed environment,
  not a missing file. This report does **not** prove Node 26 or the jsii/Node combination
  is the root cause; the observed failure is `EINVAL` during asset staging and root cause
  remains undetermined (candidates include the jsii/CDK versions and Windows path or
  fingerprint behaviour).
- Because construction fails first, **no infra assertion was evaluated**. Counts below
  therefore put infra tests in the "failed (environment), assertions not-run" bucket —
  not "passed", and not proven "failed" on their own merits.
- No explicit deploy or real AWS call was made in the infra test; no deploy/synth output
  was produced (`infra/cdk.out` absent afterwards, `git status` clean). AWS credential
  chain use was not exhaustively checked, so credential usage remains unverified.

### 3. CI workflow status (read-only check)

`gh run list --repo WNYG0317/lecture_slack_inspection` (limit 10, and filtered by
commit `ddfcc71`) returned **no workflow runs** at check time on 2026-12-18.
So there is no GitHub Actions evidence to cite for or against this commit; the
workflows were inspected statically only (see scope section). This says nothing about
whether Actions is enabled or simply has no recent runs.

## Test scope inventory (commit `ddfcc71`)

### `tests/` — 170 tests (executed green in #26; matching count reconfirmed in #28)

| Area | Files | Tests | What it covers |
| --- | --- | --- | --- |
| `tests/unit/test_violation_detector.py` | 1 | 36 | Detection modes (`llm_score`, `decisions`, `luna`), thresholds, template rendering, article selection |
| `tests/unit/test_app_remind.py` | 1 | 49 | Reminder URL parsing, timing/threshold logic, 48h-over processing, workspace routing, template resolution |
| `tests/unit/test_hadlers_edge_cases.py` (sic) | 1 | 9 | Handler edge cases: retry skip, URL verification, invalid signature, duplicate/external API errors |
| `tests/unit/test_app_admin.py` | 1 | 8 | OAuth allowlist admin endpoint (team_id validation incl. parametrized invalid IDs) |
| `tests/unit/test_app_oauth.py` | 1 | 8 | OAuth state sign/verify, allowlist parsing, start/callback handlers |
| `tests/unit/test_app_batch.py` | 1 | 6 | Batch filtering, pagination, dry-run, model pass-through |
| `tests/unit/test_app_inspect.py` | 1 | 6 | Inspect handler paths (uses `jsonschema` via `importorskip`) |
| `tests/unit/test_contract_fixtures.py` | 1 | 4 | Contract fixtures vs `contracts/schemas/*.json` (`importorskip("jsonschema")`) |
| `tests/unit/test_app_alert.py` | 1 | 2 | Alert handler fixture interactivity flows |
| `tests/integration/test_a_to_b_flow_contract.py` | 1 | 1 | A→B flow contract against fixtures/schema (`importorskip("jsonschema")`) |
| `tests/repro/test_iss*.py` | 17 | 41 | Characteristic (regression-pinning) tests, see below |
| **Total** | **27 files** | **170** | |

External-service boundary for `tests/`: in the documented runs, no explicit real-service
calls or deploys were made intentionally. The credential check covered only
`OPENAI_API_KEY`, `SLACK_BOT_TOKEN`, `NOTION_API_KEY`, `AWS_ACCESS_KEY_ID`,
`AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN`; it did not inspect the AWS credential
chain as a whole (profiles, `~/.aws`, container or instance metadata, web identity,
other environment variables, or signed-client behaviour).
`tests/conftest.py` installs dummy env vars (autouse `mock_env`) and common fixtures
mock Slack `WebClient`, OpenAI, Notion client, signature verification, SSM parameters
and secrets (`mock_external_services`, `mock_config`). These fixture mocks are not universal;
module- or test-local fixtures may add their own mocks or patches. The only
conditionality found is
`pytest.importorskip("jsonschema")` in three modules; `jsonschema==4.26.0` is in the
root pinned requirements and was present in both #26 runs, so those modules executed
rather than skipped there. No `xfail`/`skip` markers exist in `tests/`.

### Characteristic repro tests (`tests/repro/`, 17 files, 41 tests)

Each file pins **current** behaviour for one entry in `docs/requirements/issues.md`
(`ISS-xx`, not GitHub issue numbers) — e.g. `ISS-01` detection failure treated as
non-violation (6 tests), `ISS-04` existence-check errors (6), `ISS-08` subtype messages
(4), `ISS-13` duplicate check, `ISS-14` double-click sends twice, `ISS-17` terminal
status edits, `ISS-23` button value length, `ISS-28` local-rules pagination,
`ISS-32` Slack retry handling. Per-file counts from #28 collection: ISS-01: 6,
ISS-04: 6, ISS-07: 1, ISS-08: 4, ISS-09: 2, ISS-10: 2, ISS-11: 2, ISS-12: 2,
ISS-13: 3, ISS-14: 1, ISS-15: 1, ISS-17: 3, ISS-23: 2, ISS-26: 1, ISS-27: 1,
ISS-28: 1, ISS-32: 3.

Important interpretation: these files characterise behaviour **as-is, including known
defects** (several docstrings state the current, undesirable behaviour explicitly).
Their passing in #26 therefore means "current behaviour is pinned", **not** "the
ISS-xx defects are fixed". When a defect is fixed, the corresponding expectations must
be updated deliberately — that is the regression net working as intended, and later
milestones should not read this baseline as defect-free.

### `infra/tests/` — 3 tests (executed in #28: 3 failed at construction, see above)

`infra/tests/unit/test_infra_stack.py` (the only infra test file):

- `test_lambda_functions_created` — asserts exactly 2 `AWS::Lambda::Function` resources
  with `PackageType: Image` and the `app_inspect` / `app_alert` handler commands.
- `test_lambda_a_environment_variables` — asserts Lambda A env vars include (subset)
  `SLACK_BOT_TOKEN_PARAM_NAME=/slack/bot/token`, `SLACK_SIGNING_SECRET_PARAM_NAME`,
  `OPENAI_API_KEY_PARAM_NAME`, `NOTION_API_KEY_PARAM_NAME`.
- `test_apigw_created` — asserts a `RestApi` named `slack-bot-api` with `EDGE` endpoint.

Static-inspection finding (hypothesis, **not** an executed result — the `EINVAL`
failure precedes all assertions): the expectations appear stale against the current
`infra/stacks/infra_stack.py`, which defines **six** `DockerImageFunction`s
(Lambda A `app_inspect` line 186, B `app_alert` line 221, C `app_oauth` line 249,
D `app_remind` line 277, E `app_batch` line 316, F `app_admin` line 347; CDK
log-retention helpers may add further `AWS::Lambda::Function` resources, so the exact
template count is unverified), and Lambda A's environment (lines 196–210) contains no
`SLACK_BOT_TOKEN_PARAM_NAME` (it uses `SLACK_INSTALLATION_PARAM_PREFIX` instead).
Resolving the blocker requires a successful validation environment. Node 20/Linux or
WSL is a possible CI-aligned environment for validation, not a proven remedy or the only
option. It would still require an Implementer/Reviewer decision on updating the test or
the stack; per Tester role
constraints this baseline does not change either.

External-service boundary for `infra/tests/`: the intended test boundary is local
(`Template.from_stack` synthesises in memory; no explicit deploy or real AWS call was
made), but it requires a working jsii/Node + asset-staging path and the AWS credential
chain was not exhaustively checked. The run is currently blocked as above.

### `evals/` — no pytest tests

There are no pytest tests under `evals/`. The promptfoo configuration
(`evals/promptfoo/promptfooconfig.yml`, harness code under `evals/promptfoo/`) is an
evaluation harness, not a unit suite. #26 verified only environment readiness
(imports, `--help`, `promptfoo --version` = 0.120.19). Actual evaluation requires API
keys and a dataset managed outside the repo, so it was **not run** in #26 or #28.

### CI workflows (static inspection only; no runs visible via `gh`)

- `.github/workflows/test_lambda.yml` — ubuntu-latest, Python 3.13, installs
  `requirements.txt` (+ `requirements-dev.txt` if present) then **unpinned-upgrades**
  pytest/pytest-mock/jsonschema, then `pytest tests/ -v`. Covers `tests/` only;
  does not run `infra/tests/`. Its unpinned upgrade differs from both local baselines.
- `.github/workflows/cdk-synth.yml` — ubuntu-latest, Python 3.11, Node 20, in `infra/`:
  `pip install -r requirements.txt` then `npx aws-cdk@2 synth`. Triggered on PRs/pushes
  touching `infra/**`. This CDK synth workflow exercises CDK synthesis only.
  It does not run the assertions in `infra/tests/`; no run for this commit was visible via `gh`
  (see above). Node 20/Linux
  is a possible environment in which to investigate the observed failure, not a proven
  fix or the only possible validation environment.
- `.github/workflows/deploy.yml` — manual `workflow_dispatch` deploy with AWS secrets.
  Not a test; requires credentials and human approval; **not run**.

## Passed / failed / not-run accounting

| Bucket | Count | Detail |
| --- | --- | --- |
| Passed (executed) | 170 | `tests/` on Python 3.12.16 (#26, 3.65s) and again on Python 3.13.18 (#26, 5.18s) — same commit `ddfcc71` |
| Collected, execution not repeated (#28) | 170 | `pytest tests/ --collect-only` on Python 3.12.16 (#28, exit 0) — matching count only; test identity was not established by collection |
| Failed (executed, environment blocker) | 3 | `infra/tests/unit/test_infra_stack.py` (#28): all 3 fail at `InfraStack` construction with jsii `EINVAL` on `lambda/Dockerfile`; assertions never evaluated |
| Failed (executed, #26) | 1 command | CDK synth on Windows/Node 26 (#26): exit 1, same `EINVAL` fingerprint path (not a test count) |
| Not run | — | Everything in the next table, with reasons |

### Not-run items and reasons

| Item | Reason |
| --- | --- |
| `pytest tests/` execution in #28 | Deliberately not repeated: #26 already executed it green twice (3.12 + 3.13) on this exact commit; #28 verified a matching collection count (170) but not identical test identities |
| `infra/tests/` assertions verdict (pass/fail on merits) | Blocked in the observed Node 26/Windows run by `EINVAL`; another environment, such as Node 20/Linux or WSL, is a possible validation path, not a proven remedy |
| CDK synth success path | The same `EINVAL` was observed in #26 and #28, but a root cause remains unproven |
| `infra/requirements-dev.txt` (`pytest==6.2.5`) install/run | Suspected incompatible with Python 3.12/3.13 (flagged in #26); #28 used root-pinned pytest 9.0.2 as runner instead — compatibility of the pinned dev file remains unverified |
| Python 3.11 execution | No local 3.11 in #26; still not run in #28. CDK CI uses 3.11 but was not reproduced locally |
| Python 3.13 execution in #28 | Already covered by #26 on this commit; not repeated |
| pip-based setup (`python -m venv` + pip), macOS/Linux local runs | Bare `python` is a WindowsApps stub on this host (#26); POSIX commands not executed (#26). CI coverage of Linux is via workflows (no runs visible, above) |
| promptfoo evaluation (`npm run eval`) | Requires API keys and external dataset; avoiding real credentials/external side effects per task and security policy |
| Real Slack / Notion / OpenAI / AWS calls, CDK deploy | Require real credentials and have external side effects; out of scope |
| Docker build of `lambda/Dockerfile` | Docker client exists (#26) but image build was not performed in #26 or #28 |
| GitHub Actions runs | `gh run list` showed no runs for this repo/commit at check time; workflows inspected statically only |

## Limitations of this baseline

- The green `tests/` baseline rests on #26's execution. #28 did not re-execute those
  170 tests (by instruction); it verified only that this commit collects 170 test items.
  Equal collection counts do not prove that the collected test identities, parameters,
  files, or classes are identical to those executed in #26.
  If #26's logs are ever questioned, re-running
  `.\.venv\Scripts\python.exe -m pytest tests/ -v` (Python 3.12, root `requirements.txt`)
  reproduces the claim in seconds.
- `infra/tests/` has **no verdict on its assertions** yet: environment failure ≠ test
  failure, and ≠ test pass. The static staleness findings (Lambda count, Lambda A env
  var) are predictions to confirm in a separate validation environment, for example
  Node 20/Linux or WSL. They do not establish which assertion will fail.
- Passing repro tests pin current behaviour including known `ISS-xx` defects; this
  baseline must not be cited as evidence those defects are resolved.
- Dependency reproducibility is uneven (carried from #26, unchanged here):
  root `requirements.txt` and `infra/requirements.txt` are fully pinned;
  `lambda/requirements.txt` transitive deps float; `evals` installs `pyyaml` unpinned;
  `infra/requirements-dev.txt` (pytest 6.2.5) is unverified on modern Python;
  CI `test_lambda.yml` unpinned-upgrades pytest after installing pinned requirements.
- Measurements are from a single Windows host (Node 26) for #28 infra execution.
  Linux/Node 20 behaviour is not observed; it is only a possible validation path,
  not a sole remediation or proven root-cause conclusion.

## Reproduction (from this worktree root, Windows / PowerShell / uv)

```powershell
# tests/ collection identity (170) — fast, no execution repeat
uv venv --python 3.12 C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv
uv pip install --python C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv\Scripts\python.exe -r requirements.txt
$env:PYTHONDONTWRITEBYTECODE='1'
& C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-root-venv\Scripts\python.exe -m pytest tests/ --collect-only -q -p no:cacheprovider
# 170 tests collected

# infra tests (observe or compare the Node 26 EINVAL failure documented above)
uv venv --python 3.12 C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv
uv pip install --python C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -r infra\requirements.txt pytest==9.0.2 pytest-mock==3.15.1
cd infra
& C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -m pytest tests/unit/test_infra_stack.py -v -p no:cacheprovider
# 3 failed (EINVAL at InfraStack construction, stacks/infra_stack.py:186)
```

## DoD mapping (Issue #28)

- [x] Execution environment and target tests recorded — environments, commit, and the
      full scope inventory above.
- [x] Existing tests executed; pass/fail/not-run recorded with reasons — #26 pass
      evidence (170 ×2) plus #28 collection (170) and infra execution (3 failed at
      construction); every not-run item listed with its reason.
- [x] Tests needing external services/credentials distinguished — `tests/` used dummy
      autouse environment values and common mocks, with local fixture coverage that must
      be interpreted module by module; `infra/tests/` and CDK synth are locally bounded
      but Node/asset-staging-sensitive; promptfoo eval, real API calls and deploy require
      credentials/external data and were not run. The AWS credential chain and network
      isolation are not exhaustively proven.
