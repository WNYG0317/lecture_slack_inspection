from pathlib import Path


def test_manual_deploy_passes_explicit_validated_opt_in():
    workflow = (Path(__file__).resolve().parents[2] / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
    assert "NOTION_HISTORY_ENABLED: ${{ vars.NOTION_HISTORY_ENABLED || 'false' }}" in workflow
    assert '"$NOTION_HISTORY_ENABLED" != "true" && "$NOTION_HISTORY_ENABLED" != "false"' in workflow
    assert '--parameters NotionHistoryEnabled="$NOTION_HISTORY_ENABLED"' in workflow
