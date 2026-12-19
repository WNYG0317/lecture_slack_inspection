# M-1.3 既存システムの構造分析

- 対象: [Issue #27](https://github.com/WNYG0317/lecture_slack_inspection/issues/27)（親 #8）。調査基準は `ddfcc718d8bfd38b011be1ec5e78a610ccf60ee2`、2026-12-18 時点の `docs/27-architecture-analysis`。以下の「コード確認」は当該版の静的調査であり、本番での動作確認を意味しない。
- 秘密値、実投稿、外部環境やログは参照していない。実際のデプロイ版・設定・接続先・権限・稼働状況は未確認。

## 構成と責務（コード確認）

| ディレクトリ | 責務と根拠 |
| --- | --- |
| `lambda/app_inspect/` | Slack イベントの受付、投稿・編集の解析、判定、記録・管理者通知（`handler.py`、`components/slack_event_parser.py`、`services/inspection_flow.py`）。 |
| `lambda/app_alert/` | 管理者ボタンの受付と警告・再警告・状態更新（`handler.py`、`services/actions.py`）。 |
| `lambda/app_oauth/`、`lambda/app_admin/` | Slack インストールとワークスペース別設定の保存、許可リスト追加（各 `handler.py`）。 |
| `lambda/app_remind/`、`lambda/app_batch/` | 時間経過・投稿削除の確認、過去投稿の手動一括検査（各 `handler.py` と `services/`）。 |
| `lambda/common/` | Notion API、Slack 補助、SSM パラメータ、テンプレート、ログ・メトリクス、ヘルスチェック（`notion_client.py`、`secret_manager.py`、`template_manager.py`、`observability.py`、`health.py`）。 |
| `infra/` | CDK による API Gateway、6 Lambda、EventBridge、IAM 等の定義（`infra/stacks/infra_stack.py`）；`infra/tests/` にインフラテスト。 |
| `contracts/`、`tests/` | ボタン値のスキーマ・入力例、単体・連携・既知問題再現テスト（`contracts/schemas/`、`contracts/fixtures/`、`tests/unit/`、`tests/integration/`、`tests/repro/`）。 |
| `evals/`、`docs/` | Promptfoo 評価用の設定・ハーネスと、既存要件・設計・調査資料（`evals/promptfoo/`、`evals/README.md`、`docs/requirements/`）。 |

## 処理と依存関係（コード確認）

1. **投稿・編集**: Slack Events API → API Gateway `POST /slack/events` → `app_inspect`。再送ヘッダー付きは署名検証より前にスキップし、それ以外は署名検証後、対応するメッセージを抽出する。ワークスペース別 Slack 設定を SSM から読み、Slack のユーザー情報を参照する（`infra/stacks/infra_stack.py:473`、`lambda/app_inspect/handler.py:83`、`lambda/app_inspect/components/slack_event_parser.py:14`、`lambda/app_inspect/services/config.py:27`）。
2. **判定**: `app_inspect` は共通条文と Notion のワークスペース別条文を使い、OpenAI へ投稿本文を渡す。CDK 既定は `OpenAIModel=gpt-4o-mini`、`DetectionMode=auto`。`auto` はモデル名を前後の空白除去・小文字化した後、`gpt-4o-mini` で始まる場合にスコア方式、それ以外に Decisions API を選び、明示 `luna` は Chat Completions を使う。Decisions 失敗時は代替経路があり、判定例外が非違反になる経路がある（`infra/stacks/infra_stack.py:135`、`lambda/app_inspect/handler.py:29`、`lambda/app_inspect/services/violation_detector.py:131`、`:173`、`:237`、`:334`、`lambda/app_inspect/services/moderation.py:17`）。Amazon Bedrock はプロジェクトの移行目標であり、この判定経路の接続先としては確認できない（`.agents/context/project.md`）。
3. **記録・人の判断**: 通知対象の新規違反は Notion で重複確認・違反記録・条文関連付けを行い、Slack 管理者チャンネルにボタン付き通知を送る。編集は既存記録と判定結果に応じて通知・状態更新する（`lambda/app_inspect/services/inspection_flow.py:83`、`:161`、`:190`、`lambda/app_inspect/services/violation_transition.py`）。ボタン操作は `POST /slack/interactions` → `app_alert`、警告や再警告を元投稿のスレッドに送り、Notion の状態を更新する（`infra/stacks/infra_stack.py:479`、`lambda/app_alert/handler.py:45`、`lambda/app_alert/services/actions.py:122`）。
4. **定期処理**: EventBridge は `app_remind` を既定5分間隔で起動する。Notion の警告済み・対応中レコードを照会し、Slack の投稿存在確認、既定48時間後の管理者通知、削除時の状態更新を行う（`infra/stacks/infra_stack.py:160`、`:303`、`lambda/app_remind/handler.py:33`、`lambda/app_remind/services/reminder.py:23`、`:182`、`:288`）。Slack API の存在確認エラーも不在として扱われるため、誤終了の可能性がある。
5. **過去投稿**: `app_batch` は手動呼び出しを想定し、Slack `conversations.history` をページングして判定し、違反を Notion に記録する。`dry_run` は Notion 書き込みをしないが、違反本文の一部をログ出力するため実データの扱いに注意する（`lambda/app_batch/handler.py:1`、`:22`、`:62`、`lambda/app_batch/services/scanner.py:8`）。バッチは `run_moderation` を共有するが、リアルタイム側のローカル条文取得や管理者通知をこの経路では行わない（`lambda/app_batch/handler.py:105`、`:137`）。
6. **導入・設定**: OAuth の開始・コールバックは `app_oauth` が処理し、Slack で取得したトークン等を SSM に保存する。通知先は指定された場合に保存する。許可リスト追加用の `POST /admin/oauth-allowlist` は API Gateway の IAM 認証を指定し、`app_admin` が SSM を更新する（`lambda/app_oauth/handler.py:181`、`:194`、`:232`、`lambda/app_admin/handler.py:24`、`infra/stacks/infra_stack.py:347`、`:500`）。Notion クライアントは違反・条文・ヘルス情報等を扱い、SSM は実行時設定・秘密情報を供給する（`lambda/common/notion_client.py`、`lambda/common/secret_manager.py`）。

## 既存文書との差異・注意点

| 既存記述 | この版のコード・配置 |
| --- | --- |
| `README.md` はバッチを「スケジュール」と記載（`README.md:18`、`:41`）。 | CDK の EventBridge ターゲットは `app_remind` のみで、バッチハンドラーは手動起動を記述（`infra/stacks/infra_stack.py:303`、`lambda/app_batch/handler.py:1`）。別経路の実運用スケジュールは未確認。 |
| `docs/aws_architecture.md:25`、`:37` は Lambda 5 個、`:155` は OAuth のみが SSM 書き込み可能と記述。`README.md` の一覧と `docs/system_architect.md` の図にも `app_admin` がない。 | CDK は IAM 認証付き管理 API と 6 番目の `app_admin` を定義し、許可リストへの SSM 書き込みを付与する（`infra/stacks/infra_stack.py:347`、`:404`、`:500`）。 |
| `README.md:11`、`:23`、`:53` は `contracts/specs/` と `prompt_engineering/` を掲載。 | このチェックアウトの追跡ファイルには該当ディレクトリがない。入力仕様は `docs/lambdaA_input_event.md`、`docs/lambdaB_input_interactivity.md` 等にある。 |
| `docs/requirements/current_system.md` は `cae84fc` を基準とし、当時の本番はそれより前と明記。 | 本資料の基準は別コミットであり、当時の本番記述を現在の稼働状況の証拠にはできない。`docs/requirements/system_requirements.md` と `docs/requirements/decisions.md` は要件・検討事項を含み、現行実装や承認済み変更と混同しない。 |
| `docs/aws_architecture.md:131` はモデルの既定値を記載。 | バッチの CDK 環境変数には `OPENAI_MODEL` が渡されず、バッチ設定の既定値を使う（`infra/stacks/infra_stack.py:316`、`lambda/app_batch/services/config.py`）。リアルタイムのモデル設定変更がバッチにも伝わるとは限らない。 |

## 未確認事項と検証

- 稼働中のデプロイ SHA、CDK パラメータ、Slack の購読・権限、Notion DB の実スキーマ、OAuth 許可リスト、OpenAI の実モデル・方式、バッチの実行経路は運用者による確認が必要。既存の本番未移行の記述（`docs/research/20261013_detection_migration_todo.md`）も現時点の証明ではない。
- Slack 再送の破棄、判定例外の非違反化、Notion 更新失敗時の扱い、投稿存在確認エラーの誤終了は実装上のリスクであり、発生頻度・実環境への影響は未測定（`lambda/app_inspect/handler.py:91`、`lambda/app_inspect/services/moderation.py:44`、`lambda/app_alert/services/actions.py`、`lambda/app_remind/services/reminder.py:23`）。
- ログの機微情報に注意する。非モックのリアルタイム判定経路は、判定前に投稿本文の先頭20文字を情報ログに渡す（`lambda/app_inspect/handler.py:68`）。リマインダーも Notion の投稿内容から取り出したタイトルの先頭50文字を、リンク欠落等の処理でログに渡す（`lambda/common/notion_client.py:183`、`:410`、`lambda/app_remind/services/reminder.py:20`、`:225`、`:235`）。ログの実際の出力・保存状況は未確認。
- 検証は Issue の完了条件との照合、該当ソース・CDK・既存文書の静的読解、参照パスと Git 差分の確認。外部 API 呼び出し、実データ・秘密情報の閲覧、アプリの実行・本番検証は行っていない。
