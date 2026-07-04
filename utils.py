from __future__ import annotations

from datetime import date, datetime, time
from calendar import monthrange


STAFF = [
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
]


SECTION_ORDER = [
    "DANISMA",
    "CINEMA_GISE",
    "CINEMA_BUFE",
    "JUPITER",
]


SECTION_NAMES = {
    "DANISMA": "Danışma",
    "CINEMA_GISE": "Cinema Gişe",
    "CINEMA_BUFE": "Cinema Büfe",
    "JUPITER": "Jupiter",
}


TURKISH_DAYS = {
    0: "Pazartesi",
    1: "Salı",
    2: "Çarşamba",
    3: "Perşembe",
    4: "Cuma",
    5: "Cumartesi",
    6: "Pazar",
}


TURKISH_MONTHS = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}


WEEKEND_DAYS = {"Cuma", "Cumartesi", "Pazar"}


def ensure_date(value) -> date:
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


def date_label(value) -> str:
    d = ensure_date(value)
    return d.strftime("%d.%m.%Y")


def day_name(value) -> str:
    d = ensure_date(value)
    return TURKISH_DAYS[d.weekday()]


def month_name(month: int) -> str:
    return TURKISH_MONTHS.get(int(month), str(month))


def month_label(year: int, month: int) -> str:
    return f"{month_name(month)} {year}"


def month_dates(year: int, month: int) -> list[date]:
    last_day = monthrange(int(year), int(month))[1]
    return [date(int(year), int(month), day) for day in range(1, last_day + 1)]


def section_name(section_code: str) -> str:
    if section_code is None:
        return ""

    code = str(section_code).strip()
    return SECTION_NAMES.get(code, code)


def is_weekend_workday(value) -> bool:
    return day_name(value) in WEEKEND_DAYS


def normalize_time_text(value) -> str:
    if value is None:
        return ""

    if isinstance(value, time):
        return value.strftime("%H:%M")

    text = str(value).strip()

    if text == "00:00":
        return "24:00"

    return text


def time_to_minutes(value) -> int:
    text = normalize_time_text(value)

    if text == "":
        return 0

    if text == "24:00":
        return 24 * 60

    hour, minute = text.split(":")
    return int(hour) * 60 + int(minute)


def minutes_to_time(minutes: int) -> str:
    minutes = int(minutes)

    if minutes == 24 * 60:
        return "24:00"

    hour = minutes // 60
    minute = minutes % 60

    return f"{hour:02d}:{minute:02d}"


def shift_duration_minutes(start, end) -> int:
    start_minutes = time_to_minutes(start)
    end_minutes = time_to_minutes(end)

    if end_minutes < start_minutes:
        end_minutes += 24 * 60

    return end_minutes - start_minutes


def default_break_minutes(start, end) -> int:
    duration = shift_duration_minutes(start, end)

    if duration >= 6 * 60:
        return 60

    return 0


def paid_minutes(start, end, break_minutes=None) -> int:
    duration = shift_duration_minutes(start, end)

    if break_minutes is None:
        break_minutes = default_break_minutes(start, end)

    try:
        break_minutes = int(break_minutes)
    except Exception:
        break_minutes = 0

    paid = duration - break_minutes

    if paid < 0:
        return 0

    return paid


def safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def clean_text(value) -> str:
    if value is None:
        return ""

    return str(value).strip()
def default_mola(start, end, rules: dict | None = None) -> int:
    rules = rules or {}

    try:
        threshold_hours = int(rules.get("mola_threshold_hours", 6))
    except Exception:
        threshold_hours = 6

    try:
        default_minutes = int(
            rules.get(
                "default_mola_minutes",
                rules.get("default_break_minutes", 60),
            )
        )
    except Exception:
        default_minutes = 60

    duration = shift_duration_minutes(start, end)

    if duration >= threshold_hours * 60:
        return default_minutes

    return 0


def interval_overlaps(start_a: int, end_a: int, start_b: int, end_b: int) -> bool:
    start_a = int(start_a)
    end_a = int(end_a)
    start_b = int(start_b)
    end_b = int(end_b)

    if end_a <= start_a:
        end_a += 24 * 60

    if end_b <= start_b:
        end_b += 24 * 60

    return max(start_a, start_b) < min(end_a, end_b)


def is_business_weekend(value, rules: dict | None = None) -> bool:
    rules = rules or {}

    weekend_days = rules.get(
        "business_weekend_days",
        rules.get("weekend_days", ["Cuma", "Cumartesi", "Pazar"]),
    )

    return day_name(value) in set(weekend_days)
def load_rules(path=None) -> dict:
    import json
    from pathlib import Path

    default_rules = {
        "staff": STAFF,
        "sections": SECTION_ORDER,
        "business_weekend_days": ["Cuma", "Cumartesi", "Pazar"],
        "default_mola_minutes": 60,
        "mola_threshold_hours": 6,
    }

    if path is None:
        path = Path(__file__).parent / "config" / "rules.json"
    else:
        path = Path(path)

    if not path.exists():
        return default_rules

    try:
        with open(path, "r", encoding="utf-8") as file:
            loaded_rules = json.load(file)

        if isinstance(loaded_rules, dict):
            default_rules.update(loaded_rules)

    except Exception:
        pass

    return default_rules
def section_hours(shifts=None, section_code=None, *args, **kwargs):
    """
    Calculate total paid hours by section.

    If section_code is given, returns total hours for that section.
    If section_code is not given, returns a dict like:
    {
        "DANISMA": 120.0,
        "CINEMA_GISE": 90.5
    }
    """

    if shifts is None:
        return {} if section_code is None else 0.0

    if isinstance(shifts, dict):
        if "shifts" in shifts:
            shifts = shifts["shifts"]
        elif "rows" in shifts:
            shifts = shifts["rows"]
        elif "data" in shifts:
            shifts = shifts["data"]
        else:
            shifts = [shifts]

    totals = {}

    for shift in shifts:
        if not isinstance(shift, dict):
            continue

        current_section = (
            shift.get("section_code")
            or shift.get("section")
            or shift.get("department")
            or shift.get("bolum")
            or ""
        )

        if section_code is not None and current_section != section_code:
            continue

        if "paid_minutes" in shift:
            try:
                minutes = int(shift.get("paid_minutes") or 0)
            except Exception:
                minutes = 0
        else:
            start = (
                shift.get("start_time")
                or shift.get("start")
                or shift.get("baslangic")
                or "00:00"
            )

            end = (
                shift.get("end_time")
                or shift.get("end")
                or shift.get("bitis")
                or "00:00"
            )

            mola = (
                shift.get("mola_minutes")
                or shift.get("break_minutes")
                or shift.get("mola")
                or 0
            )

            try:
                minutes = paid_minutes(start, end, mola)
            except Exception:
                minutes = 0

        totals[current_section] = totals.get(current_section, 0) + minutes

    if section_code is not None:
        return round(totals.get(section_code, 0) / 60, 2)

    return {
        key: round(value / 60, 2)
        for key, value in totals.items()
    }