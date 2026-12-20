# ADR 0001: Python と Node の基準バージョン

状態: 提案（人間のレビュー待ち） / Issue #26 (M-1.2) / 2026-12-20

## 提案

ローカルと CI の基準を Python 3.12、Node.js 22 とする。`.python-version` と `.node-version` はメジャー・マイナーまたはメジャーの指定であり、パッチ版や依存関係の完全な固定ではない。手動 deploy のセットアップも同じバージョンに揃えるが、デプロイ操作や認証の仕組みは変更しない。

## 根拠と検証

- Lambda の Dockerfile は Python 3.12。Windows の Python 3.12.16 と固定されたルート依存関係で `pytest tests/ -q` は 170 passed。従来の 3.13 でも同件数が通ったが Lambda と揃える。
- infra は aws-cdk-lib 2.199.0、jsii 1.126.0、cloud-assembly-schema 41.2.0 を固定。以前の jsii 警告は Node 22 をサポート範囲に含め、Node 26 は未テストとした。[AWS の Node サポート方針](https://docs.aws.amazon.com/cdk/v2/guide/node-versions.html) と [前提条件](https://docs.aws.amazon.com/cdk/v2/guide/prerequisites.html) も Node 22 を対象とする。Node 20 の CDK サポート終了日は 2026-10-30。
- Windows で一時的に導入した Node 22.24.0 と CLI 2.1151.0、infra の Python 3.12.16 環境で synth 成功。CLI は `aws-cdk@2` の浮動指定であり、CLI とライブラリは独立してバージョンが進む。互換性は番号の一致ではなく [cloud assembly schema](https://github.com/aws/aws-cdk-cli/blob/main/COMPATIBILITY.md) に依存し、この組み合わせでの成功は将来の全 CLI 版の保証ではない。
- 過去の Windows / Node 26 の EINVAL は原因未確定。Node 22 成功はその環境での観測であり原因を証明しない。WSL Ubuntu に Node がないため Linux での比較は未実施。PR #48 の pytest CI は成功したが、cdk-synth CI は Node のバージョンファイルのパス解決で失敗した（run 50565455895）。パス修正後の CI は未確認。

## 影響と残課題

手動 deploy は次回から別ランタイムで動くため、実行前に人間が差分と CI を確認する。CLI 固定、infra の古い pytest 6.2.5、浮動依存の扱いは別途検討する。評価ワークフローと実サービスの動作、Docker ビルド、deploy は今回検証していない。詳細な環境と以前の実測は [セットアップ](../setup/local-development.md) を参照。

既存の手動 deploy ワークフローは GitHub Secrets の静的 AWS 認証情報と `--require-approval never` を使用し、ワークフロー内に承認ゲートは定義されていない。人間による確認は運用上の要件であり、このワークフロー自体が承認を技術的に強制するとは主張しない。認証情報や deploy の動作は今回変更していない。
