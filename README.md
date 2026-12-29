## ディレクトリ構成

```
lecture_slack_inspection/
├── .github/               # GitHub Actions ワークフロー
├── contracts/             # API仕様・スキーマ・テストデータ
│   ├── specs/             # Markdown仕様書
│   ├── schemas/           # JSONスキーマ
│   └── fixtures/          # テスト用JSONフィクスチャ
├── evals/                 # プロンプト評価（promptfoo）
│   └── promptfoo/         # 評価設定・テストケース
├── infra/                 # AWS CDK インフラ定義
│   ├── stacks/            # CDKスタック
│   └── tests/             # インフラテスト
├── lambda/                # Lambda アプリケーション
│   ├── app_alert/         # 警告通知（承認ボタン）
│   ├── app_batch/         # バッチ処理（定期スキャン）
│   ├── app_inspect/       # 投稿検査（Events API）
│   ├── app_oauth/         # OAuth認証
│   ├── app_remind/        # リマインダー通知
│   ├── common/            # 共通モジュール
│   └── Dockerfile         # Lambdaコンテナ定義
├── prompt_engineering/    # プロンプトエンジニアリング
├── tests/                 # テストコード
│   ├── conftest.py        # pytest設定
│   ├── unit/              # ユニットテスト
│   └── integration/       # 統合テスト
├── requirements.txt       # 共通依存
└── README.md              # 本ファイル
```

---

## Lambda アプリケーション一覧

| Lambda | 役割 | トリガー |
|--------|------|----------|
| `app_inspect` | 投稿検査・違反判定 | Slack Events API |
| `app_alert` | 警告通知（承認ボタン） | Slack Interactive |
| `app_remind` | リマインダー送信 | スケジュール |
| `app_batch` | 一括スキャン処理 | スケジュール |
| `app_oauth` | ワークスペース認証 | Slack OAuth |

### Python 依存関係

- `.python-version` と Lambda の Dockerfile は Python 3.12 を使用します。ルートの `requirements.txt` は開発・テスト用、`lambda/requirements.in` は Lambda の直接依存の入力、`lambda/requirements.txt` は推移依存を含む生成済みロックです。Lambda と開発の共通依存を同じ版に固定し、テストで整合性を確認します。
- `infra/requirements.txt` は CDK 用の別環境で、botocore は 1.42.48（開発・Lambda は 1.42.49）です。これらを同一環境に重ねてインストールする前提ではありません。
- Lambda イメージはロックの SHA-256 を pip で検証し、wheel のみをタスクディレクトリにインストールします。ロックは Python 3.12 向けに生成し、環境マーカーと複数プラットフォームの配布物のハッシュを含みます。OS・CPU によって選択される wheel は異なり、ベースイメージは可変タグのため、イメージ全体のビット単位の再現性は保証しません。Windows での成功や他アーキテクチャ向け wheel の取得は Linux の実行検証を代替しません。
- 依存更新時は入力とルートの版を合わせ、リポジトリルートから `uv pip compile lambda/requirements.in --constraint requirements.txt --python-version 3.12 --universal --only-binary :all: --generate-hashes --upgrade --no-header --output-file lambda/requirements.txt` でロックを再生成します（今回 uv 0.13.6）。差分、ハッシュ、Python 3.12 の依存解決、テスト、対象アーキテクチャの Lambda イメージを確認してください。ハッシュは成果物の一致を検証するものであり、脆弱性がないことの証明ではありません。
- 2026-12-29 にルートと Lambda ロックの 38 の異なる固定版を OSV の PyPI querybatch で照合し、再照合では該当 advisory は返りませんでした（将来の安全性を保証するものではありません）。certifi 2026.10.19、anyio 4.14.2、idna 3.15、requests 2.33.1、および開発用 pytest 9.0.3・Pygments 2.20.0 は、以前の固定版で検出された advisory の修正を含みます。主な根拠は [certifi](https://github.com/advisories/GHSA-6q48-6c7w-9gw2)、[anyio TLS](https://github.com/advisories/GHSA-82r6-8w77-94w6)、[anyio process pool](https://github.com/advisories/GHSA-5p39-cfhj-2xmp)、[idna](https://github.com/advisories/GHSA-65pc-fj4g-8rjx)、[requests](https://github.com/advisories/GHSA-gc5v-m9x4-r6x2)、[pytest](https://github.com/advisories/GHSA-6w46-j5rx-g56g)、[Pygments](https://github.com/advisories/GHSA-5239-wwwm-4pmq) です。urllib3 2.8.1 は [2.8.0 までの修正](https://github.com/urllib3/urllib3/releases/tag/2.8.0) と [後続の修正](https://github.com/urllib3/urllib3/releases/tag/2.8.1) を含みます。
- 上記監査は `infra/requirements.txt` とベースイメージのシステムパッケージを含みません。infra は変更前の certifi、anyio、idna、requests、urllib3 等を含む別環境であり、CDK の実行時にそれらを利用する可能性があります。既存リスクの評価と修正は #75 / PR #92 の引き継ぎで追跡し、専用の後続対応が必要です。
- CI は現在ルートの依存関係をインストール後、pytest 等をアップグレードします。CI 固有の固定と実行環境の整合は #60 で扱います。実サービスの挙動はローカルの依存解決・テストだけでは確認できません。

---

## 詳細ディレクトリ

### `contracts/`
API仕様・スキーマ・テストデータを管理。

| ディレクトリ | 説明 |
|-------------|------|
| `specs/` | Markdown仕様書（Block Kit、Lambda入力） |
| `schemas/` | JSONスキーマ（データ検証） |
| `fixtures/` | テスト用JSONデータ |

### `evals/`
プロンプト評価・改善。

- `promptfoo/`: 評価設定とテストケース
- 評価対象: `lambda/app_inspect/services/data/prompts/`

### `infra/`
AWSインフラ（CDK）。

- `stacks/`: API Gateway、Lambda、IAM定義
- `tests/`: CDKユニットテスト

### `lambda/`
アプリケーションコード（Bot本体）。

#### `app_inspect/` - 投稿検査
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/inspection_flow.py` | 検出フロー制御 |
| `services/violation_detector.py` | 違反検出 |
| `services/moderation.py` | モデレーション処理 |
| `services/violation_transition.py` | 状態遷移 |
| `components/slack_builder.py` | Slackメッセージ構築 |
| `components/slack_event_parser.py` | イベント解析 |

#### `app_alert/` - 警告通知
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/actions.py` | ボタンアクション処理 |

#### `app_remind/` - リマインダー
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/reminder.py` | リマインダーロジック |

#### `app_batch/` - バッチ処理
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/scanner.py` | スキャンロジック |

#### `app_oauth/` - OAuth認証
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |

#### `common/` - 共通モジュール
| ファイル | 説明 |
|----------|------|
| `notion_client.py` | Notion APIクライアント |
| `slack_utils.py` | Slackユーティリティ |
| `template_manager.py` | テンプレート管理 |
| `secret_manager.py` | シークレット管理 |
| `observability.py` | ログ・メトリクス |
| `health.py` | ヘルスチェック |

### `tests/`
テストコード。

| ディレクトリ | 説明 |
|-------------|------|
| `conftest.py` | pytest設定・フィクスチャー |
| `unit/` | ユニットテスト |
| `integration/` | 連携テスト・契約検証 |

---

### プロンプト更新
- 本番: `lambda/app_inspect/services/data/prompts/`
- 評価: `evals/promptfoo/`

### テスト追加
- ユニット: `tests/unit/test_<app>.py`
- 統合: `tests/integration/`
- 契約: `tests/integration/test_a_to_b_flow_contract.py`

### ログ確認
- `lambda/common/observability.py`で構造化ログ
- CloudWatch Logsで参照
