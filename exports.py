from __future__ import annotations

from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from utils import date_label, day_name, month_dates, section_name


def build_calendar_dataframe(year: int, month: int, active_staff: list[str], off_days: dict[str, list[str]], shifts: list[dict], rules: dict) -> pd.DataFrame:
    rows = []
    for staff in active_staff:
        row = {"Personel": staff}
        for day in month_dates(year, month):
            iso = day.isoformat()
            day_shifts = [s for s in shifts if s.get("staff_name") == staff and s["date"] == iso]
            if iso in set(off_days.get(staff, [])):
                value = "OFF"
            elif day_shifts:
                parts = []
                for shift in sorted(day_shifts, key=lambda item: item["start_time"]):
                    locked = " 🔒" if shift.get("locked") else ""
                    parts.append(f"{section_name(shift['section_code'], rules)}\n{shift['start_time']}-{shift['end_time']}{locked}")
                value = "\n".join(parts)
            else:
                value = ""
            row[day.strftime("%d.%m\n%a")] = value
        rows.append(row)
    return pd.DataFrame(rows)


def build_personnel_text(year: int, month: int, staff: str, off_days: dict[str, list[str]], shifts: list[dict], rules: dict) -> str:
    staff_shifts = [s for s in shifts if s.get("staff_name") == staff]
    total = sum(int(s.get("paid_minutes", 0)) for s in staff_shifts) / 60
    lines = [f"{staff} - {month_name(month)} {year} Vardiya Planı", ""]
    for day in month_dates(year, month):
        iso = day.isoformat()
        day_shifts = [s for s in staff_shifts if s["date"] == iso]
        if iso in set(off_days.get(staff, [])):
            lines.append(f"{date_label(day)}: OFF")
        elif day_shifts:
            for shift in sorted(day_shifts, key=lambda item: item["start_time"]):
                hours = int(shift.get("paid_minutes", 0)) / 60
                mola = int(shift.get("mola_minutes", 0))
                lines.append(f"{date_label(day)}: {section_name(shift['section_code'], rules)} / {shift['start_time']} - {shift['end_time']} / MOLA {mola} dk / {hours:g} saat")
        else:
            lines.append(f"{date_label(day)}: Planlanmadı")
    lines.extend(["", f"Toplam Saat: {total:g}"])
    return "\n".join(lines)


def month_name(month: int) -> str:
    from utils import TURKISH_MONTHS
    return TURKISH_MONTHS[month]


def build_management_excel(year: int, month: int, active_staff: list[str], off_days: dict[str, list[str]], shifts: list[dict], warnings: list[dict], stats: dict, rules: dict) -> bytes:
    output = BytesIO()
    calendar_df = build_calendar_dataframe(year, month, active_staff, off_days, shifts, rules)
    staff_total_df = pd.DataFrame([{"Personel": staff, "Toplam Saat": round(stats.get("totals", {}).get(staff, 0) / 60, 2), "OFF Gün": stats.get("off_counts", {}).get(staff, 0), "Hafta Sonu Vardiya": stats.get("weekend_counts", {}).get(staff, 0)} for staff in active_staff])
    section_total_df = pd.DataFrame([{"Bölüm": section_name(code, rules), "Toplam Saat": round(minutes / 60, 2)} for code, minutes in stats.get("section_totals", {}).items()])
    daily_coverage_df = _daily_coverage(year, month, shifts, rules)
    warnings_df = pd.DataFrame(warnings) if warnings else pd.DataFrame(columns=["date", "section_code", "warning_type", "severity", "message"])
    kim_nerede_df = pd.DataFrame([{"Personel": staff, "Referans": "Kim Nerede sayfası canlı tarih ve saate göre hesaplanır."} for staff in active_staff])
    raw_df = pd.DataFrame([{
        "date": s["date"], "day_name": day_name(s["date"]), "staff": s.get("staff_name"), "section": section_name(s["section_code"], rules),
        "start_time": s["start_time"], "end_time": s["end_time"], "mola_minutes": s.get("mola_minutes", 0),
        "paid_hours": round(int(s.get("paid_minutes", 0)) / 60, 2), "locked": bool(s.get("locked", False))
    } for s in shifts])
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        calendar_df.to_excel(writer, sheet_name="Monthly Calendar", index=False)
        staff_total_df.to_excel(writer, sheet_name="Staff Total Hours", index=False)
        section_total_df.to_excel(writer, sheet_name="Section Total Hours", index=False)
        daily_coverage_df.to_excel(writer, sheet_name="Daily Coverage", index=False)
        warnings_df.to_excel(writer, sheet_name="Validation Warnings", index=False)
        kim_nerede_df.to_excel(writer, sheet_name="Kim Nerede Reference", index=False)
        raw_df.to_excel(writer, sheet_name="Raw Data", index=False)
        for ws in writer.book.worksheets:
            _style_sheet(ws)
    return output.getvalue()


def _daily_coverage(year: int, month: int, shifts: list[dict], rules: dict) -> pd.DataFrame:
    rows = []
    for day in month_dates(year, month):
        for code in rules["sections"]:
            count = sum(1 for shift in shifts if shift["date"] == day.isoformat() and shift["section_code"] == code)
            rows.append({"Tarih": date_label(day), "Bölüm": section_name(code, rules), "Vardiya Sayısı": count})
    return pd.DataFrame(rows)


def _style_sheet(ws) -> None:
    header_fill = PatternFill("solid", fgColor="1F2937")
    header_font = Font(color="FFFFFF", bold=True)
    blue_fill = PatternFill("solid", fgColor="BFDBFE")
    yellow_fill = PatternFill("solid", fgColor="FEF3C7")
    red_fill = PatternFill("solid", fgColor="FECACA")
    border = Border(left=Side(style="thin", color="D1D5DB"), right=Side(style="thin", color="D1D5DB"), top=Side(style="thin", color="D1D5DB"), bottom=Side(style="thin", color="D1D5DB"))
    ws.freeze_panes = "B2"
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = border
            text = str(cell.value or "")
            if "OFF" in text:
                cell.fill = yellow_fill
            elif "HARD" in text or "SOFT" in text or "Eksik" in text or "fazla" in text.lower():
                cell.fill = red_fill
            elif ":" in text and "-" in text:
                cell.fill = blue_fill
    for col_idx, column_cells in enumerate(ws.columns, 1):
        max_len = max(len(str(cell.value or "")) for cell in column_cells)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 2, 12), 35)
