> **2026-12-20 更新（Issue #26）:** Python 3.12 / Node 22 を基準の候補とし、test、synth、手動 deploy の CI ランタイムを揃えた。選定と承認待ちは [ADR 0001](../adr/0001-runtime-versions.md) を参照。以下の 2026-12-18 の記録は当時の実測であり、現在の CI 設定や未検証事項を示すものではない。既存の仮想環境は削除・再作成せず、必要なら別名で作成する。
>
> 2026-12-20 Windows 再検証: 既存 Python 3.12.16 venv で `python -m pytest tests/ -q` は 170 passed。別の一時ディレクトリに Node 22.24.0 と aws-cdk CLI 2.1151.0 を導入し、infra の Python 3.12 環境と組み合わせた `cdk synth --output <一時ディレクトリ>` は成功。Node 26 の EINVAL は以前の観測であり、原因の確定や Node 22 への変更だけで解消する保証はない。WSL Ubuntu は存在するが Node がなく synth は未実施。後続の PR #48 CI では pytest が成功し、cdk-synth は Node セットアップのパス解決で失敗した（run 50565455895）。修正後の CI と deploy は未実行。
>
> CDK の操作では Node 22 と infra の Python venv を PATH に入れ、`infra/` で `npx --yes aws-cdk@2 synth` を実行する。CLI の `@2` は浮動するため再現性は限定される。既存環境の上書きは避ける。

# Local Development Environment (Issue #26 / M-1.2)

## 以下は 2026-12-18 時点の履歴

以降の結論、CI 設定、未検証事項は当時の記録であり、現在の状態は冒頭の 2026-12-20 更新と ADR を参照。

- 対象 Issue: #26（WNYG0317/lecture_slack_inspection）「🔧 [M-1.2] Configure local development environment」
- 検証年月日: 2026-12-18（JST）
- 検証ブランチ: `chore/26-dev-environment`（`origin/main` = `ddfcc718d8bfd38b011be1ec5e78a610ccf60ee2` と同一コミットから開始。検証開始時の作業ツリーはクリーン）
- 変更範囲: 本ドキュメントのみ。仮想環境・`node_modules`・CDK 生成物はすべて `.gitignore` 済みのローカル生成物であり、コミット対象ではない。

> **「確認済み」と「未検証」を区別して記録する。** 本書の「確認済み」は、検証日・検証マシン上で実際にコマンドを実行し、結果を確認したものだけを指す。CI 設定ファイルや README に書かれている手順でも、ローカルで実行していないものは「未検証」と明記する。

## 2026-12-18 時点の結論（履歴）

| 対象 | 状態 |
| --- | --- |
| ルート `.venv`（Python 3.12.16）＋ `requirements.txt`（38 パッケージ固定）＋ `pytest tests/` | ✅ 確認済み: **170 passed** |
| 同テスト（Python 3.13.18、検証用一時 venv） | ✅ 確認済み: **170 passed**（一時 venv は検証後に削除） |
| `infra/.venv`（Python 3.12.16）＋ `infra/requirements.txt` のインストールと `aws_cdk` の import | ✅ 確認済み（jsii の Node バージョン警告あり。下記ブロッカー参照） |
| CDK synth（`npx aws-cdk@2 synth`、Windows / Node 26） | ❌ 確認済みブロッカー: `EINVAL` で失敗（下記） |
| `evals/.venv`（Python 3.12.16）＋ `lambda/requirements.txt` ＋ `pyyaml` の import / `--help` | ✅ 確認済み（ただし transitive 依存は浮動し、PyYAML はルート `requirements.txt` には含まれず追加が必要。下記） |
| promptfoo（`evals` で `npm ci` ＋ `npx promptfoo --version`） | ✅ 確認済み: `0.120.19`（固定版のまま起動確認のみ。評価自体は未実施） |

推奨のローカル基準環境は **Python 3.12**（Lambda ランタイム `lambda/Dockerfile` の `python:3.12` と一致）とする。
Python 3.13 でテストが通ることも確認済みだが、リポジトリ内の参照バージョンは統一されておらず（3.11 / 3.12 / 3.13 が混在）、
当時はバージョンの決定を残課題とした。現在は冒頭のとおり ADR 候補を提示している。

本書は Issue #26 の完了条件（DoD）をすべて満たしたとは主張しない。Python と venv の確認、
および主要コマンドの一部（テスト実行等）は確認済みだったが、当時の Node 26 の CDK synth は失敗し、promptfoo 評価は未実施だった。その後の Node 22 での synth 成功は冒頭を参照。

## 検証マシンとツールの実測値（2026-12-18）

| 項目 | 実測値 |
| --- | --- |
| OS | Microsoft Windows 11 Pro 10.0.26300（AMD64）、PowerShell 7.7.1 |
| `uv` | `uv 0.13.6 (329bf9448 2026-10-26 x86_64-pc-windows-msvc)`（`C:\Users\yasuh\.local\bin\uv.exe`） |
| `python`（裸のコマンド） | ❌ 使用不可。WindowsApps のスタブを指し `Python was not found; ...` で終了する |
| `py` ランチャー | 既定は Python **3.15.3**（プロジェクトでの動作は未検証）。`py -3.11` / `-3.12` / `-3.13` のいずれもこのマシンでは解決できない |
| `pip`（グローバル） | PATH 上に存在しない |
| uv 管理の CPython | **3.12.16** が検証前からインストール済み。3.13.18 は検証中に uv がダウンロードして使用可能になった（新規マシンでは取得にネットワークが必要） |
| Node.js / npm | `v26.14.0` / `11.21.3`（CI の Node 20 とは異なる。下記警告参照） |
| Docker | `Docker version 29.10.1`（存在のみ確認。Dockerfile ビルドは未検証） |
| Git / gh | git `2.56.1.windows.1` / gh `2.106.1` |

実測上の注意:

- 裸の `python` / `py -3.x` / グローバルの `pip` には依存せず、**`uv venv` ＋ `uv pip install --python <venv の python.exe>`** の経路を使うこと（後述の手順はこの経路で検証済み）。
- `uv venv` が作る venv には既定で **pip 本体が同梱されない**（`python -m pip` は `No module named pip` になる）。pip を使いたい場合は `--seed` を付けるか、 `uv pip` を使うこと。pip 経路そのものは本検証では未実施。
- `slack_sdk` には `__version__` 属性がないため、バージョン確認は `importlib.metadata.version("slack_sdk")` を使うこと（直接属性参照は `AttributeError` で失敗することを確認済み）。
- このリポジトリの `gh` 既定リモートは upstream（`matsuolab/lecture_slack_inspection`）であり、`gh issue view 26` は upstream の PR #26 を返した。fork の Issue を参照する場合は `--repo WNYG0317/lecture_slack_inspection` の明示が必要。

## リポジトリ内の Python バージョン参照（混在している）

| 参照元 | バージョン | 備考 |
| --- | --- | --- |
| `lambda/Dockerfile` | 3.12（`public.ecr.aws/lambda/python:3.12`） | Lambda ランタイム。ローカル基準として推奨する根拠 |
| `.github/workflows/test_lambda.yml` | 3.13（ubuntu-latest） | `requirements.txt`（ルート）をインストールし `pytest tests/ -v` を実行。加えて `pip install -U pytest pytest-mock jsonschema` で無固定版へ上書きする手順がある（ローカルの固定版検証とは差異あり） |
| `.github/workflows/cdk-synth.yml` / `deploy.yml` | 3.11、Node 20（ubuntu-latest） | `infra/` で `infra/requirements.txt` をインストール |
| `infra/README.md` | Python 3.11 以上（推奨）、Node（`npx` 用） | 上限の指定なし |
| `evals/README.md` の例 | Python 3.13（`uv venv --python 3.13 evals/.venv`）、Node 18 以上 | 例示であり、3.12 でも import・`--help` は確認済み（後述） |

依存関係ファイルの位置づけ:

| ファイル | 内容 | 再現性 |
| --- | --- | --- |
| `requirements.txt`（ルート） | 38 パッケージのバージョンを固定（boto3、openai、slack_sdk、pytest 9.0.2、pytest-mock、pydantic 等）。**ハッシュ（`--hash`）は未記載**。PyYAML は含まれない | バージョン解決までは固定されるが、ハッシュによる完全性検証はないため、同一プラットフォーム・同一レジストリ状態・同一 Python 系での再現に限定される。再現可能な検証はこのファイルで行った |
| `lambda/requirements.txt` | boto3 / openai / requests / slack_sdk の 4 件のみ固定 | ⚠️ transitive 依存が未固定で浮動する（実測: pydantic 2.14.4、botocore 1.42.97 等、ルート固定版より新しい版が解決された） |
| `infra/requirements.txt` | aws-cdk-lib 2.199.0、jsii 1.126.0 等 38 パッケージを固定（ハッシュなし） | バージョン固定（インストール確認済み。ただし botocore はルート版 `1.42.49` ではなく `1.42.48`） |
| `infra/requirements-dev.txt` | `pytest==6.2.5` のみ | ⚠️ ルートの pytest 9.0.2 と競合し、Python 3.12/3.13 では互換性が疑われる。**今回はインストールしていない**（未検証。下記の未解決事項参照） |
| `evals/package.json` / `package-lock.json` | promptfoo `0.120.19` を固定 | `npm ci` での導入を確認済み。ただし lockfile の整合性情報に加え、プラットフォーム別 optional 依存、インストールスクリプトの扱い、registry／ミラー設定、Node／npm の版に依存するため、環境が変われば結果は変わりうる |

## 確認済みセットアップ手順（Windows / PowerShell）

検証時に確認した範囲は限定的であり、「認証情報なしのシェル」であったとは主張しない。実際に確認したのは、
実行前に当該シェルで `OPENAI_API_KEY`、`SLACK_BOT_TOKEN`、`NOTION_API_KEY`、`AWS_ACCESS_KEY_ID` の
4 つの環境変数が存在しないこと（有無のみ）だけである。確認していないもの:

- 上記以外の環境変数（例: `AWS_SECRET_ACCESS_KEY`、`AWS_PROFILE`）や、共有資格情報ファイル
  （`~/.aws/credentials` 等）・SSO キャッシュを含む AWS の資格情報チェーン全体。
  `lambda/common/secret_manager.py` は `boto3.client("ssm")` を使うため、既定チェーンがファイルから
  資格情報を拾う可能性を排除できない。
- リポジトリの `.env` の有無・内容。`evals/promptfoo/harness.py` の `load_api_key()` は
  `OPENAI_API_KEY` が無い場合に `.env` の `LLM_API_KEY` を読む実装であることを確認済みだが
  （今回の import のみの検証ではこの経路は実行していない）、`.env` が存在しないことは確認していない。
- モックの範囲。`tests/conftest.py` で `autouse=True` なのは `mock_env`（ダミー環境変数の設定）のみで、
  `mock_config` や `mock_external_services` 等は autouse ではなく、各テストが個別に要求する fixture である。
  したがって「全テストが外部サービスを一律にモックしている」とは主張しない。

実際に言えるのは、上記 4 環境変数が無いシェルで `pytest tests/` が 170 件 pass した、という事実までである。

### 1. メイン環境（ルート `.venv`、Python 3.12）

```powershell
# リポジトリルートで実行
uv venv --python 3.12 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt

.\.venv\Scripts\python.exe --version   # Python 3.12.16
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

実測結果:

- `uv pip install`: 38 パッケージをインストール。解決された版は `requirements.txt` の固定値と完全一致
  （例: boto3 1.42.48、botocore 1.42.49、openai 2.20.0、slack-sdk 3.40.0、pytest 9.0.2、pytest-mock 3.15.1、pydantic 2.12.5）。
- Import スモーク（`importlib.metadata.version` で確認）: 上記主要パッケージの import と版取得に成功。
- `pytest tests/ -v`: **170 passed in 3.65s**（Python 3.12.16、pytest 9.0.2）。
- venv は `.gitignore` の `.venv/` により追跡対象外（`git status` がクリーンなことを確認済み）。

### 2. Python 3.13 での同テスト（CI の test_lambda と同バージョン）

検証用の一時 venv（`.venv313check`）を作成して `requirements.txt` をインストールし、`pytest tests/ -q` を実行した。

- CPython **3.13.18**（uv がダウンロード）で **170 passed in 5.18s**。
- 一時 venv は検証後に削除済み。恒常的な手順としては、3.12 の代わりに `--python 3.13` を指定するだけであり、他のコマンドは同一。

### 3. インフラ環境（`infra/.venv`、任意）

```powershell
uv venv --python 3.12 infra/.venv
uv pip install --python infra\.venv\Scripts\python.exe -r infra\requirements.txt
infra\.venv\Scripts\python.exe -c "import aws_cdk"   # 成功（下記の Node 警告が出力される）
```

- 38 パッケージ（aws-cdk-lib 2.199.0、jsii 1.126.0 等）のインストールと `aws_cdk` の import は確認済み。
  なお synth コマンドの `npx aws-cdk@2` はメジャー指定であり、実行時点の最新 2.x を取得する浮動指定である
  （CLI の版は固定されていないため、実行時期により結果が変わりうる）。
- 同時に出力された警告: jsii 1.126.0 が `This software has not been tested with node v26.14.0` と警告し、
  検証時点の警告文ではサポート範囲は Node `^18 / ^20 / ^22 / ^24`（^24 は Planned）と表示された。
  ローカルの Node 26.14.0 はその警告の対象であり（未検証扱い）、CI は Node 20 を使用している。
  CDK 作業を行う場合は CI と同版の **Node 20 での再検証を推奨**する
  （Node 20 の現在のサポート期間や LTS 状態は本検証では確認しておらず、本書では主張しない）。

### 4. 評価環境（`evals/`、任意）

```powershell
# Python 側（evals/README.md の例は 3.13 だが、ここでは 3.12 で検証）
uv venv --python 3.12 evals/.venv
uv pip install --python evals\.venv\Scripts\python.exe -r lambda\requirements.txt pyyaml

# Node 側
cd evals
npm ci
npx promptfoo --version    # 0.120.19
```

実測結果:

- **PyYAML の追加インストールが必要。** ルート `requirements.txt` だけを入れた venv では
  `evals/promptfoo/load_dataset.py`（評価データセットをテストケース YAML へ変換する準備工程。`import yaml` を行う）は
  実行できず、`ModuleNotFoundError: No module named 'yaml'` になることを再確認済みである。
  したがってデータセット準備を行う環境には、ルート要件に加えて PyYAML が別途必要であり、
  本検証の `evals/.venv` はその追加要件を満たす目的の別 venv である。
  `pyyaml` は README の例どおり無固定でインストールされ、**6.0.5** が解決された（再現性の観点では未固定が残るため、
  版の固定は今後の決定事項。本書では追跡対象の requirements を変更していない）。
- `lambda/requirements.txt` の transitive は浮動した（上表参照）。評価コード本体の import には影響しなかったが、
  より再現性が高いのはルート `requirements.txt` のバージョン固定版を流用する方であり
  （ただしハッシュ未固定という限定は上表のとおり残る）。
- `evals/promptfoo/harness.py` の import、`load_dataset.py --help`、`summarize.py --help` の実行を確認。
- `npm ci`: 873 パッケージをインストール。`npx promptfoo --version` は **0.120.19** を返した
  （最新版 0.128.0 への更新を促す通知が出るが、ロックファイルの固定版を維持する）。
  なお `npm ci` は監査結果として `40 vulnerabilities (1 low, 19 moderate, 15 high, 5 critical)` を報告した。
  本 Issue では是正していない（情報として記録のみ）。
- promptfoo の評価実行（`npm run eval` 等）は API キーとリポジトリ外のデータセットが必要なため **未実施**。

### macOS / Linux の同等手順（未検証）

このマシンは Windows のみのため、POSIX 向けコマンドは実行していない。対応付けの目安:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m pytest tests/ -v
```

## 確認済みブロッカー

### CDK synth が Windows + Node 26 環境で失敗する

`infra/` で venv を有効化し `npx --yes aws-cdk@2 synth` を実行したところ、exit 1 で失敗した。

```
jsii.errors.JavaScriptError:
  Error: EINVAL: invalid argument, open '...\m1-26-env\lambda\Dockerfile'
...
RuntimeError: EINVAL: invalid argument, open '...\m1-26-env\lambda\Dockerfile'
python app.py: Subprocess exited with error 1
```

- 失敗箇所は `infra/stacks/infra_stack.py` の `DockerImageFunction`（`lambda/` をアセットとする資産の fingerprint 計算時）。
- `lambda/Dockerfile` 自体は存在し、通常ファイル（シンボリックリンクではない）であることを確認済み。
- 原因は未特定。候補としては、(a) jsii 1.126.0 / aws-cdk-lib 2.199.0 と Node 26 の組み合わせ（上記の「untested」警告と整合する）、
  (b) Windows 上のパス／ファイル fingerprint の挙動、が考えられるが、どちらも検証で確定したものではない。
- CI（`cdk-synth.yml`）は ubuntu-latest + Python 3.11 + Node 20 で同コマンドを実行しており、
  **ローカル Windows 環境での失敗をもって CI の失敗とはみなさない**。再検証には CI と同版の Node 20（および可能なら WSL/Linux）環境が必要。
- 失敗時に生成された `infra/cdk.out` は `.gitignore` 済みであり、検証後に削除した。

## 未検証・未実施事項

以下は本検証で実行していない。完了条件の主張には含めないこと。

| 項目 | 理由・備考 |
| --- | --- |
| CDK synth の成功（Node 20 / Linux / WSL） | 上記ブロッカー。再検証環境の用意が必要 |
| `infra/tests/unit/test_infra_stack.py` の実行 | `aws_cdk` のスタック構築を含むため、synth と同じ fingerprint 経路に当たる可能性が高いが、実行自体はしていない（「同じ失敗」とは断定しない） |
| Python 3.11 でのインストール・テスト | CI の CDK/deploy は 3.11 だが、ローカルには 3.11 が未導入（uv でダウンロード可能ではある）。3.12 / 3.13 のみ検証済み |
| Python 3.15（`py` の既定）での動作 | 未検証。固定版パッケージの wheel 互換性も含め不明 |
| pip ベースのセットアップ手順（`python -m venv` + `pip install`） | 裸の `python` がスタブ、uv venv に pip がなく、本検証の経路（uv pip）とは別手順のため未実施 |
| macOS / Linux での手順 | 検証マシンが Windows のみ |
| `lambda/Dockerfile` の Docker ビルド | Docker 本体（29.10.1）は存在したが、イメージ取得・ビルドは行っていない |
| promptfoo による評価実行、Slack / Notion / OpenAI / AWS への実呼び出し | クレデンシャルとリポジトリ外データが必要なため、実キーを明示的に渡す実行は意図的に未実施。ただし資格情報チェーン全体や `.env` の有無は未確認のため、外部資格情報への一切の不参照は主張しない（前述の確認範囲を参照） |
| CDK deploy / diff | 対象外。マージ・デプロイは人間の承認事項 |
| CI の `pip install -U pytest pytest-mock jsonschema` 上書き手順の再現 | ローカル検証は固定版のみで実施。CI が上書き後の版でテストする点は未検証の差異として残る |
| `infra/requirements-dev.txt`（pytest 6.2.5）のインストール | ルートの pytest 9.0.2 と競合。インストールせず、互換性は未検証とした |

## 環境固有の前提・注意事項

- **Python の基準バージョンは未統一。** 3.12（Lambda）/ 3.13（テスト CI・evals 例）/ 3.11（CDK CI・infra README）が混在する。
  本検証では両ランタイム（3.12 / 3.13）でテストが通ることを確認したが、どれを正とするかの決定は残っている。
- **再現性の範囲は「バージョン固定」までであり、環境間の同一結果は保証しない。**
  ルート `requirements.txt` は全件バージョン固定だが `--hash` による完全性検証はなく、
  レジストリの内容・ミラー設定・プラットフォーム（wheel や optional 依存の選択）・
  Python／Node／npm の版が変われば、解決結果やインストール結果は変わりうる。
  `npm ci` も同様にプラットフォーム／レジストリ依存であり、今回の Node 26 環境では
  一部パッケージのインストールスクリプトに関する警告も出たため、別環境での同一結果は未検証である。
  `lambda/requirements.txt` 単体ではさらに transitive が浮動し、同じ手順でも解決版が変わりうる（実測で差異あり）。
- **`infra/requirements-dev.txt` の pytest 6.2.5 は要見直し候補。** ルート固定の pytest 9.0.2 および
  CI テストワークフローの無固定アップグレードと矛盾している。ただし本 Issue では追跡対象の requirements を変更していない。
- **Node バージョンの前提がマシン間で割れる。** jsii 1.126.0 は Node 26 を「untested」と警告する。
  promptfoo 0.120.19 は Node 26 上で `--version` に成功したが、CDK synth は失敗した（原因未特定）。
  CDK を触る環境は CI が固定する Node 20 を前提とするのが安全である
  （Node 20 の現在のサポート期間・LTS 状態は本検証では確認しておらず、本書では主張しない）。
- **実キーを明示的に渡さずに実行できた検証は `pytest tests/` までである。**
  ただし確認範囲は 4 環境変数の欠落のみであり、AWS の資格情報チェーン全体や `.env` の有無は未確認のため、
  外部資格情報を一切参照しなかったとは主張しない。あわせて、外部サービスのモックは一律ではなく
  （`autouse` なのはダミー環境変数を設定する `mock_env` のみで、他の fixture は各テストが個別に要求する）、
  「全テストがモック済み」とも主張しない。逆に、評価（promptfoo）は API キー経路
  （環境変数、または `.env` の `LLM_API_KEY`）とリポジトリ外データセットが必要であり、
  その end-to-end 実行は未検証のままである。CDK synth の成功も未検証（上記ブロッカー参照）。
- venv の置き場所（`.venv/`、`infra/.venv/`、`evals/.venv/`）と `evals/node_modules/`、`infra/cdk.out/` は
  すべて `.gitignore` 済みで、`git status` がクリーンであることを各段階で確認した。
  再構築は各ディレクトリの venv 削除後に上記手順を再実行するだけである。

## コマンド実績サマリ（再実行用）

```powershell
# 検証済み（Windows / PowerShell / Python 3.12.16 / uv 0.13.6）
uv venv --python 3.12 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m pytest tests/ -v        # 170 passed

# Python 3.13.18 でも 170 passed を確認済み（--python 3.13 に置き換えるだけ）

# infra はインストールまで確認済み。synth は本環境では失敗（上記ブロッカー参照）
uv venv --python 3.12 infra/.venv
uv pip install --python infra\.venv\Scripts\python.exe -r infra\requirements.txt

# evals は import / --help / promptfoo --version まで確認済み。eval 実行は未実施
# 注: load_dataset.py によるデータセット準備には PyYAML が追加で必要（ルート venv 単体では import yaml が失敗する）
uv venv --python 3.12 evals/.venv
uv pip install --python evals\.venv\Scripts\python.exe -r lambda\requirements.txt pyyaml
cd evals; npm ci; npx promptfoo --version             # 0.120.19
```
