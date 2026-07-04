from __future__ import annotations

from collections import defaultdict
from datetime import date

from rules import ordered_templates
from utils import SECTION_ORDER, default_mola, interval_overlaps, is_business_weekend, month_dates, paid_minutes, time_to_minutes


def _restriction_bool(restrictions: dict, staff: str, key: str) -> bool:
    value = restrictions.get(staff, {}).get(key)
    return value in (True, "True", "true", "1", 1, "Evet")


def _restriction_int(restrictions: dict, staff: str, key: str, default: int | None = None) -> int | None:
    value = restrictions.get(staff, {}).get(key)
    try:
        return int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def _can_assign(staff: str, template: dict, day: date, assigned_by_day: dict, off_days: dict, skills: dict, restrictions: dict, totals: dict, rules: dict) -> tuple[bool, str]:
    iso = day.isoformat()
    if iso in set(off_days.get(staff, [])):
        return False, "OFF günü"
    if template["section_code"] not in set(skills.get(staff, SECTION_ORDER)):
        return False, "Bölüm yetkisi yok"
    if _restriction_bool(restrictions, staff, "weekend_unavailable") and is_business_weekend(day, rules):
        return False, "Hafta sonu çalışamaz"
    if _restriction_bool(restrictions, staff, "evening_unavailable") and time_to_minutes(template["end_time"]) > 18 * 60:
        return False, "Akşam çalışamaz"
    forbidden = restrictions.get(staff, {}).get("forbidden_section")
    if forbidden and forbidden == template["section_code"]:
        return False, "Çalışamayacağı bölüm"
    max_daily = _restriction_int(restrictions, staff, "max_daily_hours")
    if max_daily is not None:
        current = sum(item["paid_minutes"] for item in assigned_by_day.get((staff, iso), []))
        if current + template["paid_minutes"] > max_daily * 60:
            return False, "Günlük saat sınırı"
    max_monthly = _restriction_int(restrictions, staff, "max_monthly_hours")
    if max_monthly is not None and totals[staff] + template["paid_minutes"] > max_monthly * 60:
        return False, "Aylık saat sınırı"
    for existing in assigned_by_day.get((staff, iso), []):
        if interval_overlaps(time_to_minutes(existing["start_time"]), time_to_minutes(existing["end_time"]), time_to_minutes(template["start_time"]), time_to_minutes(template["end_time"])):
            return False, "Çakışan vardiya"
    return True, ""


def generate_schedule(year: int, month: int, active_staff: list[str], off_days: dict[str, list[str]], skills: dict[str, list[str]], restrictions: dict[str, dict], priority: str, rules: dict, locked_shifts: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    shifts: list[dict] = []
    warnings: list[dict] = []
    totals = defaultdict(int)
    weekend_counts = defaultdict(int)
    section_counts = defaultdict(lambda: defaultdict(int))
    assigned_by_day = defaultdict(list)

    for locked in locked_shifts or []:
        shift = dict(locked)
        shift["locked"] = True
        shift["paid_minutes"] = paid_minutes(shift["start_time"], shift["end_time"], int(shift.get("mola_minutes", 0)))
        shifts.append(shift)
        staff = shift["staff_name"]
        totals[staff] += shift["paid_minutes"]
        if is_business_weekend(shift["date"], rules):
            weekend_counts[staff] += 1
        assigned_by_day[(staff, shift["date"])].append(shift)

    for day in month_dates(year, month):
        for template in ordered_templates(day, priority, rules):
            already = [
                item for item in shifts
                if item["date"] == day.isoformat()
                and item["section_code"] == template["section_code"]
                and interval_overlaps(time_to_minutes(item["start_time"]), time_to_minutes(item["end_time"]), time_to_minutes(template["start_time"]), time_to_minutes(template["end_time"]))
            ]
            if len(already) >= template["needed"]:
                continue

            needed = template["needed"] - len(already)
            for _ in range(needed):
                candidates = []
                for staff in active_staff:
                    ok, reason = _can_assign(staff, template, day, assigned_by_day, off_days, skills, restrictions, totals, rules)
                    if ok:
                        preferred = restrictions.get(staff, {}).get("preferred_section") == template["section_code"]
                        candidates.append((totals[staff], weekend_counts[staff], section_counts[staff][template["section_code"]], not preferred, staff))
                if not candidates:
                    warnings.append({
                        "date": day.isoformat(),
                        "section_code": template["section_code"],
                        "warning_type": "KAPSAMA",
                        "severity": "SOFT",
                        "message": f"{day.strftime('%d.%m.%Y')} {template['section_code']} için uygun personel bulunamadı."
                    })
                    continue
                if priority == "Hafta sonu çalışmaları eşit dağıtılsın" and is_business_weekend(day, rules):
                    candidates.sort(key=lambda item: (item[1], item[0], item[2], item[3], item[4]))
                elif priority == "Saatler personele eşit dağıtılsın":
                    candidates.sort(key=lambda item: (item[0], item[1], item[2], item[3], item[4]))
                else:
                    candidates.sort(key=lambda item: (item[0], item[2], item[1], item[3], item[4]))
                staff = candidates[0][-1]
                shift = {
                    "staff_name": staff,
                    "section_code": template["section_code"],
                    "date": day.isoformat(),
                    "start_time": template["start_time"],
                    "end_time": template["end_time"],
                    "mola_minutes": default_mola(template["start_time"], template["end_time"], rules),
                    "locked": False
                }
                shift["paid_minutes"] = paid_minutes(shift["start_time"], shift["end_time"], shift["mola_minutes"])
                shifts.append(shift)
                totals[staff] += shift["paid_minutes"]
                section_counts[staff][template["section_code"]] += 1
                if is_business_weekend(day, rules):
                    weekend_counts[staff] += 1
                assigned_by_day[(staff, day.isoformat())].append(shift)
    return shifts, warnings
