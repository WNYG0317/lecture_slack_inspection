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
    """All application image functions are present, regardless of CDK custom-resource Lambdas."""
    template = _make_template()
    expected = {
        "app_inspect.handler.lambda_handler", "app_inspect.history_handler.lambda_handler",
        "app_alert.handler.lambda_handler", "app_oauth.handler.lambda_handler",
        "app_remind.handler.lambda_handler", "app_batch.handler.lambda_handler",
        "app_admin.handler.lambda_handler",
    }
    functions = template.find_resources("AWS::Lambda::Function")
    commands = [r["Properties"]["ImageConfig"]["Command"][0] for r in functions.values()
                if r["Properties"].get("PackageType") == "Image"]
    assert len(commands) == len(expected)
    assert set(commands) == expected


def test_lambda_a_environment_variables():
    """Lambda A (app_inspect) の環境変数にSSMパラメータ名が設定されていることを確認"""
    template = _make_template()
    template.has_resource_properties("AWS::Lambda::Function", {
        "PackageType": "Image",
        "ImageConfig": {"Command": ["app_inspect.handler.lambda_handler"]},
        "Environment": {
            "Variables": assertions.Match.object_like({
                "SLACK_INSTALLATION_PARAM_PREFIX": {"Ref": "SlackInstallationParamPrefix"},
                "SLACK_SIGNING_SECRET_PARAM_NAME": {"Ref": "SlackSigningSecretParamName"},
                "OPENAI_API_KEY_PARAM_NAME": {"Ref": "OpenAIApiKeyParamName"},
                "NOTION_API_KEY_PARAM_NAME": {"Ref": "NotionApiKeyParamName"},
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
    """Verify the named API and production stage without assuming implicit defaults."""
    template = _make_template()
    template.resource_count_is("AWS::ApiGateway::RestApi", 1)
    template.has_resource_properties("AWS::ApiGateway::RestApi", {"Name": "slack-bot-api"})
    template.has_resource_properties("AWS::ApiGateway::Stage", {"StageName": "prod"})
