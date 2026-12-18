# エージェントの役割と権限

各ロールの Mission、Responsibilities、Inputs、Outputs、Authority、Constraints、Completion Criteria は対応するファイルを参照する。

## 役割分担

| ロール | 使用候補 | 担当 |
| --- | --- | --- |
| [Orchestrator](orchestrator.md) | Codex | タスク分解・依存関係の整理・進捗管理 |
| [Researcher](researcher.md) | OpenCode | 技術調査・既存コード分析 |
| [Implementer](implementer.md) | Codex | 機能実装・リファクタリング |
| [Evaluator](evaluator.md) | OpenCode | Promptfoo・モデル評価・実験 |
| [Tester](tester.md) | OpenCode | 単体・統合・回帰テスト |
| [Reviewer](reviewer.md) | Codex | コード品質・安全性・要件適合性の独立レビュー |

## 参考例: M-1.7 の専門担当と子 Issue

以下は M-1.7 を分解する際の参考例であり、すべての親 Issue に同じ7件や担当を適用する固定手順ではない。Orchestrator は対象 Issue の要件、成果物、依存関係、利用可能なエージェントに応じて必要な子 Issue と担当を決める。実際の M-1.7 の子 Issue は #31 で追跡する。これらの専門担当は既存ロールの責務に基づく作業上の担当であり、技術的な権限の付与を意味しない。

| 子 Issue ID | 担当・使用候補 | 既存ロールとの対応 | 主な成果物 |
| --- | --- | --- | --- |
| M-1.7.1 | Workspace Engineer — Codex + Human | Implementer・Orchestrator | Orca 開発環境 |
| M-1.7.2 | Agent Configuration Engineer — OpenCode | Researcher・Implementer | エージェント設定 |
| M-1.7.3 | Git Engineer — Codex | Implementer・Orchestrator | Branch・Worktree の並列開発環境 |
| M-1.7.4 | Security Engineer — Codex | Implementer・Reviewer | 権限・承認設定 |
| M-1.7.5 | Integration Engineer — Codex | Implementer・Orchestrator | エージェント間連携 |
| M-1.7.6 | Tester — OpenCode | Tester | E2E テスト結果 |
| M-1.7.7 | Documentation Writer — OpenCode | Researcher・Implementer | 運用マニュアル |

Orchestrator — Codex は全体管理を行う。Reviewer — Codex は実装者と独立したセッションでレビューする。Human は Orca 環境構築への協力と最終承認を担当する。OpenCode に割り当てる文書・設定作業の範囲は各子 Issue で明示し、アプリケーション実装は権限表に従う。

## 権限

| 操作 | Orchestrator | Researcher | Implementer | Evaluator | Tester | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| コードの読み取り | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| タスク割り当て | ✅ | — | — | — | — | — |
| 技術調査 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| アプリケーション実装 | — | — | ✅ | — | — | — |
| 評価コードの変更 | — | — | △ | ✅ | — | — |
| テストコードの変更 | — | — | ✅ | △ | ✅ | — |
| PR 作成 | ✅ | — | ✅ | ✅ | ✅ | — |
| 最終レビュー | — | — | — | — | — | ✅ |
| Merge・Deploy の承認 | — | — | — | — | — | — |

△ は担当範囲内で許可する。Merge・Deploy の最終承認は人間が行う。Reviewer は独立したセッションで最終レビューを行い、人間に承認を推奨する。

この表は運用上の方針であり、Markdown の記載自体は技術的な権限制御ではない。Orca・各エージェント・GitHub の実際の権限設定と組み合わせて運用する。
