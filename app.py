from __future__ import annotations

from datetime import date
from io import BytesIO

import pandas as pd
import streamlit as st

from scheduler import generate_schedule
from utils import (
    STAFF,
    SECTION_ORDER,
    TURKISH_MONTHS,
    date_label,
    day_name,
    load_rules,
    month_dates,
    paid_minutes,
    section_name,
)


st.set_page_config(
    page_title="Vardiya Yönetim Paneli | پنل مدیریت شیفت",
    layout="wide",
)


RULES = load_rules()


def txt(tr: str, fa: str) -> str:
    return f"{tr}\n{fa}"


def add_style() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1500px;
        }

        div[data-testid="stVerticalBlock"] {
            gap: 1.1rem;
        }

        .main-title {
            font-size: 34px;
            font-weight: 800;
            margin-bottom: 0.2rem;
        }

        .sub-title {
            color: #666;
            font-size: 16px;
            margin-bottom: 1.2rem;
        }

        .card {
            background: #ffffff;
            border: 1px solid #e8e8e8;
            border-radius: 18px;
            padding: 18px 20px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.04);
            margin-bottom: 12px;
        }

        .section-card {
            background: #f8fafc;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 18px 20px;
            margin-bottom: 14px;
        }

        .metric-card {
            background: linear-gradient(180deg, #ffffff 0%, #f9fafb 100%);
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 16px;
            text-align: center;
        }

        .metric-number {
            font-size: 28px;
            font-weight: 800;
        }

        .metric-label {
            color: #666;
            font-size: 13px;
        }

        .day-title {
            font-size: 19px;
            font-weight: 800;
            margin-top: 18px;
            padding: 10px 14px;
            background: #f1f5f9;
            border-radius: 12px;
            border: 1px solid #e2e8f0;
        }

        .shift-line {
            padding: 10px 12px;
            border-bottom: 1px solid #f0f0f0;
            font-size: 15px;
        }

        .shift-line:last-child {
            border-bottom: none;
        }

        .person-name {
            font-weight: 800;
            color: #111827;
        }

        .small-muted {
            color: #6b7280;
            font-size: 13px;
        }

        .stButton > button {
            border-radius: 14px;
            min-height: 58px;
            font-weight: 700;
        }

        .stDownloadButton > button {
            border-radius: 14px;
            min-height: 52px;
            font-weight: 700;
        }

        div[data-testid="stDataFrame"] {
            border-radius: 14px;
            overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state() -> None:
    defaults = {
        "page": "menu",
        "draft_shifts": [],
        "draft_warnings": [],
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def go(page: str) -> None:
    st.session_state.page = page
    st.rerun()


def back_button() -> None:
    if st.button(txt("Ana Menüye Dön", "بازگشت به منوی اصلی")):
        go("menu")


def get_shift_value(row: dict, *keys, default=""):
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return default


def normalize_shift(row: dict) -> dict:
    staff = get_shift_value(row, "staff_name", "staff", "personel")
    section = get_shift_value(row, "section_code", "section", "department")
    start = get_shift_value(row, "start_time", "start")
    end = get_shift_value(row, "end_time", "end")
    mola = get_shift_value(row, "mola_minutes", "break_minutes", "mola", default=0)
    shift_date = get_shift_value(row, "date")

    try:
        paid = row.get("paid_minutes")
        if paid is None:
            paid = paid_minutes(start, end, mola)
    except Exception:
        paid = 0

    try:
        day_text = day_name(shift_date)
    except Exception:
        day_text = row.get("day", "")

    try:
        readable_date = date_label(shift_date)
    except Exception:
        readable_date = shift_date

    return {
        "date_raw": shift_date,
        "Tarih / تاریخ": readable_date,
        "Gün / روز": day_text,
        "Personel / پرسنل": staff,
        "Bölüm / بخش": section_name(section),
        "Saat / ساعت": f"{start} - {end}",
        "Mola / استراحت": f"{int(mola or 0)} dk",
        "Ücretli Saat / ساعت کاری": round(int(paid or 0) / 60, 2),
        "Not / یادداشت": row.get("notes", ""),
    }


def shifts_to_dataframe(shifts: list[dict]) -> pd.DataFrame:
    columns = [
        "date_raw",
        "Tarih / تاریخ",
        "Gün / روز",
        "Personel / پرسنل",
        "Bölüm / بخش",
        "Saat / ساعت",
        "Mola / استراحت",
        "Ücretli Saat / ساعت کاری",
        "Not / یادداشت",
    ]

    if not shifts:
        return pd.DataFrame(columns=columns)

    rows = [normalize_shift(shift) for shift in shifts]
    df = pd.DataFrame(rows)

    if "date_raw" in df.columns:
        df = df.sort_values(["date_raw", "Personel / پرسنل", "Saat / ساعت"])

    return df


def clean_export_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    export_df = df.copy()

    if "date_raw" in export_df.columns:
        export_df = export_df.drop(columns=["date_raw"])

    return export_df


def make_excel_bytes(df: pd.DataFrame, sheet_name: str = "Vardiya") -> bytes:
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)

    return output.getvalue()


def month_year_inputs(prefix: str) -> tuple[int, int]:
    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        year = st.number_input(
            txt("Yıl", "سال"),
            min_value=2024,
            max_value=2035,
            value=today.year,
            step=1,
            key=f"{prefix}_year",
        )

    with col2:
        month = st.selectbox(
            txt("Ay", "ماه"),
            list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda value: TURKISH_MONTHS[value],
            key=f"{prefix}_month",
        )

    return int(year), int(month)


def show_page_title(tr_title: str, fa_title: str, tr_caption: str = "", fa_caption: str = "") -> None:
    st.markdown(f"<div class='main-title'>{tr_title}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='sub-title'>{fa_title}</div>", unsafe_allow_html=True)

    if tr_caption or fa_caption:
        st.markdown(
            f"""
            <div class="card">
                <b>{tr_caption}</b><br>
                <span class="small-muted">{fa_caption}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def show_stats(df: pd.DataFrame) -> None:
    if df.empty:
        return

    total_shifts = len(df)
    total_staff = df["Personel / پرسنل"].nunique()
    total_hours = round(df["Ücretli Saat / ساعت کاری"].sum(), 2)
    total_days = df["Tarih / تاریخ"].nunique()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">{total_shifts}</div>
                <div class="metric-label">Vardiya / تعداد شیفت</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">{total_staff}</div>
                <div class="metric-label">Personel / تعداد پرسنل</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">{total_days}</div>
                <div class="metric-label">Gün / تعداد روز</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">{total_hours}</div>
                <div class="metric-label">Saat / ساعت کاری</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def show_day_cards(df: pd.DataFrame, management_view: bool = False) -> None:
    if df.empty:
        st.info("Gösterilecek vardiya yok.")
        st.info("شیفتی برای نمایش وجود ندارد.")
        return

    sorted_dates = list(df["date_raw"].dropna().unique())

    for raw_date in sorted_dates:
        day_df = df[df["date_raw"] == raw_date]

        if day_df.empty:
            continue

        date_text = day_df.iloc[0]["Tarih / تاریخ"]
        day_text = day_df.iloc[0]["Gün / روز"]

        st.markdown(
            f"<div class='day-title'>{date_text} — {day_text}</div>",
            unsafe_allow_html=True,
        )

        st.markdown("<div class='card'>", unsafe_allow_html=True)

        for _, row in day_df.iterrows():
            if management_view:
                line = f"""
                <div class="shift-line">
                    <span class="person-name">{row['Personel / پرسنل']}</span>
                    &nbsp; | &nbsp; {row['Bölüm / بخش']}
                    &nbsp; | &nbsp; {row['Saat / ساعت']}
                    &nbsp; | &nbsp; Mola: {row['Mola / استراحت']}
                </div>
                """
            else:
                line = f"""
                <div class="shift-line">
                    <span class="person-name">{row['Bölüm / بخش']}</span>
                    &nbsp; | &nbsp; {row['Saat / ساعت']}
                    &nbsp; | &nbsp; Mola: {row['Mola / استراحت']}
                </div>
                """

            st.markdown(line, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)


def main_menu() -> None:
    show_page_title(
        "Vardiya Yönetim Paneli",
        "پنل مدیریت شیفت",
        "Lütfen yapmak istediğiniz işlemi seçiniz.",
        "لطفاً کاری را که می‌خواهید انجام دهید انتخاب کنید.",
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button(txt("Vardiya Yaz", "نوشتن شیفت"), use_container_width=True, type="primary"):
            go("write")

    with col2:
        if st.button(txt("Vardiya Düzenle", "ویرایش شیفت"), use_container_width=True):
            go("edit")

    with col3:
        if st.button(txt("Kim Nerede?", "چه کسی کجاست؟"), use_container_width=True):
            go("status")

    with col4:
        if st.button(txt("Çıktılar", "خروجی‌ها"), use_container_width=True):
            go("exports")


def vardiya_yaz() -> None:
    back_button()

    show_page_title(
        "Vardiya Yaz",
        "نوشتن شیفت",
        "Bu bölümde aylık vardiya planı oluşturulur.",
        "در این بخش برنامه شیفت ماهانه ساخته می‌شود.",
    )

    year, month = month_year_inputs("write")
    dates = month_dates(year, month)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.subheader("1. Bu ay çalışacak personeller")
    st.caption("۱. پرسنلی که این ماه کار می‌کنند")

    active_staff = [
        staff
        for staff in STAFF
        if st.checkbox(staff, value=True, key=f"active_{staff}_{year}_{month}")
    ]
    st.markdown("</div>", unsafe_allow_html=True)

    off_days: dict[str, list[str]] = {}
    skills: dict[str, list[str]] = {}
    restrictions: dict[str, dict] = {}

    with st.expander(txt("2. OFF günleri", "۲. روزهای تعطیل / آف"), expanded=False):
        for staff in active_staff:
            options = [day.isoformat() for day in dates]

            selected = st.multiselect(
                txt(f"{staff} hangi günler OFF olacak?", f"{staff} چه روزهایی آف باشد؟"),
                options,
                format_func=lambda iso: f"{date_label(iso)} - {day_name(iso)}",
                key=f"off_{staff}_{year}_{month}",
            )

            off_days[staff] = selected

    with st.expander(txt("3. Bölüm yetkileri", "۳. بخش‌هایی که هر پرسنل می‌تواند کار کند"), expanded=False):
        for staff in active_staff:
            selected_sections = st.multiselect(
                txt(f"{staff} hangi bölümlerde çalışabilir?", f"{staff} در کدام بخش‌ها می‌تواند کار کند؟"),
                SECTION_ORDER,
                default=SECTION_ORDER,
                format_func=lambda code: section_name(code),
                key=f"skills_{staff}_{year}_{month}",
            )

            skills[staff] = selected_sections

    with st.expander(txt("4. Öncelik", "۴. اولویت برنامه‌ریزی"), expanded=True):
        priority = st.radio(
            txt("Planlama önceliği", "اولویت در چیدن شیفت"),
            [
                "Saatler personele eşit dağıtılsın / ساعت‌ها بین پرسنل مساوی تقسیم شود",
                "Hafta sonu çalışmaları eşit dağıtılsın / کارهای آخر هفته مساوی تقسیم شود",
                "Bölümler dengeli dağıtılsın / بخش‌ها متعادل تقسیم شود",
            ],
            index=0,
        )

        if " / " in priority:
            priority = priority.split(" / ")[0]

    st.divider()

    if st.button(txt("Vardiya Planı Oluştur", "ساخت برنامه شیفت"), type="primary", use_container_width=True):
        try:
            result = generate_schedule(
                year,
                month,
                active_staff,
                off_days,
                skills,
                restrictions,
                priority,
                RULES,
                locked_shifts=[],
            )

            if isinstance(result, tuple):
                shifts, warnings = result
            else:
                shifts = result
                warnings = []

            st.session_state.draft_shifts = shifts
            st.session_state.draft_warnings = warnings

            st.success("Vardiya planı oluşturuldu.")
            st.info("برنامه شیفت ساخته شد.")

        except Exception as error:
            st.error("Vardiya oluşturulurken hata oluştu.")
            st.error("هنگام ساخت شیفت خطا رخ داد.")
            st.exception(error)

    if st.session_state.draft_shifts:
        df = shifts_to_dataframe(st.session_state.draft_shifts)

        st.subheader("Oluşturulan Vardiya Özeti")
        st.caption("خلاصه شیفت ساخته‌شده")

        show_stats(df)

        st.markdown("### Günlük Görünüm / نمایش روزانه")
        show_day_cards(df, management_view=True)

        with st.expander(txt("Detaylı tabloyu göster", "نمایش جدول کامل"), expanded=False):
            st.dataframe(clean_export_dataframe(df), use_container_width=True, hide_index=True)

        if st.session_state.draft_warnings:
            st.warning("Bazı uyarılar var.")
            st.warning("چند هشدار وجود دارد.")
            st.dataframe(pd.DataFrame(st.session_state.draft_warnings), use_container_width=True)


def vardiya_duzenle() -> None:
    back_button()

    show_page_title(
        "Vardiya Düzenle",
        "ویرایش شیفت",
        "Bu bölümde oluşturulan vardiya tablosu düzenlenebilir.",
        "در این بخش می‌توانی جدول شیفت ساخته‌شده را ویرایش کنی.",
    )

    if not st.session_state.draft_shifts:
        st.info("Henüz düzenlenecek vardiya yok. Önce 'Vardiya Yaz' bölümünden plan oluştur.")
        st.info("هنوز شیفتی برای ویرایش وجود ندارد. اول از بخش «نوشتن شیفت» برنامه بساز.")
        return

    df = shifts_to_dataframe(st.session_state.draft_shifts)
    edit_df = clean_export_dataframe(df)

    edited_df = st.data_editor(
        edit_df,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
    )

    if st.button(txt("Değişiklikleri Kaydet", "ذخیره تغییرات"), type="primary"):
        st.session_state.edited_dataframe = edited_df
        st.success("Değişiklikler geçici olarak kaydedildi.")
        st.info("تغییرات به‌صورت موقت ذخیره شد.")


def kim_nerede() -> None:
    back_button()

    show_page_title(
        "Kim Nerede?",
        "چه کسی کجاست؟",
        "Seçilen tarihte personellerin hangi bölümde olduğu gösterilir.",
        "در این بخش می‌بینی هر پرسنل در تاریخ انتخاب‌شده کجاست.",
    )

    if not st.session_state.draft_shifts:
        st.info("Henüz vardiya planı yok. Önce 'Vardiya Yaz' bölümünden plan oluştur.")
        st.info("هنوز برنامه شیفتی وجود ندارد. اول از بخش «نوشتن شیفت» برنامه بساز.")
        return

    df = shifts_to_dataframe(st.session_state.draft_shifts)

    selected_date = st.selectbox(
        txt("Tarih seç", "تاریخ را انتخاب کن"),
        sorted(df["date_raw"].unique()),
        format_func=lambda iso: f"{date_label(iso)} - {day_name(iso)}",
    )

    filtered = df[df["date_raw"] == selected_date]

    show_stats(filtered)
    show_day_cards(filtered, management_view=True)

    with st.expander(txt("Tablo olarak göster", "نمایش به صورت جدول"), expanded=False):
        st.dataframe(clean_export_dataframe(filtered), use_container_width=True, hide_index=True)


def ciktilar() -> None:
    back_button()

    show_page_title(
        "Çıktılar",
        "خروجی‌ها",
        "Önce çıktının kimin için alınacağını seçiniz.",
        "اول انتخاب کن خروجی برای چه کسی گرفته شود.",
    )

    if not st.session_state.draft_shifts:
        st.info("Henüz çıktı alınacak vardiya yok. Önce 'Vardiya Yaz' bölümünden plan oluştur.")
        st.info("هنوز شیفتی برای خروجی گرفتن وجود ندارد. اول از بخش «نوشتن شیفت» برنامه بساز.")
        return

    df = shifts_to_dataframe(st.session_state.draft_shifts)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.subheader("Çıktı kimin için alınacak?")
    st.caption("خروجی برای چه کسی باشد؟")

    output_target = st.selectbox(
        txt("Çıktı türü seç", "نوع خروجی را انتخاب کن"),
        ["Yönetim Genel Görünüm / نمایش کلی برای مدیریت"] + [f"{staff} / خروجی شخصی" for staff in STAFF],
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if output_target.startswith("Yönetim"):
        selected_df = df.copy()
        management_view = True
        file_prefix = "yonetim_genel_vardiya"
        title_tr = "Yönetim Genel Görünüm"
        title_fa = "نمایش کلی برای مدیریت"
    else:
        selected_staff = output_target.split(" / ")[0]
        selected_df = df[df["Personel / پرسنل"] == selected_staff].copy()
        management_view = False
        file_prefix = f"{selected_staff.lower()}_vardiya"
        title_tr = f"{selected_staff} Vardiya Planı"
        title_fa = f"برنامه شیفت {selected_staff}"

    st.divider()

    st.subheader(title_tr)
    st.caption(title_fa)

    if selected_df.empty:
        st.warning("Bu seçim için vardiya bulunamadı.")
        st.warning("برای این انتخاب، شیفتی پیدا نشد.")
        return

    show_stats(selected_df)

    st.markdown("### Temiz Görünüm / نمایش خوانا")
    show_day_cards(selected_df, management_view=management_view)

    export_df = clean_export_dataframe(selected_df)

    with st.expander(txt("Detaylı tabloyu göster", "نمایش جدول کامل"), expanded=False):
        st.dataframe(export_df, use_container_width=True, hide_index=True)

    st.divider()

    st.subheader("Dosya indir")
    st.caption("دانلود فایل خروجی")

    csv_bytes = export_df.to_csv(index=False).encode("utf-8-sig")
    excel_bytes = make_excel_bytes(export_df, sheet_name="Vardiya")

    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            txt("CSV İndir", "دانلود CSV"),
            data=csv_bytes,
            file_name=f"{file_prefix}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col2:
        st.download_button(
            txt("Excel İndir", "دانلود Excel"),
            data=excel_bytes,
            file_name=f"{file_prefix}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )


def main() -> None:
    add_style()
    init_state()

    page = st.session_state.page

    if page == "menu":
        main_menu()
    elif page == "write":
        vardiya_yaz()
    elif page == "edit":
        vardiya_duzenle()
    elif page == "status":
        kim_nerede()
    elif page == "exports":
        ciktilar()
    else:
        main_menu()


main()