# GitHub Projects と Issue ワークフロー（M-1.5 / Issue #29）

この文書は Issue #29「Configure GitHub Projects and issue workflow」の完了条件のうち、既存の GitHub Projects・リポジトリ・Issue の関連付けを読み取り専用で確認し、Epic / 要件 / 子 Issue の運用を記録するもの。プロジェクトの作成、アクセスや設定の変更、Issue の編集は行っていない。

- 調査日: 2026-12-18
- 対象 Issue: #29（[M-1.5] Configure GitHub Projects and issue workflow、OPEN）
- 対象リポジトリ: `WNYG0317/lecture_slack_inspection`
- 調査ブランチ: `docs/29-project-workflow`（調査開始時点で `origin/main` と同じコミット）
- 方針の正本: `AGENTS.md`、`.agents/context/project.md`、`.agents/context/current-state.md`、`.agents/policies/`、`.agents/workflows/issue-driven.md`、`.agents/roles/`

GitHub の状態は動的に変わるため、以下の GitHub サービスの確認結果は調査時点のスナップショットである。再確認する場合は「再現可能なコマンド」を実行し、結果の日付と一緒に記録すること。

## 結論の要約

| 項目 | 結果 |
| --- | --- |
| リポジトリの関連付け | 確認済み。公開フォーク `WNYG0317/lecture_slack_inspection`（親: `matsuolab/lecture_slack_inspection`）、既定ブランチ `main` |
| #29 の親子関係 | 確認済み。#29 は親 Issue #8 の子で、#8 は Epic #4 の子 |
| GitHub Projects（Projects v2）の関連付け | **未確認（ブロッカーあり）**。現在のトークンに `read:project` スコープが無く、プロジェクト一覧を取得できない。プロジェクトが存在しないと結論付けない |
| Epic / 要件 / 子 Issue の運用 | GitHub の親子関係と Issue 状態、要件ラベル、タイトル接頭辞で追跡する方針を確認。Project のステータス列（Todo 等）の有無は未確認のため、存在するものとして扱わない |
| マイルストーン | 確認済み。`state=all` とページングを指定した照会では、調査時点でリポジトリのマイルストーンは 0 件（既定の `open` のみの照会では不十分） |
| 作成・変更 | なし。プロジェクト作成、Issue 編集、設定変更、外部送信は行っていない |

## 確認済み: リポジトリの関連付け

`gh repo view` と REST API `repos/{owner}/{repo}` で以下を確認した。

| 項目 | 値（調査時点） |
| --- | --- |
| リポジトリ | `WNYG0317/lecture_slack_inspection` |
| 公開状態 | Public（`isPrivate: false`、`visibility: PUBLIC`） |
| フォーク | フォークであり、親は `matsuolab/lecture_slack_inspection`。このフォーク自体のフォーク数は 0 |
| 既定ブランチ | `main` |
| 主な言語 | Python（REST API の `language`） |

これは `.agents/context/project.md` の「Repository: lecture_slack_inspection」、`.agents/context/current-state.md` の「Repository: WNYG0317/lecture_slack_inspection」と一致する。

## 確認済み: Epic / 要件 / 子 Issue の階層

GitHub の `parent` / `subIssues` フィールド（親子関係）で確認した。M-1 周辺の主な階層は次のとおり。

```text
#4 Epic: Project Initialization（OPEN、親なし、子 1 件）
└─ #8 [M-1] (Prep): Fork the repository and put it into git history
   （OPEN、ラベル requirement:mandatory、子 9 件）
   ├─ #25 [M-1.1]（CLOSED）
   ├─ #26 [M-1.2]（OPEN）
   ├─ #27 [M-1.3]（OPEN）
   ├─ #28 [M-1.4]（OPEN）
   ├─ #29 [M-1.5] Configure GitHub Projects and issue workflow（OPEN）
   ├─ #30 [M-1.6]（CLOSED）
   ├─ #31 [M-1.7] Configure multi-agent development environment（OPEN、子 8 件）
   ├─ #32 [M-1.8]（OPEN）
   └─ #33 [M-1.9]（OPEN）
```

より深い例として、#31 の子は #35（CLOSED）と #37–#43（OPEN）の 8 件である。#20 は Epic #3「Bedrock Migration」の子で子 Issue を 8 件持つ。

Epic と題する Issue は #3、#4、#5、#7、#19、#21、#22、#23、#24 があり、いずれも調査時点で OPEN、親なしだった。ただし子 Issue の件数は Epic ごとに異なり、0 件の Epic もあった。タイトルが Epic であることだけから配下の Issue が揃っているとはみなさず、必ず `parent` / `subIssues` を確認すること。また「Evaluation Infrastructure」系の Epic タイトルが複数存在するように、名称の統一や重複の整理は人間の判断が必要であり、本調査では統合・改名していない。

### #29 自体の状態（調査時点）

- 状態: OPEN
- 親: #8（OPEN）
- 子 Issue: 0 件
- ラベル: なし
- アサイニー: なし
- マイルストーン: なし
- 完了条件（本文）: GitHub Projects とリポジトリ・Issue の関連付けを確認する、Epic・要件・子 Issue の管理方法とステータス運用を定義する、利用手順と未設定項目を記録する

## 要件との対応付け（トレーサビリティ）

- `.agents/context/project.md` は EP-01〜EP-08 と要件 ID（M-1〜M-8、O-1〜O-9）の対応表を持つ。ただし同ファイルは「設計案であり、正式な課題要件との最終照合が必要」と明記しており、この対応を確定事項として扱わない。
- GitHub 側ではラベル `requirement:mandatory`（説明: Issues related to this must be solved.）と `requirement:optional`（説明: Extra attention is needed）が定義されている。調査時点の一覧取得では、`requirement:mandatory` は #6、#8、#9、#14、#19 の 5 件に付き、`requirement:optional` の付きは確認できなかった。
- ラベルの付け方は一様ではない。例えば親の #8 には `requirement:mandatory` が付くが、#29 や #4 にはラベルが無く、リポジトリ全体のマイルストーンも `state=all` の照会では 0 件である。したがって現状の追跡は、ラベルだけで完結せず、親子関係とタイトル接頭辞（`[M-1.5]` 等）を組み合わせて行う。
- `docs/requirements/issues.md` の `ISS-01` 等はアプリケーション側の課題番号であり、GitHub Issue 番号とは別物である。混同しないこと。

## ステータス運用の方針（ポリシーから確認）

GitHub Projects のボード列は未確認のため、ステータスの正本は GitHub Issues の状態（OPEN / CLOSED）と親子関係とする。`.agents/workflows/issue-driven.md` と各ポリシーでは次を定めている。

1. 親 Issue の要件、完了条件（Acceptance Criteria）、既存の子 Issue、依存関係を確認してから分解する。
2. 重複しない子 Issue を作成し、GitHub の親子関係で関連付ける。各子 Issue に目的、範囲、成果物、完了条件、依存先、担当ロール・使用候補、検証方法を記す。
3. GitHub Issue / Projects を正本として状態・担当・ブロッカー・成果物と検証根拠を追跡する。AI を GitHub の assignee に設定できない場合は、本文に担当ロールと使用候補を明記する。なお #29、#8、#4 はアサイニーが無いことに加え、確認した本文にも担当ロールの指定は確認できなかった（#4 と #8 の本文は空。#29 本文の「共同著者」表記は担当ロールの指定とは扱わない）。したがって、これらの Issue がこの明記の運用に適合するとは言えない。
4. 原則は 1 Issue = 1 Branch = 1 Pull Request。ブランチ名は `<type>/<issue-number>-<short-description>`。Orchestrator がタスクごとに専用ブランチと worktree を用意し、読み取り専用タスクでも変更が無ければ空の PR は作らず結果を Issue で追跡する。
5. すべての子 Issue が親 Issue の完了条件を満たすことを確認してから親の完了を判断する。未確認の進捗を推測で埋めない。`.agents/context/current-state.md` は時点付きの補助情報であり、状態は GitHub Issues / Projects で再確認するよう定めている。
6. スコープ・優先順位・アーキテクチャの大きな変更、Merge と Deploy の最終実行、許可されていないアクセス権限・認証・外部サービス変更には人間の承認が必要である（`.agents/policies/human-approval.md`）。

## 未確認: GitHub Projects の関連付けとブロッカー

プロジェクト一覧は現在の認証では取得できなかった。

```text
$ gh project list --owner WNYG0317
error: your authentication token is missing required scopes [read:project]
To request it, run:  gh auth refresh -s read:project
（終了コード 1）
```

- `--owner matsuolab` でも同じ不足スコープエラーになった。
- GraphQL でリポジトリの `projectsV2` フィールドを照会しても `INSUFFICIENT_SCOPES` となり、必要なスコープは `read:project`、現在のトークンのスコープは `gist`、`read:org`、`repo`、`workflow` であることが返った。トークンの値自体は記録しない。
- 旧式のプロジェクトを取得する REST エンドポイント `repos/{owner}/{repo}/projects` への照会は 404 だった。これはそのエンドポイントの結果に過ぎず、Projects v2 の有無を証明しない。
- 参考として、現在トークンで取得できた範囲では、#4、#8、#25、#29、#31、#35 の `projectItems` はいずれも空配列だった。ただしプロジェクト一覧自体が取得できないため、この結果だけから「プロジェクトは存在しない」「どの Issue もプロジェクトに属していない」とは結論付けない。

あわせて、`.agents/context/current-state.md` の「GitHub Project: Not verified」「Active Epic: Not verified」は、ローカル文書側でもプロジェクトが未確認であることと一致する。

### 権限の取り扱い

`read:project` スコープの付与は認証設定の変更に当たるため、本調査では行っていない。付与するかどうか、どのアカウントで読み取りを行うかは、セキュリティ方針に従い人間の判断（および実行環境の権限）で決める。付与後にプロジェクトの作成や連携設定を行う場合は、別途承認された作業として扱い、本書の未確認項目を埋めるために必要な範囲に限定する。

## 未確認項目と次の確認手順

`read:project` を持つ読み取り専用トークンが承認され利用可能になったら、次を順に確認し、本書を更新すること。現時点ではいずれも未確認である。

- ユーザー `WNYG0317`、組織 `matsuolab`、このリポジトリに紐付く Projects v2 が存在するか。存在する場合は番号・タイトル・URL。
- ボードのフィールドとステータス選択肢（未確認のため、本書では列名を定めない）。
- #29 を含む Epic / M-1 系 Issue がプロジェクトのアイテムであるかどうか（`projectItems` と一覧の両方で確認する）。
- リポジトリ連携による自動追加などの設定があるかどうか。
- プロジェクトを編集できる担当者と、運用上の権限の範囲（Markdown の権限表自体は技術的な権限制御ではない。`.agents/roles/README.md` も同様に注意している）。

プロジェクト自体を作成する場合は、人間の承認を得てから行う。本書はプロジェクトの存在を前提にしたり、存在しないプロジェクトの URL や番号を記載したりしない。

## 再現可能なコマンド

以下のコマンドはすべて読み取り専用である。PowerShell での実行例を示す。認証の詳細やトークンの値は出力・記録しない。

```powershell
# 作業場所とブランチの確認（変更を上書きしない）
git branch --show-current
git status --short --branch

# gh のバージョンと認証スコープの確認（トークン値は表示しない）
gh --version
gh auth status

# リポジトリの関連付け
gh repo view WNYG0317/lecture_slack_inspection `
  --json nameWithOwner,url,isPrivate,visibility,defaultBranchRef,parent,forkCount

# Issue #29 と親子関係
gh issue view 29 --repo WNYG0317/lecture_slack_inspection `
  --json number,title,state,url,labels,assignees,parent,subIssues
gh issue view 8 --repo WNYG0317/lecture_slack_inspection `
  --json number,title,state,url,labels,assignees,parent,subIssues
gh issue view 4 --repo WNYG0317/lecture_slack_inspection `
  --json number,title,state,url,labels,assignees,parent,subIssues

# プロジェクトのアイテム（取得できた範囲。空でも存在の否定にはならない）
gh issue view 29 --repo WNYG0317/lecture_slack_inspection `
  --json number,projectItems

# 要件ラベルとマイルストーン（既定は open のみのため、state=all とページングを指定）
gh label list --repo WNYG0317/lecture_slack_inspection --limit 100
gh api 'repos/WNYG0317/lecture_slack_inspection/milestones?state=all&per_page=100' --paginate --jq '[.[].number]'

# GitHub Projects の一覧（調査時点では read:project 不足で失敗する）
gh project list --owner WNYG0317
```

`gh project list` が上記ブロッカーエラーになる場合、その旨と取得できなかった範囲を記録し、失敗したコマンドを権限のないまま繰り返さない。スコープの付与は上記のとおり別途承認を得る。

## 関連資料

- 対象 Issue: #29（親 #8、Epic #4）
- `AGENTS.md`（プロジェクト管理と Agent Guidance）
- `.agents/context/project.md` / `.agents/context/current-state.md`（文脈と時点付き状態。状態の正本は GitHub）
- `.agents/policies/git.md` / `security.md` / `human-approval.md`
- `.agents/workflows/issue-driven.md`、`.agents/roles/README.md`
- `docs/multi-agent-setup.md`（worktree と Issue の運用）
