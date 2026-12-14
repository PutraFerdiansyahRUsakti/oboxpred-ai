import csv
import difflib
import json
from typing import Any

from src.data.config import CLEAN_MENU_CSV, PROJECT_ROOT

WEIGHTS_PATH = PROJECT_ROOT / "models" / "prep_time_model_weights.json"

MENU_ALIASES = {
    "nasgor telur": "Nasi Goreng Telur",
    "nasgor telor": "Nasi Goreng Telur",
    "nasgor ayam": "Nasi Goreng Ayam",
    "nasgor spesial": "Nasi Goreng Spesial",
    "nasgor hijau": "Nasi Goreng Hijau",
    "es teh": "Teh Manis/Tawar",
    "es teh manis": "Teh Manis/Tawar",
    "teh manis": "Teh Manis/Tawar",
    "tahu krispi": "Tahu Crispy",
    "jamur krispi": "Jamur Crispy",
    "kentang goreng": "French Fries",
    "ayam geprek": "Nasi Ayam Geprek",
    "katsu": "Nasi Chicken Katsu",
}

state: dict[str, Any] = {
    "weights": None,
    "menu_rows": [],
    "index_to_info": {},
    "id_to_name": {},
    "name_to_id": {},
    "menu_lookup": {},
    "menu_names": [],
}


def load_artifacts() -> None:
    if state["weights"] is not None and state["menu_rows"]:
        return

    if not WEIGHTS_PATH.exists():
        raise RuntimeError(f"File bobot model tidak ditemukan di {WEIGHTS_PATH}")
    if not CLEAN_MENU_CSV.exists():
        raise RuntimeError(f"File menu tidak ditemukan di {CLEAN_MENU_CSV}")

    with WEIGHTS_PATH.open("r", encoding="utf-8") as f:
        state["weights"] = json.load(f)

    menu_rows: list[dict[str, Any]] = []
    with CLEAN_MENU_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, raw in enumerate(reader):
            menu_index = int(raw["menu_index"]) if raw.get("menu_index") else idx
            menu_id = (raw.get("menu_id") or f"menu.{idx}").strip()
            nama_menu = str(raw.get("nama_menu", "")).strip()
            row = {
                "menu_index": menu_index,
                "menu_id": menu_id,
                "kategori": str(raw.get("kategori", "")).strip(),
                "nama_menu": nama_menu,
                "tipe_item": str(raw.get("tipe_item", "")).strip(),
                "stasiun": str(raw.get("stasiun", "")).strip(),
                "metode_masak": str(raw.get("metode_masak", "")).strip(),
                "waktu_persiapan": float(raw.get("waktu_persiapan") or 0),
                "kompleksitas": int(float(raw.get("kompleksitas") or 1)),
                "pre_prep": str(raw.get("pre_prep", "")).strip(),
            }
            menu_rows.append(row)

    state["menu_rows"] = menu_rows
    state["menu_names"] = [r["nama_menu"] for r in menu_rows]
    state["index_to_info"] = {
        r["menu_index"]: (r["menu_index"], r["menu_id"], r["nama_menu"])
        for r in menu_rows
    }
    state["id_to_name"] = {
        r["menu_id"].lower(): (r["menu_index"], r["menu_id"], r["nama_menu"])
        for r in menu_rows
    }
    state["name_to_id"] = {
        r["nama_menu"].lower(): (r["menu_index"], r["menu_id"], r["nama_menu"])
        for r in menu_rows
    }
    state["menu_lookup"] = {name.lower(): name for name in state["menu_names"]}


def ensure_loaded() -> None:
    if state["weights"] is None or not state["menu_rows"]:
        load_artifacts()


def resolve_menu(identifier: str | int) -> tuple[int, str, str] | None:
    ensure_loaded()
    if isinstance(identifier, int):
        return state["index_to_info"].get(identifier)

    key = str(identifier).lower().strip()
    if key.isdigit():
        return state["index_to_info"].get(int(key))
    if key in state["id_to_name"]:
        return state["id_to_name"][key]
    if key in state["name_to_id"]:
        return state["name_to_id"][key]
    if key in MENU_ALIASES and MENU_ALIASES[key].lower() in state["name_to_id"]:
        return state["name_to_id"][MENU_ALIASES[key].lower()]
    matches = difflib.get_close_matches(key, state["name_to_id"].keys(), n=1, cutoff=0.78)
    if matches:
        return state["name_to_id"][matches[0]]
    return None
