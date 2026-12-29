# AWS 開発環境のセットアップと検証

この手順は、指定済みの AWS IAM Identity Center (SSO) アカウントを AWS CLI と Boto3 から使うためのローカル開発ガイドです。対象リージョンは `ap-northeast-1`、想定する名前付きプロファイルは `lecture-practical-ai-engineering` です。講座・管理者から指定されたアカウントと permission set のみを選び、アカウント ID、認証情報、実データを Issue、PR、ログ、コマンド出力に貼らないでください。

> **この文書は AWS 構成を変更する手順や、モデル呼び出しの承認ではありません。** ここに示す AWS コマンドは、認証確認、モデル情報の一覧表示、IAM ポリシーシミュレーションに限ります。`bedrock-runtime` の実呼び出し、IAM 変更、CDK bootstrap/deploy は行わず、承認された後続作業で扱います。

## 前提と既知の結果

以下は `origin/main` の `9ca748d` と GitHub Issues の記録を 2026-12-29 に照合した結果です。AWS 操作はこの文書作成時に再実行していません。過去の確認結果を現在の認証・設定状態とみなさないでください。

| 項目 | 記録された結果 | まだ確認できていないこと |
|---|---|---|
| AWS CLI / SSO (`#61`) | AWS CLI 2.43.3 と名前付き SSO プロファイルを確認。SSO ログイン後、明示的に `ap-northeast-1` を指定した STS 確認に成功。 | プロファイルの既定リージョンは指定値と異なり、変更していない。GitHub Actions の認証主体との一致、現在の SSO セッション有効性は未確認。 |
| Python / Boto3 (`#62`) | Python 3.12.16 の隔離環境で Boto3 の import に成功。ルート `requirements.txt` は `boto3==1.42.48`、`botocore==1.42.49`。 | `lambda/requirements.txt` は Boto3 以外の推移依存を固定せず、調査時に解決された botocore は 1.42.97。Docker/Lambda 上の再現性は #75 で追跡中。import は AWS API 呼び出しを検証しない。 |
| Bedrock の一覧と権限シミュレーション (`#63`) | 2026-12-29 の記録では、東京リージョンのモデル一覧に `openai.gpt-6-luna`、推論プロファイル一覧に `global.openai.gpt-6-luna` が `ACTIVE` として表示された。開発用 SSO ロールのシミュレーションではモデル参照・推論関連アクションが許可、既存の投稿判定 Lambda とバッチ Lambda の実行ロールでは確認したアクションが暗黙的拒否。 | 一覧の表示・`ACTIVE`・シミュレーションは推論成功を証明しない。正式な Bedrock モデル/プロファイル選定、利用条件、実呼び出し、Lambda 実行時 IAM は未確認。 |
| 認証情報の取り扱い (`#64`, `#66`) | 現行ツリーの限定調査では `.gitignore` が一部のローカルファイルを除外し、OAuth 応答をログに渡す懸念は #66 で追跡中。 | 実際の漏えいは確認されていない。Git 履歴、CloudWatch 等の実ログ、バッチ入力ログ、GAS アクセスキーのライフサイクル、全 GitHub 設定スコープは未検証。ignore ルールや CDK の除外だけで安全性を保証しない。 |

現在の `violation_detector.py` は OpenAI API を利用しており、コードに Bedrock Runtime のモデル呼び出しはありません。OpenAI のモデル名を Bedrock のモデル ID と同一視しないでください。Bedrock 移行とモデル選定は別途承認された作業で決定します。

## AWS CLI と SSO プロファイル (Windows PowerShell)

AWS CLI v2 が利用可能であることと、プロファイル名を確認します。`aws configure list-profiles` はプロファイル名を表示します。認証情報の一覧や値を表示するコマンドは使いません。

```powershell
aws --version
aws configure list-profiles
```

既存の `lecture-practical-ai-engineering` プロファイルがあれば、再作成せずに使います。存在しない場合に限り、管理者から案内された SSO Start URL、Identity Center の SSO Region、指定アカウントと permission set を使って対話的に設定します。`SSO region` は Identity Center のリージョンであり、AWS リソースの対象リージョン `ap-northeast-1` とは別です。ウィザードの `Default client Region` には `ap-northeast-1` を入力します。対話ウィザードがローカルの AWS CLI 設定ファイルを更新するため、既存設定を上書きしないでください。

```powershell
aws configure sso --profile lecture-practical-ai-engineering
```

ブラウザーで組織の SSO にサインインし、指定プロファイルでセッションを開始します。期限切れや無効な SSO セッションでは再度ログインしてください。ローカルの既定リージョン設定は変更せず、AWS 操作ではプロファイルとリージョンを明示します。

```powershell
aws sso login --profile lecture-practical-ai-engineering
```

環境変数の AWS キーが設定されていると、プロファイル認証より優先されることがあります。値を列挙・表示せず、有無だけ確認します。設定済みなら、値を表示しない方法で管理者と出所を確認するか、不要な認証情報を持たない PowerShell セッションで続けてください。

```powershell
$awsCredentialVariables = @(
    'AWS_ACCESS_KEY_ID',
    'AWS_SECRET_ACCESS_KEY',
    'AWS_SESSION_TOKEN'
)
$hasCredentialEnvironment = @(
    $awsCredentialVariables | Where-Object {
        [Environment]::GetEnvironmentVariable($_, 'Process')
    }
).Count -gt 0
if ($hasCredentialEnvironment) {
    throw 'AWS credential environment variables are set; use a clean session or resolve their source without displaying their values.'
}
```

### STS 認証と対象アカウントの照合

`GetCallerIdentity` は認証の確認に使えますが、通常の出力にはアカウント ID と ARN が含まれます。次の PowerShell 例は ID だけを一時変数に受け、信頼できる管理者の案内と一致するか比較します。`Read-Host` の入力は画面に表示されるため、個人の非共有端末・非共有コンソールでのみ実行し、画面共有・録画中には実行しないでください。ID や ARN をログ、Issue、PR、チャットへコピーしないでください。期待する ID を知らない場合は照合を省略して成功扱いにせず、管理者に確認してください。

```powershell
$profile = 'lecture-practical-ai-engineering'
$region = 'ap-northeast-1'
try {
    $expectedAccountId = Read-Host 'Expected AWS account ID from the trusted course/admin source'
    $actualAccountId = aws sts get-caller-identity `
        --query Account `
        --output text `
        --profile $profile `
        --region $region `
        --no-cli-pager
    if ($LASTEXITCODE -ne 0) {
        throw 'STS authentication failed; check the SSO session, profile, region, and connectivity.'
    }
    if ($actualAccountId -ne $expectedAccountId) {
        throw 'AWS account verification failed; the account identifier was not printed.'
    }
    'STS authentication and expected account verified.'
}
finally {
    Remove-Variable actualAccountId, expectedAccountId -ErrorAction SilentlyContinue
}
```

認証成功だけでは、Bedrock 権限や目的の AWS アカウントであることを証明しません。照合に失敗したら停止し、別アカウントで続けたり、プロファイル設定を変更したりせず、指定元を確認してください。

## Python 3.12 / Boto3

リポジトリルートの既存手順に従い、Python 3.12 の仮想環境へ依存関係をインストールします。`uv venv` は既存の `.venv` を置き換える場合があるため、先に存在を確認します。既存の venv は Python 3.12 であることを検証して再利用し、異なる Python・壊れた環境・不明な内容なら停止して管理者または環境所有者に確認します。既存環境の削除・再作成はこの手順では行いません。`uv pip install` は venv 内の依存関係を変更するため、共有環境ではなく作業者が管理する開発用 venv で実行してください。AWS キーをソースコードや環境ファイルに設定せず、Boto3 に SSO プロファイルを指定します。

```powershell
$venvPath = '.venv'
$venvPython = Join-Path $venvPath 'Scripts\python.exe'
if (Test-Path $venvPath) {
    if (-not (Test-Path $venvPython)) {
        throw 'An existing .venv directory is present but is not a recognizable Windows Python venv; do not overwrite it.'
    }
    $venvVersion = & $venvPython --version
    if ($LASTEXITCODE -ne 0 -or $venvVersion -notmatch '^Python 3\.12(?:\.|$)') {
        throw 'The existing .venv is not a working Python 3.12 environment; do not overwrite it.'
    }
} else {
    uv venv --python 3.12 $venvPath
    if ($LASTEXITCODE -ne 0) {
        throw 'uv could not create the Python 3.12 venv.'
    }
}
uv pip install --python $venvPython -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw 'Dependency installation failed; inspect the venv before retrying.'
}
& $venvPython -c "import boto3, botocore; print(f'boto3={boto3.__version__} botocore={botocore.__version__}')"
if ($LASTEXITCODE -ne 0) {
    throw 'Boto3 import check failed.'
}
& $venvPython -c "import boto3; s=boto3.Session(profile_name='lecture-practical-ai-engineering', region_name='ap-northeast-1'); print(f'region={s.region_name}')"
if ($LASTEXITCODE -ne 0) {
    throw 'Boto3 session configuration check failed.'
}
```

この import / セッション確認はモデル推論や Bedrock API 呼び出しではありません。環境変数の認証情報が設定されている場合は Boto3 の認証プロバイダー選択に影響するため、上記の有無チェックを先に行います。Lambda 用依存関係はルートの開発依存関係と推移依存の固定状況が異なります。Lambda コンテナでの再現性は #75 の結果を参照してください。

## Bedrock の読み取り専用確認

以下は指定プロファイル・リージョンで Bedrock の**管理 API**からモデルと推論プロファイルの一覧を読むコマンドです。リソースを変更せず、`bedrock-runtime` の推論 API も呼び出しません。

```powershell
aws bedrock list-foundation-models --by-inference-type ON_DEMAND --profile $profile --region $region --query "modelSummaries[].{ModelId:modelId,Provider:providerName,Name:modelName}" --output table --no-cli-pager
aws bedrock list-inference-profiles --profile $profile --region $region --query "inferenceProfileSummaries[].{ProfileId:inferenceProfileId,Status:status}" --output table --no-cli-pager
```

一覧への掲載は、特定の主体が特定のモデル/プロファイルを使って推論できることの証明ではありません。表示されない場合も、アカウントの設定・リージョン・API 権限を確認し、結果だけからモデルの非対応を結論づけないでください。グローバル推論プロファイルは処理先リージョンや講座の規則も別途確認が必要です。

管理者が対象 IAM ロール ARN と評価対象リソース ARN を提供でき、シミュレーション権限がある場合は、IAM シミュレーターで関連アクションのポリシー評価を確認できます。以下の例は一覧取得の権限と、個別のモデル/プロファイル ARN に対する推論関連権限を分けて確認します。`Read-Host` の ARN 入力は画面に表示され、その後 CLI の引数としてローカルプロセスに渡されます。個人の非共有端末・非共有コンソールでのみ実行し、画面共有・録画中や共有ホストでは使わないでください。ARN やシミュレーション出力をログ、Issue、PR、チャットへコピーしないでください。ARN を知らない場合は推測せず管理者に依頼します。

```powershell
$roleArn = Read-Host 'IAM role ARN provided by the AWS administrator'
try {
    aws iam simulate-principal-policy `
        --policy-source-arn $roleArn `
        --action-names bedrock:ListFoundationModels bedrock:ListInferenceProfiles `
        --resource-arns '*' `
        --profile $profile `
        --region $region `
        --query "EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}" `
        --output table `
        --no-cli-pager
    if ($LASTEXITCODE -ne 0) {
        throw 'The IAM policy simulation failed; check simulator permissions and inputs with the administrator.'
    }
    $resourceArn = Read-Host 'Model or inference profile ARN provided by the AWS administrator'
    aws iam simulate-principal-policy `
        --policy-source-arn $roleArn `
        --action-names bedrock:GetInferenceProfile bedrock:InvokeModel bedrock:InvokeModelWithResponseStream `
        --resource-arns $resourceArn `
        --profile $profile `
        --region $region `
        --query "EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}" `
        --output table `
        --no-cli-pager
    if ($LASTEXITCODE -ne 0) {
        throw 'The IAM policy simulation failed; check simulator permissions and inputs with the administrator.'
    }
}
finally {
    Remove-Variable roleArn, resourceArn -ErrorAction SilentlyContinue
}
```

このシミュレーションは IAM ポリシーの評価であり、API 実行ではありません。実際のリクエスト条件、モデル/プロファイルの要件、Organizations SCP、権限境界、セッション条件などと結果が異なる場合があります。クロスリージョン推論プロファイルでは、プロファイル ARN だけでなく関連するモデル ARN と条件も管理者と確認してください。`allowed` でも実呼び出し成功を保証しません。`implicitDeny` / `explicitDeny` は権限を自分で追加せず、管理者に結果を共有してください。実行時 Lambda ロールの権限は開発者の SSO ロールと別に評価します。

## GitHub Actions のデプロイ認証

ローカルの SSO プロファイルと GitHub Actions の認証情報は別物です。現在の `Manual Deploy (CD)` (`.github/workflows/deploy.yml`) は、同じ AWS セッションから得た次の 3 つの GitHub Actions Secrets を `configure-aws-credentials` に渡し、`ap-northeast-1` で CDK deploy を実行します。

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_SESSION_TOKEN`

SSO から発行した一時認証情報は期限切れになります。自動更新は行われないため、期限が切れたら権限を持つ担当者が新しい同一セッションの 3 値すべてで Secrets を更新し、デプロイ前に認証専用ワークフローで再確認します。値を Issue、PR、チャット、コマンド履歴、ログへ貼り付けないでください。GitHub の Secrets は内容を再表示できないため、値を読み取って有効性を検査する手順はありません。OIDC への変更や AWS/GitHub 設定変更はこのタスクの範囲外です。

`.github/workflows/aws-auth-check.yml` の **AWS Authentication Check** は STS 認証のみを行い、CDK deploy や AWS リソース書き込みはしません。任意の `EXPECTED_AWS_ACCOUNT_ID` Secret が設定されている場合に限り、STS が返すアカウントとの一致も検査します。Secret が無い場合は認証成功だけで、期待アカウントの照合は未実施です。認証確認には `Manual Deploy (CD)` を使わないでください。認証専用ワークフローの過去の実行成功は、現在の Secrets がまだ有効であることや、定期実行が現在も成功していることを保証しません。#76 には手動確認の成功、#78 には定期実行の実結果が未確認である旨が記録されています。

`Manual Deploy (CD)` 自体は `EXPECTED_AWS_ACCOUNT_ID` を照合しません。また、CDK コマンドは `--require-approval never` を指定しています。GitHub や組織側の保護設定はこの文書作成時に確認していないため、ワークフロー定義だけから deploy の承認ゲートや安全性を推定しないでください。

## 秘密情報、Git、Docker の注意

- ルート `.gitignore` は `.env` など一部を除外しますが、AWS 認証情報ファイルや鍵ファイル全般を保護する規則ではありません。`.gitignore` は、既に追跡されたファイルや Docker build context に対する安全境界でもありません。AWS の設定・SSO キャッシュをリポジトリへコピーしないでください。
- CDK は `lambda/` を Docker build context とし、各 Lambda 用のアプリディレクトリを `exclude` します。確認時点で `.dockerignore` はありません。この除外は任意の認証ファイルが context に置かれた場合の除外を保証しません。認証ファイル、秘密値、実投稿やログを build context に置かないでください。
- コミット前には差分と追跡対象を確認し、秘密値を出力しない方法で不要ファイルが含まれないことを確認します。`git status --short` や `git diff --check` は機密情報の完全な検査ではありません。疑わしい値を見つけても再掲せず作業を止め、管理者へ報告してください。
- #64 は Git 履歴・実ログ・全 Actions 設定スコープ等が未検証です。#66 は OAuth 異常時の応答内容をログに含めない修正とテストを追跡中です。これらの未完了事項から、漏えいの有無やリポジトリ全体の安全性を断定しません。

## トラブルシューティングと検証境界

| 症状 | 安全な対応 |
|---|---|
| `aws sso login` が失敗または期限切れ | 指定プロファイル名と管理者の案内を確認し、`aws sso login --profile lecture-practical-ai-engineering` を再実行。キーを環境変数へコピーしない。 |
| STS の対象アカウントが一致しない | 直ちに停止し、出力された ID/ARN を共有せず、指定アカウントと permission set を管理者へ確認。 |
| Bedrock の list が `AccessDenied` | 一覧取得に必要な権限を管理者へ確認。権限を付与したり、強い権限へ切り替えたりしない。 |
| IAM シミュレーションが拒否される | シミュレーション自体に必要な IAM 権限や対象 ARN を管理者へ確認。結果は実リクエストの最終判定ではない。 |
| 一覧やシミュレーションは成功するが推論可否が不明 | これは想定された境界です。モデル選定、利用条件、実行主体の権限を確認し、承認済みの実呼び出しタスク (#13 等) まで推論しない。 |
| Python import で `NoRegionError` | Boto3 のセッション/client に `region_name='ap-northeast-1'` を明示。依存関係だけの import 成功は実 API の検証ではない。 |

## 関連資料

- [ローカル開発環境](local-development.md) — Python 3.12 仮想環境とテスト
- [AWS 構成・復旧手順メモ](../aws_architecture.md) — CDK/SSM の補助資料。現状の正本は [`infra/stacks/infra_stack.py`](../../infra/stacks/infra_stack.py) と Actions workflow です。bootstrap・SSM 書き込み・deploy の例はこの認証確認手順では実行しない
- [AWS CLI IAM Identity Center (SSO) 設定](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)
- [AWS CLI profile / config ファイル](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html)
- [Boto3 の認証情報プロバイダー](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html)
- [Bedrock IAM とアクセス制御](https://docs.aws.amazon.com/bedrock/latest/userguide/security-iam.html)
- [Bedrock 推論の前提条件](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-prereq.html)
- [Bedrock のモデルと推論プロファイル一覧](https://docs.aws.amazon.com/bedrock/latest/userguide/models-get-info.html)
- [IAM ポリシーシミュレーターの制約](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
