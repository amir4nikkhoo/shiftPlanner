from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from utils import day_name, default_mola, paid_minutes


DEFAULT_RULES = {
    "staff": [
        "SALIHA",
        "BIRGUL",
        "PARISA",
        "SABA",
        "MASUME",
        "DIBA",
        "NEGIN",
        "AYDA",
        "BARFIN",
        "MERT",
    ],
    "sections": [
        "DANISMA",
        "CINEMA_GISE",
        "CINEMA_BUFE",
        "JUPITER",
    ],
    "business_weekend_days": [
        "Cuma",
        "Cumartesi",
        "Pazar",
    ],
    "default_mola_minutes": 60,
    "mola_threshold_hours": 6,
}


RULES_PATH = Path(__file__).parent / "config" / "rules.json"


def load_rules(path: str | Path | None = None) -> dict[str, Any]:
    rules = dict(DEFAULT_RULES)

    selected_path = Path(path) if path else RULES_PATH

    if selected_path.exists():
        try:
            with open(selected_path, "r", encoding="utf-8") as file:
                loaded = json.load(file)

            if isinstance(loaded, dict):
                rules.update(loaded)

        except Exception:
            pass

    return rules


def _ensure_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()

        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                pass

    raise ValueError(f"Invalid date value: {value}")


def is_business_weekend(value, rules: dict | None = None) -> bool:
    rules = rules or load_rules()
    current_day = day_name(_ensure_date(value))

    weekend_days = rules.get(
        "business_weekend_days",
        rules.get("weekend_days", ["Cuma", "Cumartesi", "Pazar"]),
    )

    return current_day in set(weekend_days)


def _template(section_code: str, start_time: str, end_time: str, needed: int, rules: dict) -> dict:
    mola = default_mola(start_time, end_time, rules)

    return {
        "section_code": section_code,
        "start_time": start_time,
        "end_time": end_time,
        "needed": int(needed),
        "mola_minutes": mola,
        "paid_minutes": paid_minutes(start_time, end_time, mola),
    }


def ordered_templates(day, priority: str | None = None, rules: dict | None = None) -> list[dict]:
    rules = rules or load_rules()
    weekend = is_business_weekend(day, rules)

    if weekend:
        gise_start = "12:30"
        gise_end = "22:00"
        bufe_start = "12:30"
        bufe_end = "24:00"
    else:
        gise_start = "14:00"
        gise_end = "24:00"
        bufe_start = "14:00"
        bufe_end = "24:00"

    return [
        _template("DANISMA", "10:00", "21:00", 1, rules),
        _template("CINEMA_GISE", gise_start, gise_end, 1, rules),
        _template("CINEMA_BUFE", bufe_start, bufe_end, 1, rules),

        # Jupiter:
        # 10:00-14:00 حداقل 1 نفر
        # 14:00-21:00 حداقل 2 نفر
        _template("JUPITER", "10:00", "21:00", 1, rules),
        _template("JUPITER", "14:00", "21:00", 2, rules),
    ]


def daily_templates(day, priority: str | None = None, rules: dict | None = None) -> list[dict]:
    return ordered_templates(day, priority, rules)


def get_ordered_templates(day, priority: str | None = None, rules: dict | None = None) -> list[dict]:
    return ordered_templates(day, priority, rules)