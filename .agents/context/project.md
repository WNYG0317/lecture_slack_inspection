# Project Context

## Project Overview
- Project: PJT04
- Repository: lecture_slack_inspection
- Program: AI Engineering 2026 Autumn
- Development approach: Issue-driven development

## Objective
既存の Slack 投稿監視システムを改善し、Amazon Bedrock への移行、分類性能の向上、評価の再現性および運用品質の向上を目指す。

## Technology Stack
- Python、AWS Lambda、Boto3、AWS CDK
- Slack API、Notion API
- Promptfoo、pytest、GitHub Actions
- Amazon Bedrock（移行対象。現行実装・デプロイ状況は別途確認）

## Epics

以下の Epic と要件 ID の対応は設計案であり、正式な課題要件との最終照合が必要。

| ID | Epic | Requirements |
| --- | --- | --- |
| EP-01 | Project Initialization | M-1 |
| EP-02 | Data & Evaluation Infrastructure | M-2, O-1 |
| EP-03 | Amazon Bedrock Migration | M-3 |
| EP-04 | Classification Optimization | M-4, O-2 |
| EP-05 | Application Integration | M-5 |
| EP-06 | Security & Reliability | M-7, O-3, O-4 |
| EP-07 | Quality Assurance & Deployment | M-6, O-5–O-8 |
| EP-08 | Documentation & Delivery | M-8, O-9 |

## Reference Documents
- `order.pdf`（ローカル資料。取り扱いに注意）
- `README.md`
- `docs/requirements/system_requirements.md`
- `docs/requirements/current_system.md`
- `docs/requirements/decisions.md`
- `docs/aws_architecture.md`
- `docs/system_architect.md`
- `evals/README.md`

## Development Principles
- Issue-driven development
- Requirements traceability
- Reproducible evaluation
- Baseline-first optimization
- Security by design
- Human oversight

## Source of Truth
- Requirements: 正式なプロジェクト仕様
- Task status: GitHub Issues / Projects
- Implementation: リポジトリのソースコード
- Architecture decisions: `docs/requirements/decisions.md`（対象版を確認）
- Evaluation results: `evals/` の関連設定・結果（結果は外部管理の場合がある）

## 更新ルール
Human または Orchestrator が方針変更時に更新する。変更内容は正式な仕様や GitHub Issues と照合する。
