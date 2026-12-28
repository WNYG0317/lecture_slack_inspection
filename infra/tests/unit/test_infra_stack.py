import re
import json

import aws_cdk as core
import aws_cdk.assertions as assertions

from stacks.infra_stack import InfraStack


def _make_template() -> assertions.Template:
    """共通のスタックテンプレートを生成するヘルパー"""
    app = core.App()
    stack = InfraStack(app, "infra")
    return assertions.Template.from_stack(stack)


def test_lambda_functions_created():
    """Lambda関数が2つ（DockerImage形式）作成されていることを確認"""
    template = _make_template()
    template.resource_count_is("AWS::Lambda::Function", 2)
    template.has_resource_properties("AWS::Lambda::Function", {
        "PackageType": "Image",
        "ImageConfig": {
            "Command": ["app_inspect.handler.lambda_handler"]
        },
    })
    template.has_resource_properties("AWS::Lambda::Function", {
        "PackageType": "Image",
        "ImageConfig": {
            "Command": ["app_alert.handler.lambda_handler"]
        },
    })


def test_lambda_a_environment_variables():
    """Lambda A (app_inspect) の環境変数にSSMパラメータ名が設定されていることを確認"""
    template = _make_template()
    template.has_resource_properties("AWS::Lambda::Function", {
        "PackageType": "Image",
        "ImageConfig": {"Command": ["app_inspect.handler.lambda_handler"]},
        "Environment": {
            "Variables": assertions.Match.object_like({
                "SLACK_BOT_TOKEN_PARAM_NAME": "/slack/bot/token",
                "SLACK_SIGNING_SECRET_PARAM_NAME": "/slack/signing/secret",
                "OPENAI_API_KEY_PARAM_NAME": "/openai/api/key",
                "NOTION_API_KEY_PARAM_NAME": "/notion/api/key",
            })
        },
    })


def test_optional_history_database_parameter():
    template = _make_template()
    template.has_parameter("NotionAllRecordDbId", {
        "Type": "String", "Default": "", "NoEcho": True,
        "AllowedPattern": assertions.Match.any_value(),
    })
    pattern = template.to_json()["Parameters"]["NotionAllRecordDbId"]["AllowedPattern"]
    for value in ("", "0123456789abcdef0123456789abcdef", "01234567-89ab-cdef-0123-456789abcdef"):
        assert re.fullmatch(pattern, value)
    for value in (" ", "invalid", "01234567-89ab-cdef-0123-456789abcdeg"):
        assert not re.fullmatch(pattern, value)
    template.has_resource_properties("AWS::Lambda::Function", {
        "ImageConfig": {"Command": ["app_inspect.handler.lambda_handler"]},
        "Environment": {"Variables": assertions.Match.object_like({
            "NOTION_ALL_RECORD_DB_ID": {"Ref": "NotionAllRecordDbId"},
            "NOTION_DB_ID": {"Ref": "NotionDbId"},
        })},
    })


def test_history_opt_in_parameter_defaults_off_and_is_inspect_only():
    template = _make_template()
    template.has_parameter("NotionHistoryEnabled", {
        "Type": "String", "Default": "false", "AllowedValues": ["false", "true"],
    })
    resources = template.find_resources("AWS::Lambda::Function")
    inspect_count = 0
    writer_count = 0
    for resource in resources.values():
        props = resource["Properties"]
        variables = props.get("Environment", {}).get("Variables", {})
        command = props.get("ImageConfig", {}).get("Command", [])
        if command == ["app_inspect.handler.lambda_handler"]:
            inspect_count += 1
            assert variables["NOTION_HISTORY_ENABLED"] == {"Ref": "NotionHistoryEnabled"}
        else:
            assert "NOTION_HISTORY_ENABLED" not in variables
        if command == ["app_inspect.history_handler.lambda_handler"]:
            writer_count += 1
            assert variables["NOTION_ALL_RECORD_DB_ID"] == {"Ref": "NotionAllRecordDbId"}
            assert variables["NOTION_API_KEY_PARAM_NAME"] == {"Ref": "NotionApiKeyParamName"}
    assert inspect_count == 1
    assert writer_count == 1
    template.has_resource_properties("AWS::IAM::Policy", {
        "PolicyDocument": {"Statement": assertions.Match.array_with([
            assertions.Match.object_like({"Action": "lambda:InvokeFunction", "Effect": "Allow"}),
        ])},
    })
    statements = [statement for policy in template.find_resources("AWS::IAM::Policy").values()
                  for statement in policy["Properties"]["PolicyDocument"]["Statement"]]
    invoke = [s for s in statements if "lambda:InvokeFunction" in
              ([s["Action"]] if isinstance(s["Action"], str) else s["Action"])]
    assert invoke
    for statement in invoke:
        assert statement["Resource"] != "*"
        assert "LambdaHistoryWriter" in json.dumps(statement["Resource"])


def test_apigw_created():
    """API Gatewayが正しい名前・エンドポイント設定で作成されていることを確認"""
    template = _make_template()
    # CDK RestApi のデフォルトエンドポイントタイプは EDGE
    template.has_resource_properties("AWS::ApiGateway::RestApi", {
        "Name": "slack-bot-api",
        "EndpointConfiguration": {
            "Types": ["EDGE"]
        }
    })
