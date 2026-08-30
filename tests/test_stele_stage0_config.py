"""
Narrow validation that config/stele_stage0.yaml parses and declares the
exact invariants the stage0 scenario requires. This test loads the YAML
directly with PyYAML — it does not import flow/normal_day and does not
touch Docker, Mongo, or any LLM.
"""

from pathlib import Path

import pytest
import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "stele_stage0.yaml"


@pytest.fixture(autouse=True)
def mock_config_and_db():
    """
    Shadow conftest's autouse fixture of the same name: that fixture patches
    yaml.safe_load/builtins.open globally so unit tests never touch real
    files, but this module's entire point is to parse the real YAML file.
    """
    yield


def _load():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def test_config_parses_as_mapping():
    config = _load()
    assert isinstance(config, dict)


def test_max_days_is_eight():
    config = _load()
    assert config["simulation"]["max_days"] == 8


def test_org_chart_is_exact_seven_person_org():
    config = _load()
    assert config["org_chart"] == {
        "Engineering_Backend": ["Avery", "Blake", "Casey", "Devon"],
        "QA_Support": ["Riley", "Sam", "Taylor"],
    }
    all_names = [n for members in config["org_chart"].values() for n in members]
    assert len(all_names) == 7
    assert len(set(all_names)) == 7


def test_leads_are_valid_department_members():
    config = _load()
    assert config["leads"] == {
        "Engineering_Backend": "Avery",
        "QA_Support": "Riley",
    }
    for dept, lead in config["leads"].items():
        assert lead in config["org_chart"][dept]


def test_roles_resolve_to_existing_departments():
    config = _load()
    depts = set(config["org_chart"].keys())
    assert set(config["leads"].keys()) == depts
    for role_key, dept in config["roles"].items():
        assert dept in depts, f"role '{role_key}' points at unknown dept '{dept}'"


def test_every_named_employee_has_a_persona():
    config = _load()
    all_names = [n for members in config["org_chart"].values() for n in members]
    for name in all_names:
        assert name in config["personas"], f"missing persona for {name}"
    assert "default_persona" in config


def test_devon_departs_on_day_three_with_attrition_off():
    config = _load()
    departures = config["org_lifecycle"]["scheduled_departures"]
    assert len(departures) == 1
    devon = departures[0]
    assert devon["name"] == "Devon"
    assert devon["day"] == 3
    assert devon["reason"] == "voluntary"
    assert devon["dept"] == "Engineering_Backend"
    assert devon["knowledge_domains"] == ["auth-service", "deployment-rollback"]
    assert devon["documented_pct"] == 0.10
    assert config["org_lifecycle"]["enable_random_attrition"] is False


def test_crm_disabled():
    config = _load()
    assert config["crm"]["salesforce"]["enabled"] is False
    assert config["crm"]["zendesk"]["enabled"] is False
    assert "crm" not in config["export_surfaces"]["allowlist"]


def test_export_surface_allowlist_is_exact():
    config = _load()
    assert config["export_surfaces"]["allowlist"] == [
        "jira",
        "slack",
        "confluence",
        "git",
    ]


def test_incident_profiles_declare_all_four_conditions():
    config = _load()
    assert set(config["incident_profiles"].keys()) == {
        "healthy_control",
        "missing_knowledge",
        "stale_truth",
        "weak_resolution",
    }


def test_scheduled_incidents_match_days_to_profiles_exactly():
    config = _load()
    by_day = {inc["day"]: inc["profile"] for inc in config["scheduled_incidents"]}
    assert by_day == {
        2: "healthy_control",
        4: "missing_knowledge",
        6: "stale_truth",
        8: "weak_resolution",
    }
    scenario_ids = [inc["scenario_id"] for inc in config["scheduled_incidents"]]
    assert len(scenario_ids) == len(set(scenario_ids)) == 4
    for inc in config["scheduled_incidents"]:
        assert inc["profile"] in config["incident_profiles"]
