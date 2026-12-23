"""Shared helpers for the tests: load scripts by path (they are not packages)."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_json(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8-sig"))


def approved_real_profile():
    """A profile that satisfies every rule to be `approved` (for tests only)."""
    profile = read_json("profiles/valle-ejemplo/profile.json")
    profile["fictitious"] = False
    profile["status"] = "approved"
    profile["consent"] = {"statement": "Acta de la reunión comunal que autoriza publicar este perfil.",
                          "scope": "Lecciones publicadas en abierto.",
                          "expires": "2029-12-31", "withdrawn": ""}
    profile["sources"] = [{"type": "workshop", "description": "Taller con docentes y la comunidad."}]
    profile["review"] = [
        {"role": "teacher", "date": "2026-03-01", "decision": "approved"},
        {"role": "community_member", "date": "2026-03-02", "decision": "approved"},
    ]
    return profile
