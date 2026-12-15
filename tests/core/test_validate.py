from pathlib import Path

import yaml

from mcu_errata_mcp.core.schema import check_schemas
from mcu_errata_mcp.core.validate import main

ROOT = Path(__file__).resolve().parents[2]
REPO_DATA = ROOT / "data"
FIXTURE_DATA = ROOT / "tests" / "fixtures" / "data"


def test_schemas_are_valid():
    assert check_schemas() == []


def test_repository_data_is_valid(capsys):
    assert main([str(REPO_DATA)]) == 0


def test_fixtures_are_valid(capsys):
    assert main([str(FIXTURE_DATA)]) == 0
    assert "3 errata record(s), 1 revision map(s) OK" in capsys.readouterr().out


def test_problem_exits_1_with_github_annotation(data_copy, capsys):
    path = data_copy / "acme/widget/errata-fake-es0001.yaml"
    doc = yaml.safe_load(path.read_text())
    doc["records"][0]["detectability"] = "maybe"
    path.write_text(yaml.safe_dump(doc, sort_keys=False))

    assert main([str(data_copy), "--format", "github"]) == 1
    out = capsys.readouterr()
    assert "::error file=" in out.out
    assert "/records/0/detectability" in out.err


def test_misplaced_file_is_reported(data_copy, capsys):
    (data_copy / "acme" / "stray.yaml").write_text("kind: errata\n")
    assert main([str(data_copy)]) == 1
    assert "must sit at <vendor>/<family>/<file>.yaml" in capsys.readouterr().err


def test_yml_extension_is_reported(data_copy, capsys):
    (data_copy / "acme/widget/extra.yml").write_text("kind: errata\n")
    assert main([str(data_copy)]) == 1
    assert "use the .yaml extension" in capsys.readouterr().err


def test_missing_directory_is_usage_error(tmp_path, capsys):
    try:
        main([str(tmp_path / "nope")])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("expected a usage error")
