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
