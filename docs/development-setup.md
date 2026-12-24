# Development Setup（開発環境の入口）

- 対象 Issue: [#33](https://github.com/WNYG0317/lecture_slack_inspection/issues/33)「[M-1.9] Document development setup」
- 基準コミット: `ddfcc718d8bfd38b011be1ec5e78a610ccf60ee2`
- 記録日: 2026-12-18（JST、出典証跡の検証日）／更新: 2026-12-19（JST、最新証跡との整合反映）
- 位置づけ: 前提ツール・インストール・テスト・CI・Orca 連携への**簡潔な入口**。詳細な証跡は各出典 Issue を参照する。

> **状態の読み方:** 「確認済み」は、記載の日時・ホスト・コミットで実際に実行して結果を確認したものだけを指す。
> 「失敗を確認」は確認済みだが失敗したものであり、成功ではない。「静的確認のみ」「未検証・未実行」は成功を意味しない。
> 本書（#33）ではテストを再実行しておらず、状態は出典 Issue の実行結果を引き継いだものである。

## 出典とマージ依存関係（重要）

| 出典 | 証跡文書（出典 branch / worktree 上のパス） | PR（2026-12-19 時点） | 本書での扱い |
| --- | --- | --- | --- |
| [#26](https://github.com/WNYG0317/lecture_slack_inspection/issues/26) ローカル環境 | `docs/setup/local-development.md`（`chore/26-dev-environment`） | [#48](https://github.com/WNYG0317/lecture_slack_inspection/pull/48) Open | 実行結果の出典。未マージ |
| [#28](https://github.com/WNYG0317/lecture_slack_inspection/issues/28) テストベースライン | `docs/research/m1-test-baseline.md`（`test/28-existing-tests`） | [#50](https://github.com/WNYG0317/lecture_slack_inspection/pull/50) Open | 実行結果の出典。未マージ |
| [#32](https://github.com/WNYG0317/lecture_slack_inspection/issues/32) CI 確認 | `docs/research/m1-ci-workflows.md`（`docs/32-ci-workflows`） | [#47](https://github.com/WNYG0317/lecture_slack_inspection/pull/47) Open | 読み取り専用調査の出典。未マージ |

**依存関係:** 上記 3 件の証跡文書は執筆時点で unmerged branch / 別 worktree にのみ存在し、本書の系統（基準コミット）には含まれていない。
そのため本書では未マージ文書への相対リンクを使わず、Issue 番号・PR 番号・予定パス（テキスト表記）で参照する。
PR #47 / #48 / #50 がそれぞれマージされた後、実際に存在するパスを確認してから相対リンクへ置換すること（マージ前にリンク化すると壊れたリンクになる）。
証跡文書の内容はマージまでに変更されうるため、マージ後の最終版に合わせて本書の数値・状態も再確認が必要である。
一方、[multi-agent-setup.md](multi-agent-setup.md) はこのリポジトリに存在するためリンク可能とする。

## 前提ツール

| ツール | 用途 | 取得方法（未検証の案内）と確認コマンド |
| --- | --- | --- |
| Git | ブランチ / worktree 運用 | OS のパッケージマネージャまたは公式インストーラで導入し、`git --version` で確認。導入手順自体は本書で検証していない |
| GitHub CLI (`gh`) | Issue / PR / Actions の読み取り | 同上。`gh --version` で確認。**fork の操作では必ず `--repo WNYG0317/lecture_slack_inspection` を明示する**（既定リモートは upstream を指すため、付けないと別リポジトリの同番号 PR / Issue が返る） |
| `uv` | Python インタプリタ取得と venv / パッケージ管理（推奨経路） | OS 向け公式インストーラで導入し、`uv --version` で確認。検証ホストでは `uv 0.13.6` が存在した。CPython は `uv venv --python <version>` が取得する（検証時に 3.13.18 がダウンロードされた実績あり。新規マシンでは取得にネットワークが必要となりうる） |
| Python 3.12（推奨のローカル基準）または 3.13 | アプリ・テスト実行 | `uv` 管理の CPython を使う（下記 Windows 制約参照）。基準バージョンはリポジトリ内で未統一（後表参照） |
| Node.js 20（CDK / CI 同等環境用） | CDK synth・infra テストの再検証、promptfoo | バージョン管理ツールまたは公式インストーラで導入し、`node --version` / `npm --version` で確認。導入手順は未検証。検証ホストの Node 26.14.0 では CDK 系が失敗した（下記） |
| Orca CLI | マルチエージェント連携 | [multi-agent-setup.md](multi-agent-setup.md) の事前確認を参照。調査時点の CLI は 1.4.313 で、バージョンによりコマンドが異なりうる |
| Docker（任意） | `lambda/Dockerfile` のビルド確認用 | 検証ホストでは Docker 29.10.1 の存在のみ確認済み。イメージ取得・ビルドは**未検証** |

### Python バージョンの参照は未統一である

| 参照元 | バージョン |
| --- | --- |
| `lambda/Dockerfile`（Lambda ランタイム） | 3.12 |
| `.github/workflows/test_lambda.yml`（テスト CI） | 3.13 |
| `.github/workflows/cdk-synth.yml` / `deploy.yml`（CDK CI） | 3.11 |
| `infra/README.md` | 3.11 以上（推奨） |
| `evals/README.md` の例 | 3.13（例示） |

ローカル基準として **3.12** を推奨する（#26。Lambda ランタイムと一致し、3.12 では実行確認済み）。
3.13 でもテスト実行は確認済みである。3.11 と 3.15 は未検証。どれを正とするかの決定は残っている。

## インストール（確認済み手順・Windows / PowerShell）

検証前提: Windows 11 Pro 10.0.26300（AMD64）、PowerShell 7.7.1、`uv 0.13.6`、Python 3.12.16（#26）。
すべての venv と `node_modules` は `.gitignore` 済みのローカル生成物であり、再構築は削除後の再実行のみでよい。

### 1. メイン環境（ルート `.venv`、Python 3.12）— 確認済み

```powershell
uv venv --python 3.12 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe --version   # Python 3.12.16
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

- `requirements.txt` の 38 パッケージがバージョン固定どおりに導入された（ハッシュによる完全性検証はない）。
- 同手順で Python 3.13.18 でもテストが通ることを確認済み（`--python 3.13` に置き換えるだけ。検証用一時 venv は削除済み）。
- macOS / Linux 向け対応付けは `.venv/bin/python` を使う形になる見込みだが、**未検証**である。

### 2. インフラ環境（`infra/.venv`、任意）— インストールまで確認済み

```powershell
uv venv --python 3.12 infra/.venv
uv pip install --python infra\.venv\Scripts\python.exe -r infra\requirements.txt
infra\.venv\Scripts\python.exe -c "import aws_cdk"   # 成功（Node 26 への jsii 警告が出力される）
```

- `aws_cdk` の import は確認済み。ただし CDK synth 自体はこの環境では失敗した（下記ブロッカー参照）。
- `infra/requirements-dev.txt`（`pytest==6.2.5` のみ）はルートの pytest 9.0.2 と競合し互換性が疑われるため、#26 / #28 ともインストールしていない。**未検証**（#28 の infra テスト実行は一時 venv に `infra/requirements.txt` ＋ `pytest==9.0.2` ＋ `pytest-mock==3.15.1` を入れた逸脱経路であり、`infra/requirements-dev.txt` の検証にはならない）。

### 3. 評価環境（`evals/`、任意）— import / バージョン確認まで確認済み

```powershell
uv venv --python 3.12 evals/.venv
uv pip install --python evals\.venv\Scripts\python.exe -r lambda\requirements.txt pyyaml
cd evals
npm ci
npx promptfoo --version    # 0.120.19
```

- PyYAML はルート `requirements.txt` に含まれず、`load_dataset.py` 等には別途インストールが必要（検証時は無固定で 6.0.5 が解決。版固定は決定事項として残る）。
- `lambda/requirements.txt` は transitive 依存が浮動する（ルート固定版より新しい版が解決された実績あり）。
- promptfoo 本体の評価実行は API キーとリポジトリ外のデータセットが必要なため**未実施**。

### 依存ファイルの再現性に関する注意

- バージョン固定（ハッシュなし）までであり、環境間の同一結果は保証されない。プラットフォーム、レジストリ／ミラーの状態、Python / Node / npm 版が変われば解決結果は変わりうる。
- CDK CLI の `npx aws-cdk@2` はメジャー指定の浮動指定であり、実行時期により版が変わる。
- CI の `test_lambda.yml` はインストール後に `pytest` / `pytest-mock` / `jsonschema` を無固定でアップグレードする。その正確な組み合わせはローカルで再現・検証していない。

## テスト

| 対象 | 状態 | 根拠 |
| --- | --- | --- |
| `pytest tests/`（170 件） | ✅ 確認済み: Python 3.12.16 で **170 passed**（3.65s）、3.13.18 でも **170 passed**（5.18s） | #26（基準コミットで実行）。#28 は再実行せず `--collect-only` で 170 件収集を確認（実行結果ではなく、件数一致のみで同一テスト識別子・パラメータ集合までは証明しない） |
| `pytest infra/tests/unit/test_infra_stack.py`（3 件） | ❌ 失敗を確認: Windows / Node 26.14.0 で 3 件とも `InfraStack` 構築時に `EINVAL`（`lambda/Dockerfile` の fingerprint 経路）で失敗し、アサーションは未評価 | #28（下の再現手順の隔離一時 venv で実行。#26 の synth 失敗と同一経路だが原因未特定）。**成功としては扱わない**。Node 20 / Linux（WSL 含む）は再検証経路の候補の1つ（唯一の解決策・確定原因ではない） |
| CDK synth（`infra/` で `npx --yes aws-cdk@2 synth`） | ❌ 失敗を確認: Windows / Node 26 で exit 1、同じ `EINVAL` | #26（`infra/` で venv 有効化後に実行）。**成功としては扱わない**。原因は未特定（jsii 1.126.0 / aws-cdk-lib 2.199.0 と Node 26 の組み合わせ、Windows パス / fingerprint 挙動等が候補だが確定していない） |
| promptfoo 評価（`npm run eval` 等） | ⏺ 未実行 | API キーと外部データセットが必要。環境の import / `--help` / `--version` 確認のみ（#26） |

補足:

- 確認できた認証情報チェックの範囲は、実行シェルで `OPENAI_API_KEY`、`SLACK_BOT_TOKEN`、`NOTION_API_KEY`、`AWS_ACCESS_KEY_ID` が存在しなかったことまでであり（#28 では `AWS_SECRET_ACCESS_KEY`、`AWS_SESSION_TOKEN` の不存在も確認）、AWS 資格情報チェーン全体や `.env` の有無までは確認していない。
- `tests/conftest.py` で `autouse=True` なのはダミー環境変数を設定する `mock_env` のみであり、`mock_config` や `mock_external_services` 等は各テストが個別に要求する fixture のため、「全テストが外部サービスを一律にモックしている」とは主張しない。
- `tests/repro/`（41 件）は現行挙動を固定する characteristic test であり、合格は既知の `ISS-xx` 不具合の修正を意味しない。
- infra テストの期待値が現行スタックに対して古いのではないかという静的指摘（`DockerImageFunction` の数や Lambda A の環境変数名）は #28 の**仮説**であり、実行による判定ではない。修正要否は別環境での検証と人間の判断に委ねる。
- **#28 の `infra/tests/` 実行手順（出典どおり。Windows / Node 26 では 3 件とも構築時に `EINVAL` で失敗）:** 裸の `pytest` や `infra/requirements-dev.txt` は使わず、リポジトリ外に隔離した一時 venv に `infra/requirements.txt` ＋ ルート固定版の `pytest==9.0.2` / `pytest-mock==3.15.1`（44 パッケージ）を入れ、インタプリタを明示して実行した（以下は #28 に記録された実パス。別マシンでは任意の作業外ディレクトリへ置き換える。本書では再実行していない）。

  ```powershell
  # リポジトリルートから実行（#28 の検証記録に基づく再現手順。infra/requirements-dev.txt は未検証）
  uv venv --python 3.12 C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv
  uv pip install --python C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -r infra\requirements.txt pytest==9.0.2 pytest-mock==3.15.1

  cd infra
  $env:PYTHONDONTWRITEBYTECODE='1'
  & C:\Users\yasuh\AppData\Local\Temp\opencode\m1-28-infra-venv\Scripts\python.exe -m pytest tests/unit/test_infra_stack.py -v -p no:cacheprovider
  # #28 の結果: 3 failed in 20.52s, exit 1（InfraStack 構築時の EINVAL、アサーション未評価）
  ```

- **CDK synth の実行前提（`infra/cdk.json` は `"app": "python app.py"` を指定）:** `infra/` を作業ディレクトリにし、対象 venv の `Scripts` を有効化／`PATH` 先頭に置いて `python` が意図した venv の `python.exe` を指すようにする（Windows では裸の `python` が WindowsApps スタブを指すため）。#26 では `infra/` で venv 有効化後に `npx --yes aws-cdk@2 synth` を実行し exit 1（`EINVAL`）で失敗した。#26 には有効化に使った具体的な 1 行は記録されていないため、以下の有効化・`PATH` 確認コマンド自体は**本書で未検証の例**である。

  ```powershell
  # 例（未検証の有効化表記。前提: 上記「2. インフラ環境」で infra/.venv を作成済み）
  cd infra
  .\.venv\Scripts\Activate.ps1
  # 実行ポリシー等で .ps1 が使えない場合の代替（未検証）:
  # $env:PATH = "$PWD\.venv\Scripts;$env:PATH"
  (Get-Command python).Source   # infra\.venv\Scripts\python.exe を指すことを確認
  npx --yes aws-cdk@2 synth     # #26 では Windows / Node 26.14.0 で exit 1（EINVAL）。aws-cdk@2 は浮動指定
  ```

## CI（GitHub Actions）

定義ファイルは `.github/workflows/` の 3 件。いずれも単一 job で、deploy がテスト / synth の成功を条件とする定義はない（branch protection の required checks 設定は未確認）。

| Workflow | トリガー | 環境と内容 | fork での状態（2026-12-18 確認） |
| --- | --- | --- | --- |
| `pytest`（`test_lambda.yml`） | PR、`main` への push | ubuntu-latest / Python 3.13。`requirements.txt` 等を導入後、テスト依存を無固定アップグレードし `pytest tests/ -v` を実行。`infra/tests/` は対象外 | never-run / 未検証（run 0 件） |
| `cdk-synth`（`cdk-synth.yml`） | PR / `main` push（いずれも `infra/**` の変更時のみ） | ubuntu-latest / Python 3.11 / Node 20。`infra/` で `npx aws-cdk@2 synth` を実行。`lambda/` だけの変更では発火せず、`infra/tests/` は実行しない | never-run / 未検証（run 0 件） |
| `Manual Deploy (CD)`（`deploy.yml`） | `workflow_dispatch` のみ（手動） | ubuntu-latest / Python 3.11 / Node 20（region `ap-northeast-1` 固定、`environment:` / `concurrency:` / `permissions:` 指定なし）。AWS 認証情報を設定し `npx aws-cdk@2 deploy --all --require-approval never` を実行。設定値そのものは本書に記載しない | never-run / 未検証（run 0 件）。repo-level の secrets / variables は 0 件だったが、organization-level / environment-level は未確認のため、deployment の成否は断定できない |

読み取り専用の確認コマンド（再実行・dispatch はしない）:

```powershell
gh workflow list --repo WNYG0317/lecture_slack_inspection
gh run list --repo WNYG0317/lecture_slack_inspection
```

注意:

- 2026-12-18 時点で fork では 3 workflow とも `active` だが実行記録が 0 件であり（#28 / #32 とも 0 件を確認）、原因は読み取り専用調査では特定できていない（Actions permissions API は `enabled: true`、`allowed_actions: all`、workflow 既定権限 `read` を返した）。fork 側の Actions 設定の最終確認はリポジトリ管理者に残る。
- upstream（`matsuolab/lecture_slack_inspection`）には同一ファイルで豊富な実行履歴と直近の成功があるが、リポジトリと設定が異なるため **fork の CI が動く証明にはならない**。
- `deploy.yml` は `--require-approval never` であり承認ゲートを持たない。dispatch する場合は Merge / Deploy の人間承認（[.agents/policies/human-approval.md](../.agents/policies/human-approval.md)）を前提とする。本書の調査では dispatch していない。

## Orca によるマルチエージェント連携

詳細は [multi-agent-setup.md](multi-agent-setup.md) を正とし、ロールと権限は [.agents/roles/README.md](../.agents/roles/README.md) を参照する。要点:

- GitHub Issues を作業の正本とし、原則 **1 Issue = 1 Branch = 1 Pull Request**。専用 worktree で作業し、他者の未コミット変更を上書きしない。
- 事前確認の例（対象リポジトリの Orca セッションで実行）:

  ```powershell
  git status --short --branch
  git worktree list --porcelain
  orca --version
  orca status --json
  orca agent installed --json
  orca skills get orca-cli
  orca skills get orchestration
  ```

  `agent installed` は起動候補の一覧であり、認証・利用枠・実際の応答を保証しない。
- 疎通確認では読み取り専用の短いタスクを各ワーカーに 1 回ずつ依頼し、タスク受信と結果返却まで確認する。ワーカーは `brief` を読み、指定形式で報告する。Orca の通知が来たら案内された `orchestration check` で結果を受け取る。稼働中のワーカーを重複起動しない。
- 2026-12-18 の確認（#35）では、Codex と OpenCode が Orca ワーカーとしてタスクを受信し結果を返却した。OpenCode 2 と Pi は過去に Gemini の利用枠超過で準備できず、今回は再試行していない。その他のエージェントの疎通は未確認である。利用可能なモデル・利用枠・認証状態は変わりうる。
- Merge と Deploy の最終実行は人間の承認を得る。設定や認証情報の値は Issue・PR・ログに記載しない。

## Windows の制約（検証ホストで確認したもの）

- 裸の `python` は WindowsApps のスタブを指して使用不可。`py` の既定は 3.15.3 で（プロジェクトでの動作は未検証）、`py -3.11` / `-3.12` / `-3.13` は解決できなかった。グローバルな `pip` も PATH に存在しなかった。→ **`uv venv` ＋ `uv pip install --python <venv の python.exe>` の経路を使う**。
- `uv venv` が作る venv には既定で pip 本体が含まれない（`python -m pip` は失敗する）。pip 経路そのものは未実施であり、`uv pip` 経路で検証している。
- Node 26.14.0 は jsii 1.126.0 が「untested」と警告する対象範囲であり、CDK synth と infra テストが `EINVAL` で失敗した。ただし原因は未特定であり、CI と同版の Node 20 / Linux（WSL を含む）は再検証経路の候補の1つ（唯一の解決策・確定原因ではない）。
- `gh` は既定で upstream を解決するため、fork の Issue 参照時は `--repo WNYG0317/lecture_slack_inspection` の明示が必要である（未指定で upstream の別 PR が返る事象を #26 / #32 で確認）。
- `slack_sdk` には `__version__` 属性がないため、バージョン確認は `importlib.metadata.version` を使う（属性参照は失敗することを確認済み）。

## 確認済み / 未検証の一覧

| 項目 | 状態 |
| --- | --- |
| ルート `.venv`（Python 3.12）＋ `requirements.txt` ＋ `pytest tests/` | ✅ 確認済み（#26 で 170 passed、3.13 でも確認済み。#28 は件数 170 収集のみ確認で同一テスト識別子までは未証明） |
| `infra/.venv` のインストールと `aws_cdk` の import | ✅ 確認済み（jsii の Node 警告あり。`infra/requirements-dev.txt` は未導入） |
| `evals` の Python 側 import / `--help`、promptfoo `--version`（0.120.19） | ✅ 確認済み（評価の実行は未実施。`npm ci` は監査警告 40 件を報告したが是正していない） |
| CDK synth（Windows / Node 26） | ❌ 失敗を確認（`EINVAL`、原因未特定）。成功は未検証 |
| `infra/tests/`（3 件） | ❌ 失敗を確認（構築時の `EINVAL` でアサーション未評価、原因未特定）。成功・失敗の最終判定は未検証 |
| CI（fork の 3 workflow） | ⏺ 静的確認のみ。fork では never-run であり、実行結果は未検証 |
| Docker ビルド、pip ベース手順、macOS / Linux ローカル手順、Python 3.11 / 3.15 での実行、`infra/requirements-dev.txt` の互換性 | ⏺ 未検証・未実施 |
| promptfoo 評価、実 API 呼び出し、CDK deploy | ⏺ 未実施（クレデンシャル・外部データ・人間の承認が必要） |

## セキュリティと運用上の注意

- 秘密情報（API キー、トークン、認証情報の値）をコード、Issue、PR、ログ、本書に記載しない。詳細は [.agents/policies/security.md](../.agents/policies/security.md) を参照する。
- テストに必要なダミーと、実キーが必要な実行（評価・deploy・実 API 呼び出し）を混同しないこと。実キーを渡す実行は意図的に行っていない。
- GitHub の設定変更、workflow の rerun / dispatch、deploy は本書の調査範囲外であり、行う場合は人間の承認を前提とする。

## 残る決定事項・次の確認

1. PR #47（#32）/ #48（#26）/ #50（#28）がマージされたら、本書の出典参照を実パスへの相対リンクに置換し、内容の差分を再確認する。
2. Python の基準バージョン（3.11 / 3.12 / 3.13 の混在）を統一するかどうかを決める。
3. Node 20 / Linux（WSL 含む）など別環境で CDK synth と `infra/tests/` を再検証し、原因切り分けとアサーションの成否を確定する。
4. fork で Actions が一度も実行されていない原因をリポジトリ管理者が確認する（設定変更は人間の作業）。
5. `infra/requirements-dev.txt`（pytest 6.2.5）と `lambda/requirements.txt` の transitive 浮動、PyYAML の無固定インストールの扱いを決める。
