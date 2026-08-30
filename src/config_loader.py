"""
config_loader.py
================
Single source of truth for all constants.

"""

from __future__ import annotations

import os

from dotenv import load_dotenv

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")


def _resolve_config_path() -> Path:
    """
    Resolve the active config file path.

    ORGFORGE_CONFIG_PATH, when set, takes precedence (relative paths are
    resolved against the process CWD — e.g. /app inside the container).
    Absent that, the stock config/config.yaml is used, unchanged.
    """
    override = os.environ.get("ORGFORGE_CONFIG_PATH")
    if override:
        return Path(override)
    return PROJECT_ROOT / "config" / "config.yaml"


CONFIG_PATH = _resolve_config_path()
EXPORT_DIR = PROJECT_ROOT / "export"

EXPORT_DIR.mkdir(parents=True, exist_ok=True)


with open(CONFIG_PATH, "r") as _f:
    _data = yaml.safe_load(_f)

if _data is None:
    raise ValueError("Config file is empty")

CONFIG: Dict[str, Any] = _data


COMPANY_NAME = CONFIG["simulation"]["company_name"]
COMPANY_DOMAIN = CONFIG["simulation"]["domain"]
COMPANY_DESCRIPTION = CONFIG["simulation"]["company_description"]
INDUSTRY = CONFIG["simulation"].get("industry", "technology")
BASE = CONFIG["simulation"].get("output_dir", str(EXPORT_DIR))
ORG_CHART = CONFIG["org_chart"]
LEADS = CONFIG["leads"]
PERSONAS = CONFIG["personas"]
DEFAULT_PERSONA = CONFIG["default_persona"]
LEGACY = CONFIG["legacy_system"]
PRODUCT_PAGE = CONFIG.get("product_page", "Product Launch")

DEPARTED_EMPLOYEES: Dict[str, Dict] = {
    gap["name"]: {
        "left": gap["left"],
        "role": gap["role"],
        "dept": gap["dept"],
        "knew_about": gap["knew_about"],
        "documented_pct": gap["documented_pct"],
    }
    for gap in CONFIG.get("knowledge_gaps", [])
}

ALL_NAMES = [name for dept in ORG_CHART.values() for name in dept]
LIVE_ORG_CHART = {dept: list(members) for dept, members in ORG_CHART.items()}
LIVE_PERSONAS = {k: dict(v) for k, v in PERSONAS.items()}

_PRESET_NAME = CONFIG.get("quality_preset", "local_gpu")
_PRESET = CONFIG["model_presets"][_PRESET_NAME]
_PROVIDER = _PRESET.get("provider", "ollama")

# ── EXPORT SURFACE ALLOWLIST ────────────────────────────────────
# When export_surfaces.allowlist is present, only the listed corpus
# surfaces may produce artifacts (e.g. ["jira", "slack", "confluence",
# "git"]). Absent the key, every surface stays enabled — stock config
# behavior is unchanged.
EXPORT_ALLOWLIST: Optional[List[str]] = CONFIG.get("export_surfaces", {}).get(
    "allowlist"
)


def export_allowed(surface: str) -> bool:
    return EXPORT_ALLOWLIST is None or surface in EXPORT_ALLOWLIST


def resolve_role(role_key: str) -> str:
    dept = CONFIG.get("roles", {}).get(role_key)
    if dept and dept in LEADS:
        return LEADS[dept]

    if dept and dept in CONFIG.get("org_chart", {}):
        members = CONFIG["org_chart"][dept]
        if members:
            return members[0]
    return next(iter(LEADS.values()))
