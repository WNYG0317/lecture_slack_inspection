# Git と変更管理

## ブランチ戦略
- 作業前に `git status`、現在のブランチ、作業場所、関連 Issue を確認する。
- **1 Issue = 1 Branch = 1 Pull Request** を原則とし、Orchestrator（Codex）がタスクごとに専用ブランチを用意してから委任する。読み取り専用タスクも専用ブランチを用意するが、変更がない場合に空の PR は作らず結果を Issue で追跡する。`main` への直接変更を避ける。
- ブランチ名は `<type>/<issue-number>-<short-description>` とする。例: `feat/14-bedrock-integration`、`docs/30-agent-guidelines`。
- 他者の未コミット変更・未追跡ファイルを保持し、無断で上書き・削除しない。
- 関連しない変更を混ぜず、ユーザーの指示と実行環境の権限に従ってコミット・プッシュ・PR を行う。
- Merge・Deploy は [human-approval.md](human-approval.md) に従う。

## Gitmoji
- コミットメッセージには変更の目的に合う Gitmoji を先頭に付ける。既存履歴には Gitmoji を使わない形式もあるため、過去の履歴は書き換えない。
- 例: `✨ add Bedrock integration`（機能）、`🐛 handle API errors`（修正）、`📝 document setup`（文書）、`✅ add regression tests`（テスト）、`🔧 configure evaluation`（設定）。
- 1 コミットの目的を簡潔に記し、秘密情報や実在する投稿を含めない。

## Issue・PR の紐付け
- GitHub Issues を作業の正本とし、対象 Issue の要件・依存関係・完了条件を確認する。
- PR 本文には関連 Issue 番号、変更内容、影響範囲、テスト結果と未実施理由を記載する。リポジトリの PR テンプレートを使う。
- PR のマージで Issue を完了できる場合に限り、`Closes #番号` などのクローズキーワードを使う。部分対応は `Refs #番号` などで関連付ける。
- 不確かな完了状態を推測して Issue をクローズしない。
