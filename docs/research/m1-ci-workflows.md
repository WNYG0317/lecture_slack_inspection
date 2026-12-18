# M-1.8 CI ワークフロー動作確認（issue #32）

- 作成日: 2026-12-18（調査時点: 2026-12-18 22:14 +09:00 / 2026-12-18T13:14:54Z）
- 対象 Issue: [#32 👷 [M-1.8] Verify existing CI workflows](https://github.com/WNYG0317/lecture_slack_inspection/issues/32)（親 Issue: #8）
- 対象リポジトリ（正）: `WNYG0317/lecture_slack_inspection`（fork。parent: `matsuolab/lecture_slack_inspection`、作成 2026-12-13T00:42:28Z）
- 調査ブランチ / HEAD: `docs/32-ci-workflows` / `ddfcc718d8bfd38b011be1ec5e78a610ccf60ee2`（`origin/main` と同一 commit。作業開始時点で working tree clean）
- 調査範囲: リポジトリ内の workflow 定義ファイル 3 件と、GitHub Actions の読み取り専用履歴（`gh` / GitHub API）。**rerun・再 dispatch・設定変更はしていません。secret の値は API から返らない仕様であり取得・記載していません。variable は API/`gh` で値も返りうるため、本調査では意図的に件数・名称のみに射影して取得し、値は記載していません。**

## 1. 結論

- **本リポジトリ（fork）では、登録された 3 workflow はすべて一度も実行されていません（never-run / unverified）。**
  - `gh workflow list` では 3 件とも `active`（test_lambda / pytest: 458061098、cdk-synth: 458061092、Manual Deploy (CD): 458061095）。
  - 一方で `gh run list`（workflow ごとにも実施）と Actions API `repos/WNYG0317/lecture_slack_inspection/actions/runs` は `total_count: 0`（run 一覧は空）。
  - これは、fork の `main` への merge（[#11](https://github.com/WNYG0317/lecture_slack_inspection/pull/11) 2026-12-17T14:50:48Z、[#34](https://github.com/WNYG0317/lecture_slack_inspection/pull/34) 2026-12-18T12:14:47Z、[#36](https://github.com/WNYG0317/lecture_slack_inspection/pull/36) 12:37:55Z、[#44](https://github.com/WNYG0317/lecture_slack_inspection/pull/44) 13:00:43Z、[#45](https://github.com/WNYG0317/lecture_slack_inspection/pull/45) 13:07:02Z、いずれも UTC）があった後・直近の push があっても run が 1 件も記録されていないことを意味します。トリガー条件（後述）上は `pytest` が PR / `main` push で動くはずの構成です。
- **fork では `Manual Deploy (CD)` の前提設定が repo-level では未登録です（deploy の成否は未検証）。** 調査時点で repo-level の Actions secrets は `total_count: 0`、variables も `total_count: 0` でした。ただしこの確認は repo-level スコープのみであり、**organization-level・environment-level の設定の有無は確認していません**（現行 job に `environment:` 指定が無い点も含め、スコープ外の設定まで「無い」とは結論できません）。この workflow がファイル内で参照する secret / var の名称（`AWS_ACCESS_KEY_ID`、`AWS_SECRET_ACCESS_KEY`、`NOTION_DB_ID`、`NOTION_TEMPLATE_DB_ID`、`NOTION_ARTICLES_DB_ID`、`NOTION_HEALTH_DB_ID`、`NOTION_WS_LIST_DB_ID`、vars: `OPENAI_MODEL`、`MIN_SEVERITY_TO_ALERT`）について、repo-level への登録は確認できませんでしたが、**スコープ外の設定の可能性を排除できないため、dispatch した場合に必ず失敗するとも、成功するとも言えず、fork での deployment の成功・失敗は未検証のままです（本調査では dispatch していません）。**
- **upstream（`matsuolab/lecture_slack_inspection`）では同一の workflow ファイルに豊富な実行履歴があります。** ローカルの 3 ファイルの git blob SHA は upstream `main` の同ファイルと一致しました（cdk-synth `7157bd6…`、deploy `682a6b3…`、test_lambda `5916ecc…`、全文は検証節参照）。upstream の run は合計 189 件（内訳は §3）。直近の各 workflow の run はいずれも成功です。ただし **upstream の履歴は fork の CI が動くことの証明にはなりません**（リポジトリ・secret/var・Actions 設定が別です）。
- **fork で run が 0 件である原因は、この読み取り専用調査では特定できませんでした。** Actions permissions API は `enabled: true`、`allowed_actions: all` を返しており（2026-12-18 時点の読み取り）、「設定上無効」とは言えません。run 記録自体が無いため、失敗した step や annotation を辿ることもできません。fork 側の Actions 有効化・運用設定の最終確認はリポジトリ管理者（人間）の作業として残ります（§6）。

## 2. 調査方法とアクセス上の注意（実施したこと・しなかったこと）

### 2.1 実施した読み取り専用確認

- 作業ブランチと状態: `git branch --show-current` → `docs/32-ci-workflows`、`git status` → clean、`HEAD` と `origin/main` が同一 commit、`origin/main` の祖先関係を確認。
- 対象 Issue の確認: `gh issue view 32 -R WNYG0317/lecture_slack_inspection`（完了条件は §7 に対応付け）。
- workflow 定義の精読: `.github/workflows/cdk-synth.yml`、`deploy.yml`、`test_lambda.yml`（§4）。
- fork の履歴: `gh workflow list -R WNYG0317/lecture_slack_inspection`、workflow ごとの `gh run list --workflow <file>`、API `actions/workflows` / `actions/runs` / `actions/permissions` / `actions/secrets`（件数のみ）/ `actions/variables`（件数・名称のみ。variable は API/`gh` で値も返りうるため、`--jq` で `total_count` と `variables[].name` のみに射影し、値は出力・記載しませんでした。secrets は値が返らない API のため件数のみ確認）。
- upstream の履歴（参考比較のみ）: 同様に workflow 一覧、run 一覧（`per_page=100` を 2 page 取得して集計）、workflow ごとの `total_count` と最新 run、失敗 / cancelled の run の job 結論（`gh run view --json jobs`、job 名と conclusion のみ。ログ本文は取得していません）。

### 2.2 実施しなかったこと（制約として明記）

- workflow の rerun / `workflow_dispatch` による再実行・デプロイ実行はしていません。
- GitHub の設定（Actions 有効化、branch protection、secrets / variables の登録・変更）は変更していません。
- secret の値は取得・記載していません（Actions secrets API は値ではなく名称・日時等のみを返す仕様です）。variable は secrets と異なり API/`gh` から値も取得できてしまうため、本調査では取得対象を件数と名称のみに限定し（射影）、値は取得・記載していません。
- 失敗 run のログ本文はダウンロードしていません（不要な情報露出を避けるため）。したがって過去の失敗の step レベルの原因は未特定です（§3.3、§6）。

### 2.3 アクセス時の落とし穴（実際に発生した）

- `-R` を付けずに `gh issue view 32` を実行すると、既定のリポジトリ解決により upstream `matsuolab/lecture_slack_inspection` の **PR #32**（別の内容）が返りました。本作業のリポジトリは `WNYG0317/lecture_slack_inspection` の **Issue #32** です。以後の `gh` 参照はすべて `-R WNYG0317/lecture_slack_inspection`（upstream 履歴の確認時は `-R matsuolab/lecture_slack_inspection`）を明示しています。fork 作業時はリポジトリ明示が必須です。

## 3. 実行履歴サマリ（2026-12-18 時点）

### 3.1 本リポジトリ `WNYG0317/lecture_slack_inspection`（fork）

| Workflow（ファイル） | Workflow ID | 状態 | run 件数 | 判定 |
| --- | --- | --- | --- | --- |
| pytest（`test_lambda.yml`） | 458061098 | active | 0 | never-run / unverified |
| cdk-synth（`cdk-synth.yml`） | 458061092 | active | 0 | never-run / unverified |
| Manual Deploy (CD)（`deploy.yml`） | 458061095 | active | 0 | never-run / unverified（repo-level の secrets / vars は 0 件。organization-level / environment-level は未確認のため deployment の成否は未検証） |

- 根拠: `gh run list`（全体および workflow ごと）はすべて `[]`、API `actions/runs` の `total_count` は `0`。
- 参考: Actions permissions API（読み取り）: `{"enabled": true, "allowed_actions": "all", "sha_pinning_required": false}`、workflow permissions: `{"default_workflow_permissions": "read", "can_approve_pull_request_reviews": false}`。secrets / variables の repo-level 件数はともに `0`。

### 3.2 upstream `matsuolab/lecture_slack_inspection`（参考）

workflow 定義ファイルはバイト単位で同一（blob SHA 一致、§2・§1）ですが、履歴は fork と大きく異なります。

| Workflow | run 件数（API `total_count`） | 最新 run（UTC） | 結論 |
| --- | --- | --- | --- |
| pytest | 100 | 2026-11-12T07:01:36Z push / `main`（[run 43172232836](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/43172232836)）＋同日 PR run も success（[43172127365](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/43172127365)） | success |
| cdk-synth | 52 | 2026-10-17T10:54:20Z push / `main`（[run 39026667780](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/39026667780)） | success |
| Manual Deploy (CD) | 34 | 2026-10-17T11:03:38Z `workflow_dispatch` / `main`（[run 39027248867](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/39027248867)） | success |
| その他（Copilot 系の service workflow、ローカル定義ファイルなし） | 3 | — | — |
| **合計** | **189** | — | success 179 / failure 9 / cancelled 1 |

- 集計根拠: `actions/runs?per_page=100` の page 1（success 96 / failure 3 / cancelled 1、100 件）と page 2（success 83 / failure 6、89 件）の合算。名称別件数は page 1＋2 で pytest 100、cdk-synth 52、Manual Deploy 34、その他 3（`Addressing comment on PR #45`、`Addressing comment on PR #46`、`Copilot code review` いずれも 1 件ずつ）で一致します。
- 直近の `gh run list --limit 30`（upstream）はすべて success でした。最も古い run は 2026-03-14T15:36:51Z の pytest / `pull_request` success（[run 23090969306](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/23090969306)）です。
- なお upstream の最新 run は 2026-11-12 で、2026-12-18 の調査時点でそれ以降の run は記録されていませんでした（この約 5 週間の空白の理由は本調査では確認していません）。

### 3.3 upstream の失敗・cancelled 履歴（fork には run 自体が無いため「失敗の原因追跡」は upstream の参考記録）

| Workflow | 日時（UTC） | event / branch | 結論 | run |
| --- | --- | --- | --- | --- |
| pytest | 2026-05-21T11:17:21Z | `pull_request` / `feat/phase-b-workspace-filter` | failure | [26222652391](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/26222652391) |
| pytest | 2026-04-07T09:16:22Z | `pull_request` / `fix/alert-template-integration` | failure | [24073880504](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/24073880504) |
| pytest | 2026-04-07T08:57:06Z | `pull_request` / `fix/alert-template-integration` | failure | [24073110391](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/24073110391) |
| pytest | 2026-04-05T03:07:16Z | `pull_request` / `fix/alert-template-integration` | failure | [23993088790](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/23993088790) |
| pytest | 2026-03-31T08:59:14Z | `pull_request` / `fix/alert-template-integration` | failure | [23789147446](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/23789147446) |
| pytest | 2026-03-15T06:30:28Z | `pull_request` / `fix/enhance-security-ws` | failure | [23105029456](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/23105029456) |
| pytest | 2026-05-21T10:10:28Z | `push` / `main` | cancelled | [26219631483](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/26219631483) |
| cdk-synth | 2026-05-21T12:09:48Z | `pull_request` / `feat/phase-b-workspace-filter` | failure | [26225037112](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/26225037112) |
| cdk-synth | 2026-05-21T11:17:21Z | `pull_request` / `feat/phase-b-workspace-filter` | failure | [26222652389](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/26222652389) |
| Manual Deploy (CD) | 2026-03-18T05:05:41Z | `workflow_dispatch` / `main` | failure | [23229997638](https://github.com/matsuolab/lecture_slack_inspection/actions/runs/23229997638) |

- 失敗 9 件のうち 8 件（pytest 6 件・cdk-synth 2 件）は 2026-03〜05 の作業ブランチに対する `pull_request` run でしたが、例外として `main` に対する Manual Deploy の `workflow_dispatch` run（2026-03-18、上表の最終行）が失敗しています。なお集計時点で各 workflow の最新 run はいずれも success です（§3.2）。cancelled 1 件は `main` への push に対する pytest run（2026-05-21）でした。
- 代表 3 件（cdk-synth 26225037112、pytest 26222652391、Manual Deploy 23229997638）について `gh run view --json jobs` で job 結論を確認しましたが、いずれも job は `failure`、失敗 step 名は API 応答に含まれていませんでした。step レベルの原因は未特定です（ログ本文は本調査では取得していません）。

## 4. Workflow ごとの詳細（定義ファイル基準）

共通事項: いずれも単一 job のみで、`needs:` による job 間依存、`workflow_run` トリガーはありません。つまり **deploy が pytest / cdk-synth の成功を条件にする仕組みは定義ファイル内にはありません**（branch protection 側の required checks 設定は本調査では未確認、§6）。runner はすべて `ubuntu-latest` です。

### 4.1 pytest（`.github/workflows/test_lambda.yml`、workflow 名 `pytest`）

- トリガー: `pull_request`（パス・ブランチ制限なし）、`push`（`main` のみ）。
- 権限 / 並行制御: `permissions: contents: read`、`concurrency: group: pytest-${{ github.ref }}`、`cancel-in-progress: true`。
- Job `test` の steps:
  1. `actions/checkout@v4`
  2. `actions/setup-python@v5`（Python `3.13`、pip cache 有効）
  3. 依存インストール（bash）: `pip install -U pip` の後、存在すれば root の `requirements.txt` / `requirements-dev.txt` を install。さらに `pytest`、`pytest-mock`、`jsonschema` を（ファイルの有無にかかわらず）upgrade install。
  4. `pytest tests/ -v`
- 依存関係: root `requirements.txt`（存在を確認）と `tests/` 配下。root `requirements-dev.txt` は在りませんでしたが、workflow は「あれば install」＋明示 install のため必須ではありません。secrets / vars は参照しません（fork で設定不要のはずですが、fork では run 自体が 0 件です）。
- 履歴上の初出: 2026-02-14 `ba5cb15`（`feat: add unit test module` で追加、最新変更は同日 `97b7f53`）。

### 4.2 cdk-synth（`.github/workflows/cdk-synth.yml`、workflow 名 `cdk-synth`）

- トリガー: `pull_request`（`paths: infra/**` のみ）、`push`（`main` かつ `paths: infra/**` のみ）。
- Job `synth`: `defaults.run.working-directory: infra` の下で `actions/checkout@v4` → `actions/setup-python@v5`（Python `3.11`）→ `actions/setup-node@v4`（Node `20`）→ `pip install -U pip` → `pip install -r requirements.txt`（=`infra/requirements.txt`、存在を確認）→ `npx aws-cdk@2 synth`。
- `permissions:` / `concurrency:` の指定はファイル内にありません。secrets / vars は参照しません。
- 設定上の観察: トリガーのパス条件が `infra/**` のため、`infra/**` 以外の変更（例: CDK が Docker asset として参照する `../lambda/` 配下。`infra/stacks/infra_stack.py` で `DockerImageCode.from_image_asset(directory="../lambda/")` を複数箇所で使用）だけの PR では synth が起動しません。synth 結果に影響しうる変更でも CI が走らない範囲がある点は留意事項です。
- 履歴上の初出: 2026-02-04 `43580fe`（初回 commit で追加。その後このファイル自体の変更は履歴にありません）。

### 4.3 Manual Deploy (CD)（`.github/workflows/deploy.yml`、workflow 名 `Manual Deploy (CD)`）

- トリガー: `workflow_dispatch` のみ（inputs 定義なし）。自動実行はありません。
- Job `deploy`: `working-directory: ./infra` の下で checkout → Python `3.11`（pip cache）→ Node `20` → `pip install -r requirements.txt` → `aws-actions/configure-aws-credentials@v4` → `npx aws-cdk@2 deploy --all --require-approval never`。
- 参照する設定（名称のみ。値は記載しません）:
  - secrets: `AWS_ACCESS_KEY_ID`、`AWS_SECRET_ACCESS_KEY`（認証）、`NOTION_DB_ID`、`NOTION_TEMPLATE_DB_ID`、`NOTION_ARTICLES_DB_ID`、`NOTION_HEALTH_DB_ID`、`NOTION_WS_LIST_DB_ID`（CDK parameters）。
  - vars: `OPENAI_MODEL`、`MIN_SEVERITY_TO_ALERT`（CDK parameters）。
  - region は `ap-northeast-1` がファイルに直書きされています。
- `environment:` による承認ゲート、`concurrency:`、`permissions:` の指定はファイル内にありません。`--require-approval never` のため、CDK 側の手動承認も介しません。**将来 dispatch する場合は、プロジェクト方針（`.agents/policies/human-approval.md`）に従い人間の承認を前提とすべき workflow です。** 本調査では dispatch していません。
- fork 側で確認した repo-level の secrets / variables は調査時点でともに 0 件（§3.1）でした。ただし organization-level・environment-level の設定は本調査の照会範囲外であり（現行 job に `environment:` 指定は無い）、repo-level の 0 件だけでは「設定が一切無い」とも「dispatch すれば必ず失敗する」とも結論できません。fork での deployment の成否は未検証のままです。upstream では過去 34 回の run があり、最新は 2026-10-17 success（§3.2）ですが、fork への設定移行の有無は未確認です。
- 履歴上の初出: 2026-02-16 `0aed34a`（`feat: add manual deploy`）。最新変更は 2026-05-21 `351cee4`（CDK parameters の整理。2026-05-21 当時の差分で `OPENAI_EMBEDDING_MODEL` / `GUIDELINES_TEXT` の parameters が削除され、現行ファイルは §4.3 の一覧のとおりです）。

### 4.4 バージョン・依存の横断メモ

- Python バージョンに不一致があります: pytest は `3.13`、cdk-synth / deploy は `3.11`。互換性は upstream の run 履歴上は問題になっていませんが、fork では未検証です。
- 外部 Action はすべて major version 指定（`@v4` / `@v5`）で、CDK CLI は `npx aws-cdk@2`（floating）、pip での test 依存も unpinned です。再現性は requirements ファイル側に依存します（本調査では各 requirements の内容監査までは行っていません）。

## 5. 「never-run / unverified」の整理

| 対象 | fork での状態 | 根拠 | 備考 |
| --- | --- | --- | --- |
| pytest | never-run | run `total_count: 0`。`main` merge / PR があったにもかかわらず run なし | secrets 不要の構成なのに動いていない点が要注意。fork の Actions 動作自体の確認が必要 |
| cdk-synth | never-run | 同上 | fork 作成後 `main` の差分（`ef070f5..HEAD`）に `infra/**` の変更はなく（`.github/ISSUE_TEMPLATE/`、`.agents/`、`docs/`、`.gitignore` 等のみ）、パス条件により発火しなかった可能性が高い。ただし一度も検証されていない点は同じ |
| Manual Deploy (CD) | never-run | 同上＋repo-level の secrets / vars が 0 件 | `workflow_dispatch` のみのため未実行自体は不思議ではない。repo-level は 0 件だが organization-level / environment-level は未確認であり、deployment の成否は未検証（成功も失敗も断定できない）。値の設定登録は人間の作業（秘密情報のため委任対象外） |

upstream 側は 3 workflow とも実行実績があり、直近は成功しています（§3.2）。よって「workflow 定義そのものが壊れている」とは言えません。問題は fork 側で一度も走っていないこと、および deploy 前提の設定が fork の repo-level では確認できなかったこと（organization-level / environment-level は未確認であり、deployment の成否は未検証）です。

## 6. 制約・未確認事項（アクセス失敗と限界の明記）

- **fork で run が 0 件の原因は特定できませんでした。** 読み取り専用 API では `enabled: true` が返り、run 記録・失敗 annotation が存在しないため、原因の切り分け（fork の Actions 既定動作、課金 / spending limit、repo 設定の詳細など）はできませんでした。リポジトリ管理者による Settings 確認が必要です。本調査で設定変更は行っていません。
- **branch protection / required status checks は未確認です。** 「pytest が必須チェックになっているか」は定義ファイルからは分かりません。なお fork では run 自体が無いため、仮に必須チェックに指定されていても PR の check は記録されません。
- **secrets / variables の確認範囲は repo-level のみです。** 件数（fork: ともに 0）を確認しましたが、organization-level・environment-level の設定（名称・有無）は照会していません。したがって repo-level の 0 件をもって「repo 外スコープの設定が無い」とは証明できず、fork での deployment の成否は未検証です。あわせて、secrets は API が値を返さない仕様ですが、variables は API/`gh` で値も返りうるため、variables については意図的に件数・名称のみを取得し、値は取得・記載していません。
- **upstream の失敗原因は未特定です。** job 結論までのみ確認し、ログ本文は取得していません（§2.2、§3.3）。失敗 run のページ（リンク記載）から追跡可能です。
- **upstream 履歴は参考情報です。** ファイルが同一でも、fork の実行環境・設定・secrets は別物であり、fork の CI が通る保証にはなりません。本レポートの「fork は never-run」という結論は fork 自体の API 応答に基づきます。
- 本レポートは 2026-12-18 時点のスナップショットです。PR 作成など、その後の push で run が発生すれば件数は変わります（発生した場合は読み取り専用で再確認してください。deploy の dispatch は人間の承認なしに実施しないでください）。
- 最初に `-R` なしで `gh issue view 32` を実行した際は upstream の PR #32 が返る、という解決方法上の落とし穴がありました（§2.3）。fork での `gh` 参照時は都度 `-R WNYG0317/lecture_slack_inspection` の明示が必要です。

## 7. Issue #32 完了条件への対応

- [x] 既存 GitHub Actions のトリガー・処理・依存関係を整理する → §4（および横断メモ §4.4）。
- [x] 既存実行履歴でワークフローごとの結果を確認する → §3、§5。fork は 3 workflow とも run 0 件（never-run）であることを API で確認。upstream の豊富な履歴も同一ファイルに対する参考情報として分離して記録。
- [x] 実行されていないワークフローや失敗について原因・制約を記録する → §5、§6。fork の never-run の原因は読み取り範囲では未特定であること、deploy は repo-level の secrets / vars が 0 件で organization-level / environment-level が未確認のため成否未検証であること、upstream の過去失敗は一覧とリンクで記録し step 原因は未特定であることを明記。

## 8. 検証（本レポート作成時の確認事項）

- `git status`（作業前）: branch `docs/32-ci-workflows`、working tree clean、HEAD = `origin/main` = `ddfcc71`。
- blob SHA 比較: ローカル 3 ファイル（`7157bd61f9778bff1e68954f620154499aa4134f` / `682a6b39e09f67ca8b0977dd2cdc46d4a40a6839` / `5916ecc836cec6fa7d7d6f3e466b01a77b3a9185`）と upstream `main` の contents API の SHA が一致。
- 依存ファイルの存在: `infra/requirements.txt`、`infra/requirements-dev.txt`、root `requirements.txt`、`tests/` 配下を確認（root `requirements-dev.txt` はなし。pytest workflow は条件付きのため問題なし）。
- fork の run / workflow / permissions / repo-level の secrets 件数 / variables 件数は上記 `gh` / API コマンドで取得し、複数手段（`gh run list` 全体・workflow ごと・API `total_count`）で 0 件であることを相互確認。variables は API の `--jq` 射影により件数・名称のみを取得し値には触れていません（fork では 0 件）。secrets は件数のみ（API は値を返しません）。
- upstream の集計は `per_page=100` の 2 page を合算し、workflow ごとの `total_count` と突き合わせて整合（pytest 100 + cdk-synth 52 + Manual Deploy 34 + その他 3 = 189）。
- 本ファイル以外の変更は行っていません。commit / push / PR 作成 / Issue 編集 / 外部メッセージ送信は行っていません（成果物はコーディネータ経由で提出）。

## 9. 参考リンク

- 本リポジトリの Actions: https://github.com/WNYG0317/lecture_slack_inspection/actions
- upstream の Actions: https://github.com/matsuolab/lecture_slack_inspection/actions
- workflow 定義: [test_lambda.yml](https://github.com/WNYG0317/lecture_slack_inspection/blob/main/.github/workflows/test_lambda.yml) / [cdk-synth.yml](https://github.com/WNYG0317/lecture_slack_inspection/blob/main/.github/workflows/cdk-synth.yml) / [deploy.yml](https://github.com/WNYG0317/lecture_slack_inspection/blob/main/.github/workflows/deploy.yml)
- 対象 Issue: [#32](https://github.com/WNYG0317/lecture_slack_inspection/issues/32)
