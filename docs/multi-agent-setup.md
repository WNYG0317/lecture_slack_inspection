# Orca によるマルチエージェント開発

この文書は、M-1.7（Issue #31）で確認したローカル環境の使い方と制限をまとめる。GitHub Issues を作業の正本とし、各ロールの責務と権限は [役割一覧](../.agents/roles/README.md) を参照する。

このプロジェクトでは Codex と OpenCode を中心に運用し、両者の起動と結果の受け渡しを優先して確認する。Pi と Gemini モデルの利用可否は確認の優先度を下げ、必要になった場合に確認する。

## 前提

- Orca が起動し、使用するエージェントの CLI と認証・モデル設定が、その実行環境で利用可能であること。
- このリポジトリで `AGENTS.md` と `.agents/` の方針を読み、対象 Issue と依存関係を確認すること。
- 設定や認証情報の値を Issue・PR・ログに記載しないこと。詳細は [セキュリティ方針](../.agents/policies/security.md) を参照する。
- 調査時の Orca CLI は 1.4.313。CLI やホストのバージョンによって実際のコマンドや利用可能な機能は異なり得る。

## 事前確認

次のコマンドを、対象リポジトリの Orca セッションで実行する。`orca` が見つからない場合の実行ファイルの選び方や、接続エラー時の手順は、インストール済みの `orca-cli` スキルと実行環境の権限を確認する。

```powershell
git status --short --branch
git worktree list --porcelain
orca --version
orca status --json
orca agent installed --json
orca skills get orca-cli
orca skills get orchestration
```

`agent installed` は起動候補の一覧であり、認証、モデルの利用枠、実際の応答を保証しない。JSON の詳細には環境固有の情報が含まれるため、結果の公開前に不要な情報を除く。

## 読み取り専用の疎通確認

以下はローカルの現在の Orca ワークスペースで、Codex と OpenCode をそれぞれ起動して短いタスクを依頼する例。各コマンドは別のワーカーを起動するため、重複実行しない。共有 worktree での同時作業は、読み取り専用など互いに競合しない作業に限定する。

```powershell
orca orchestration worker-start --environment local --spec 'Say hello and report completion. Do not edit files.' --worktree current --agent codex --json
orca orchestration worker-start --environment local --spec 'Say hello and report completion. Do not edit files.' --worktree current --agent opencode --json
```

起動結果の `ready` は受け付け可能な状態を示す。タスクの受信と結果の返却が確認できるまでは、疎通確認を完了としない。ワーカーは開始時の案内に従い `brief` を読み、指定された `worker_done` で報告する。Orca の通知が来たら、通知に示された `orchestration check` コマンドで結果を受け取る。再試行や異常時はバージョン対応のスキルガイドに従い、処理中のワーカーを重複起動しない。

## worktree と Issue の運用

- 原則は **1 Issue = 1 Branch = 1 Pull Request**。コードや文書を変更する担当範囲とブランチを明確にする。
- 使用中の worktree や未コミット変更を上書きしない。開始前に `git status` と `git worktree list` を確認する。
- 書き込みが競合する作業は、Orca のガイドに従って別の worktree・ブランチに分ける。既存の稼働中ワーカーには重複して仕事を割り当てない。
- ワーカーへの依頼と報告は [タスク](../.agents/templates/task.md)・[引き継ぎ](../.agents/templates/handoff.md) の項目を使い、対応する Issue に追跡可能な形で残す。テンプレート本体には個別の結果を書かない。
- Merge と Deploy の最終実行は人間の承認を得る。詳細は [承認方針](../.agents/policies/human-approval.md) を参照する。

## 確認結果と制限

2026-12-18（JST）に Issue #35 の読み取り専用タスクで確認した。

| 対象 | 確認結果 |
| --- | --- |
| Orca | CLI 1.4.313。ローカル状態は稼働・接続可能。 |
| Codex | Orca ワーカーとしてタスクを受信し、結果を返却。 |
| OpenCode | Orca ワーカーとしてタスクを受信し、結果を返却。確認時は Muse Ember 1.1 Free を使用。 |
| OpenCode 2・Pi | 以前の確認では Gemini の無料利用枠制限で準備できなかった。今回の Issue #35 では再試行していない。 |
| その他のエージェント | インストール候補の一覧は確認したが、今回の Issue #35 での疎通は未確認。 |

利用可能なモデル、料金、認証状態、利用枠は変わり得る。起動時の設定を確認し、利用枠超過や認証エラーが出た場合は原因を記録する。新たなモデル契約や課金設定の変更は自動で行わない。
