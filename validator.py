from __future__ import annotations

from collections import defaultdict

import pandas as pd

from utils import SECTION_ORDER, interval_overlaps, is_business_weekend, month_dates, paid_minutes, section_hours, section_name, time_to_minutes


SINGLE_PERSON_SECTIONS = {"DANISMA", "CINEMA_GISE", "CINEMA_BUFE"}


def validate_schedule(year: int, month: int, shifts: list[dict], active_staff: list[str], off_days: dict[str, list[str]], skills: dict[str, list[str]], restrictions: dict[str, dict], rules: dict) -> tuple[list[dict], dict]:
    warnings: list[dict] = []
    by_staff_day = defaultdict(list)
    by_day_section = defaultdict(list)
    totals = {name: 0 for name in active_staff}
    weekend_counts = {name: 0 for name in active_staff}
    section_totals = {code: 0 for code in SECTION_ORDER}
    section_staff_totals = defaultdict(lambda: defaultdict(int))

    for shift in shifts:
        staff = shift.get("staff_name", "")
        shift["paid_minutes"] = paid_minutes(shift["start_time"], shift["end_time"], int(shift.get("mola_minutes", 0)))
        by_staff_day[(staff, shift["date"])].append(shift)
        by_day_section[(shift["date"], shift["section_code"])].append(shift)
        totals[staff] = totals.get(staff, 0) + shift["paid_minutes"]
        section_totals[shift["section_code"]] = section_totals.get(shift["section_code"], 0) + shift["paid_minutes"]
        section_staff_totals[staff][shift["section_code"]] += shift["paid_minutes"]
        if is_business_weekend(shift["date"], rules):
            weekend_counts[staff] = weekend_counts.get(staff, 0) + 1

        if shift["date"] in set(off_days.get(staff, [])):
            warnings.append(_warning(shift, "OFF_CONFLICT", "HARD", f"{staff} OFF gününde vardiyaya atanmış."))
        if shift["section_code"] not in set(skills.get(staff, SECTION_ORDER)):
            warnings.append(_warning(shift, "SKILL_CONFLICT", "HARD", f"{staff} {section_name(shift['section_code'], rules)} bölümünde çalışamaz."))
        allowed_start, allowed_end = section_hours(shift["section_code"], shift["date"], rules)
        if time_to_minutes(shift["start_time"]) < time_to_minutes(allowed_start) or time_to_minutes(shift["end_time"]) > time_to_minutes(allowed_end):
            warnings.append(_warning(shift, "WORKING_HOURS", "HARD", f"{section_name(shift['section_code'], rules)} vardiyası çalışma saatleri dışında."))

    for (staff, day), items in by_staff_day.items():
        for idx, first in enumerate(items):
            for second in items[idx + 1:]:
                if interval_overlaps(time_to_minutes(first["start_time"]), time_to_minutes(first["end_time"]), time_to_minutes(second["start_time"]), time_to_minutes(second["end_time"])):
                    warnings.append(_warning(first, "OVERLAP", "HARD", f"{staff} aynı anda iki vardiyaya atanmış."))

    for day in month_dates(year, month):
        iso = day.isoformat()
        for code in SINGLE_PERSON_SECTIONS:
            start, end = section_hours(code, day, rules)
            assigned = [s for s in by_day_section[(iso, code)] if interval_overlaps(time_to_minutes(s["start_time"]), time_to_minutes(s["end_time"]), time_to_minutes(start), time_to_minutes(end))]
            if len(assigned) == 0:
                warnings.append({"date": iso, "section_code": code, "warning_type": "MISSING_COVERAGE", "severity": "SOFT", "message": f"{day.strftime('%d.%m.%Y')} {section_name(code, rules)} için eksik personel."})
            if len(assigned) > 1:
                warnings.append({"date": iso, "section_code": code, "warning_type": "OVER_CAPACITY", "severity": "HARD", "message": f"{day.strftime('%d.%m.%Y')} {section_name(code, rules)} bölümünde 1 kişiden fazla personel var."})
        jupiter_items = by_day_section[(iso, "JUPITER")]
        morning = [s for s in jupiter_items if interval_overlaps(time_to_minutes(s["start_time"]), time_to_minutes(s["end_time"]), 600, 840)]
        afternoon = [s for s in jupiter_items if interval_overlaps(time_to_minutes(s["start_time"]), time_to_minutes(s["end_time"]), 840, 1260)]
        if len(morning) < 1:
            warnings.append({"date": iso, "section_code": "JUPITER", "warning_type": "MISSING_COVERAGE", "severity": "SOFT", "message": f"{day.strftime('%d.%m.%Y')} Jupiter 10:00-14:00 için eksik personel."})
        if len(afternoon) < 2:
            warnings.append({"date": iso, "section_code": "JUPITER", "warning_type": "MISSING_COVERAGE", "severity": "SOFT", "message": f"{day.strftime('%d.%m.%Y')} Jupiter 14:00-21:00 için eksik personel."})
        if len(afternoon) > 3:
            warnings.append({"date": iso, "section_code": "JUPITER", "warning_type": "OVER_RECOMMENDED", "severity": "SOFT", "message": f"{day.strftime('%d.%m.%Y')} Jupiter 14:00 sonrası fazla personel var."})

    _fairness_warnings(warnings, totals, weekend_counts, active_staff, rules)
    _consecutive_warnings(warnings, shifts, active_staff, restrictions, rules)
    stats = {
        "totals": totals,
        "weekend_counts": weekend_counts,
        "section_totals": section_totals,
        "section_staff_totals": section_staff_totals,
        "off_counts": {staff: len(off_days.get(staff, [])) for staff in active_staff}
    }
    return warnings, stats


def _warning(shift: dict, warning_type: str, severity: str, message: str) -> dict:
    return {"date": shift.get("date"), "section_code": shift.get("section_code"), "staff_id": shift.get("staff_id"), "warning_type": warning_type, "severity": severity, "message": message}


def _fairness_warnings(warnings: list[dict], totals: dict, weekend_counts: dict, active_staff: list[str], rules: dict) -> None:
    if not active_staff:
        return
    nonzero_hours = [totals.get(staff, 0) / 60 for staff in active_staff]
    if nonzero_hours:
        average = sum(nonzero_hours) / len(nonzero_hours)
        tolerance = rules.get("fairness", {}).get("hour_fairness_tolerance", 20)
        monthly_warning = rules.get("fairness", {}).get("monthly_hours_warning", 230)
        for staff in active_staff:
            hours = totals.get(staff, 0) / 60
            if hours > monthly_warning:
                warnings.append({"date": None, "section_code": None, "warning_type": "MONTHLY_HOURS", "severity": "SOFT", "message": f"{staff} aylık saat sınırı uyarısı: {hours:.1f} saat."})
            if abs(hours - average) > tolerance:
                warnings.append({"date": None, "section_code": None, "warning_type": "HOUR_FAIRNESS", "severity": "SOFT", "message": f"{staff} saat dağılımı ortalamadan uzak: {hours:.1f} saat."})
        weekend_values = [weekend_counts.get(staff, 0) for staff in active_staff]
        if weekend_values and max(weekend_values) - min(weekend_values) > rules.get("fairness", {}).get("weekend_fairness_tolerance", 2):
            warnings.append({"date": None, "section_code": None, "warning_type": "WEEKEND_FAIRNESS", "severity": "SOFT", "message": "Hafta sonu vardiyaları personel arasında dengesiz dağılmış."})


def _consecutive_warnings(warnings: list[dict], shifts: list[dict], active_staff: list[str], restrictions: dict, rules: dict) -> None:
    dates_by_staff = defaultdict(set)
    for shift in shifts:
        dates_by_staff[shift.get("staff_name", "")].add(shift["date"])
    default_limit = rules.get("fairness", {}).get("max_consecutive_days_default", 6)
    for staff in active_staff:
        limit = restrictions.get(staff, {}).get("max_consecutive_days") or default_limit
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = default_limit
        dates = sorted(dates_by_staff[staff])
        streak = 1
        for idx in range(1, len(dates)):
            prev = pd.Timestamp(dates[idx - 1]).date()
            current = pd.Timestamp(dates[idx]).date()
            streak = streak + 1 if (current - prev).days == 1 else 1
            if streak > limit:
                warnings.append({"date": dates[idx], "section_code": None, "warning_type": "CONSECUTIVE_DAYS", "severity": "SOFT", "message": f"{staff} {limit} günden fazla arka arkaya çalışıyor."})
                break


def hard_errors(warnings: list[dict]) -> list[dict]:
    return [warning for warning in warnings if warning.get("severity") == "HARD"]
