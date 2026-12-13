"""Formatting, Pandas table shaping, NumPy statistics, and invoice PDF utilities."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
from typing import Iterable, Mapping, Sequence

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

NULL_DISPLAY = "-"


def format_null(value, placeholder: str = NULL_DISPLAY):
    """Return placeholder when value is None or blank string; otherwise return value."""
    if value is None:
        return placeholder
    if isinstance(value, str) and not value.strip():
        return placeholder
    return value


def _group_indian_integer(digits: str) -> str:
    """Apply Indian digit grouping (e.g., 1,23,456) to an integer digit string."""
    if len(digits) <= 3:
        return digits
    last_three = digits[-3:]
    rest = digits[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return ",".join(reversed(groups)) + "," + last_three


def format_currency(
    amount,
    *,
    show_negative: bool = False,
    placeholder: str = NULL_DISPLAY,
) -> str:
    """Format Decimal/numeric values as Indian Rupees (₹) with two decimals without float conversion."""
    if amount is None:
        return placeholder
    if isinstance(amount, str) and not amount.strip():
        return placeholder

    try:
        dec = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        return str(amount)

    quantized = dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    is_neg = quantized < 0 or (show_negative and quantized > 0)
    abs_val = abs(quantized)
    int_part, frac_part = f"{abs_val:.2f}".split(".")
    grouped_int = _group_indian_integer(int_part)
    prefix = "-₹" if is_neg else "₹"
    return f"{prefix}{grouped_int}.{frac_part}"


def format_date(value, placeholder: str = NULL_DISPLAY) -> str:
    """Format date/datetime values as DD MMM YYYY (e.g., 13 Dec 2026)."""
    if value is None:
        return placeholder
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y")
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return placeholder
        try:
            parsed = datetime.fromisoformat(text)
            return parsed.strftime("%d %b %Y")
        except ValueError:
            return text
    return str(value)


def format_datetime(value, placeholder: str = NULL_DISPLAY) -> str:
    """Format datetime timestamps as readable DD MMM YYYY, hh:mm AM/PM."""
    if value is None:
        return placeholder
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %I:%M %p")
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return placeholder
        try:
            parsed = datetime.fromisoformat(text)
            return parsed.strftime("%d %b %Y, %I:%M %p")
        except ValueError:
            return text
    return str(value)


def format_boolean(
    value,
    *,
    true_label: str = "Yes",
    false_label: str = "No",
    placeholder: str = NULL_DISPLAY,
) -> str:
    """Format boolean values into readable labels."""
    if value is None:
        return placeholder
    return true_label if bool(value) else false_label


def format_status(value, placeholder: str = NULL_DISPLAY) -> str:
    """Format machine status codes cleanly while keeping recognizable labels."""
    if value is None:
        return placeholder
    text = str(value).strip()
    if not text:
        return placeholder
    return text.replace("_", " ").upper()


def _format_cell(
    key: str,
    val,
    *,
    currency_fields: set[str],
    negative_currency_fields: set[str],
    date_fields: set[str],
    datetime_fields: set[str],
    bool_fields: set[str],
    bool_labels: Mapping[str, tuple[str, str]],
    status_fields: set[str],
):
    if val is None or (isinstance(val, str) and not val.strip()):
        return NULL_DISPLAY
    if key in negative_currency_fields:
        return format_currency(val, show_negative=True)
    if key in currency_fields:
        return format_currency(val)
    if key in datetime_fields:
        return format_datetime(val)
    if key in date_fields:
        return format_date(val)
    if key in bool_fields:
        t_lbl, f_lbl = bool_labels.get(key, ("Yes", "No"))
        return format_boolean(val, true_label=t_lbl, false_label=f_lbl)
    if key in status_fields:
        return format_status(val)
    if isinstance(val, Decimal):
        return format_currency(val)
    if isinstance(val, datetime):
        return format_datetime(val)
    if isinstance(val, date):
        return format_date(val)
    if isinstance(val, bool):
        return format_boolean(val)
    return val


def format_records(
    records: Sequence,
    *,
    columns: Sequence[str] | None = None,
    labels: Mapping[str, str] | None = None,
    currency_fields: Iterable[str] = (),
    negative_currency_fields: Iterable[str] = (),
    date_fields: Iterable[str] = (),
    datetime_fields: Iterable[str] = (),
    bool_fields: Iterable[str] = (),
    bool_labels: Mapping[str, tuple[str, str]] | None = None,
    status_fields: Iterable[str] = (),
    exclude_fields: Iterable[str] = (),
) -> list[dict]:
    """Convert backend tuple/dict/RealDictRow lists into display-ready dicts for Streamlit tables."""
    if not records:
        return []

    currency_set = set(currency_fields)
    neg_currency_set = set(negative_currency_fields)
    date_set = set(date_fields)
    datetime_set = set(datetime_fields)
    bool_set = set(bool_fields)
    bool_map = bool_labels or {}
    status_set = set(status_fields)
    exclude_set = set(exclude_fields)
    label_map = labels or {}

    formatted_rows = []
    for row in records:
        if isinstance(row, Mapping):
            items = [(k, row[k]) for k in (columns or row.keys()) if k not in exclude_set]
        else:
            col_names = columns or [f"col_{i}" for i in range(len(row))]
            items = [
                (col_names[idx], row[idx])
                for idx in range(min(len(col_names), len(row)))
                if col_names[idx] not in exclude_set
            ]

        formatted = {}
        for key, val in items:
            col_label = label_map.get(key, key.replace("_", " ").title())
            formatted[col_label] = _format_cell(
                key,
                val,
                currency_fields=currency_set,
                negative_currency_fields=neg_currency_set,
                date_fields=date_set,
                datetime_fields=datetime_set,
                bool_fields=bool_set,
                bool_labels=bool_map,
                status_fields=status_set,
            )
        formatted_rows.append(formatted)

    return formatted_rows


def records_to_dataframe(records: Sequence, **format_kwargs) -> pd.DataFrame:
    """Convert backend records into a formatted Pandas DataFrame ready for display."""
    formatted = format_records(records, **format_kwargs)
    if not formatted:
        return pd.DataFrame()
    return pd.DataFrame(formatted)


def raw_records_to_dataframe(records: Sequence, columns: Sequence[str] | None = None) -> pd.DataFrame:
    """Convert raw backend tuples/dicts into a typed Pandas DataFrame for analytics."""
    if not records:
        return pd.DataFrame(columns=list(columns) if columns else [])
    if isinstance(records[0], Mapping):
        df = pd.DataFrame([dict(r) for r in records])
        if columns:
            existing = [c for c in columns if c in df.columns]
            return df[existing]
        return df
    return pd.DataFrame(list(records), columns=list(columns) if columns else None)


def compute_numeric_stats(values: Sequence) -> dict[str, float]:
    """Compute summary statistics (count, sum, mean, median, min, max) using NumPy."""
    cleaned = [float(v) for v in values if v is not None]
    if not cleaned:
        return {"count": 0, "total": 0.0, "mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0}
    arr = np.asarray(cleaned, dtype=float)
    return {
        "count": int(arr.size),
        "total": float(np.sum(arr)),
        "mean": float(np.mean(arr)),
        "median": float(np.median(arr)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
    }


def compute_revenue_stats(monthly_rows: Sequence, invoices: Sequence | None = None) -> dict[str, float]:
    """Calculate revenue trends and invoice averages using NumPy."""
    monthly_vals = [float(r["total_revenue"] or 0) for r in (monthly_rows or [])]
    stats = compute_numeric_stats(monthly_vals)
    growth_pct = 0.0
    if len(monthly_vals) >= 2 and monthly_vals[-2] > 0:
        arr = np.asarray(monthly_vals, dtype=float)
        diffs = np.diff(arr)
        growth_pct = float((diffs[-1] / arr[-2]) * 100.0)

    inv_vals = [float(inv["grand_total"] or 0) for inv in (invoices or [])]
    inv_stats = compute_numeric_stats(inv_vals)
    return {
        "months_count": stats["count"],
        "monthly_total": stats["total"],
        "monthly_avg": stats["mean"],
        "monthly_peak": stats["max"],
        "latest_growth_pct": growth_pct,
        "invoice_count": inv_stats["count"],
        "invoice_total_billed": inv_stats["total"],
        "invoice_avg_value": inv_stats["mean"],
    }


def compute_inventory_stats(parts_rows: Sequence) -> dict[str, float]:
    """Compute inventory valuation, averages, and restock deficit metrics with NumPy."""
    if not parts_rows:
        return {
            "total_skus": 0,
            "total_units": 0,
            "total_value": 0.0,
            "avg_unit_price": 0.0,
            "low_stock_count": 0,
            "out_of_stock_count": 0,
            "total_restock_deficit": 0,
        }

    prices = np.asarray([float(p["unit_price"] or 0) for p in parts_rows], dtype=float)
    qtys = np.asarray([int(p["stock_quantity"] or 0) for p in parts_rows], dtype=int)
    mins = np.asarray([int(p["minimum_stock"] or 0) for p in parts_rows], dtype=int)

    deficits = np.maximum(mins - qtys, 0)
    return {
        "total_skus": int(len(parts_rows)),
        "total_units": int(np.sum(qtys)),
        "total_value": float(np.sum(prices * qtys)),
        "avg_unit_price": float(np.mean(prices)),
        "low_stock_count": int(np.sum((qtys > 0) & (qtys <= mins))),
        "out_of_stock_count": int(np.sum(qtys <= 0)),
        "total_restock_deficit": int(np.sum(deficits)),
    }


def compute_service_performance_stats(mechanic_rows: Sequence, job_status_rows: Sequence) -> dict[str, float]:
    """Compute mechanic completion rates and job throughput averages with NumPy."""
    total_jobs = int(np.sum([int(r["total_jobs"] or 0) for r in (job_status_rows or [])])) if job_status_rows else 0
    completed_jobs = (
        int(np.sum([int(r["total_jobs"] or 0) for r in job_status_rows if r["job_status"] in {"COMPLETED", "CLOSED"}]))
        if job_status_rows
        else 0
    )
    job_completion_rate = float((completed_jobs / total_jobs) * 100.0) if total_jobs > 0 else 0.0

    if not mechanic_rows:
        return {
            "total_jobs": total_jobs,
            "job_completion_rate": job_completion_rate,
            "avg_assignments_per_mechanic": 0.0,
            "avg_completed_per_mechanic": 0.0,
            "assignment_completion_rate": 0.0,
        }

    assigned = np.asarray([int(r["total_assignments"] or 0) for r in mechanic_rows], dtype=float)
    done = np.asarray([int(r["completed_jobs"] or 0) for r in mechanic_rows], dtype=float)
    total_assigned = float(np.sum(assigned))
    total_done = float(np.sum(done))
    return {
        "total_jobs": total_jobs,
        "job_completion_rate": job_completion_rate,
        "avg_assignments_per_mechanic": float(np.mean(assigned)),
        "avg_completed_per_mechanic": float(np.mean(done)),
        "assignment_completion_rate": float((total_done / total_assigned) * 100.0) if total_assigned > 0 else 0.0,
    }


def parts_consumption_to_dataframe(rows: Sequence) -> pd.DataFrame:
    """Convert pre-aggregated SQL parts consumption rows into a display DataFrame."""
    if not rows:
        return pd.DataFrame(columns=["Part Code", "Part Name", "Category", "Total Quantity", "Total Spend"])

    df = pd.DataFrame([dict(r) for r in rows])
    df["total_quantity"] = pd.to_numeric(df["total_quantity"], errors="coerce").fillna(0).astype(int)
    df["total_spend"] = df["total_spend"].apply(lambda v: float(v or 0))
    df["category"] = df["category"].fillna("Uncategorized")
    df = df.sort_values("total_quantity", ascending=False)
    return df.rename(
        columns={
            "part_code": "Part Code",
            "part_name": "Part Name",
            "category": "Category",
            "total_quantity": "Total Quantity",
            "total_spend": "Total Spend",
        }
    )


def aggregate_parts_consumption(job_cards: Sequence, get_parts_history_fn) -> pd.DataFrame:
    """Aggregate real spare-parts usage across job cards using Pandas without extra SQL queries."""
    records = []
    for job in job_cards or []:
        job_id = job[0] if not isinstance(job, Mapping) else job["job_id"]
        try:
            used = get_parts_history_fn(int(job_id))
        except Exception:
            continue
        for item in used or []:
            records.append(dict(item))

    if not records:
        return pd.DataFrame(columns=["Part Code", "Part Name", "Category", "Total Quantity", "Total Spend"])

    df = pd.DataFrame(records)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["total_price_num"] = df["total_price"].apply(lambda v: float(v or 0))
    df["category"] = df["category"].fillna("Uncategorized")

    grouped = (
        df.groupby(["part_code", "part_name", "category"], as_index=False)
        .agg(total_quantity=("quantity", "sum"), total_spend=("total_price_num", "sum"))
        .sort_values("total_quantity", ascending=False)
    )
    grouped = grouped.rename(
        columns={
            "part_code": "Part Code",
            "part_name": "Part Name",
            "category": "Category",
            "total_quantity": "Total Quantity",
            "total_spend": "Total Spend",
        }
    )
    return grouped


def build_chart_counts(
    rows,
    key_field: str,
    value_field: str,
    fallback_label: str = "Unspecified",
) -> dict[str, int]:
    """Convert report rows into a dict of string labels to integer counts."""
    return {
        str(row[key_field] or fallback_label): int(row[value_field] or 0)
        for row in rows
    }


def build_float_series(rows, key_field: str, value_field: str) -> dict[str, float]:
    """Convert report rows into a dict of string labels to float values for charts."""
    return {
        str(row[key_field]): float(row[value_field] or 0)
        for row in rows
    }


def generate_invoice_pdf(invoice: Mapping, job_details: Mapping | None = None) -> bytes:
    """Render an itemized invoice summary into a downloadable PDF byte stream using Pillow."""
    width, height = 1240, 1754
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 38)
        font_heading = ImageFont.truetype("arialbd.ttf", 24)
        font_bold = ImageFont.truetype("arialbd.ttf", 21)
        font_regular = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font_title = ImageFont.load_default()
        font_heading = ImageFont.load_default()
        font_bold = ImageFont.load_default()
        font_regular = ImageFont.load_default()

    def _pdf_money(val, show_neg=False):
        return format_currency(val, show_negative=show_neg).replace("₹", "INR ")

    navy = (11, 17, 32)
    muted = (100, 116, 139)
    border = (203, 213, 225)
    accent = (59, 130, 246)

    draw.rectangle((0, 0, width, 150), fill=navy)
    draw.text((70, 38), "AutoCare Vehicle Service Centre", fill=(255, 255, 255), font=font_title)
    draw.text((70, 92), "TAX INVOICE & BILLING SUMMARY", fill=(191, 219, 254), font=font_regular)

    y = 195
    draw.text((70, y), f"Invoice Number: {format_null(invoice.get('invoice_number'))}", fill=navy, font=font_heading)
    draw.text((780, y), f"Payment Status: {format_status(invoice.get('payment_status'))}", fill=accent, font=font_heading)
    y += 50

    meta_rows = [
        ("Invoice ID", str(format_null(invoice.get("invoice_id")))),
        ("Job ID", str(format_null(invoice.get("job_id")))),
        ("Invoice Date", format_date(invoice.get("invoice_date"))),
        ("Due Date", format_date(invoice.get("due_date"))),
    ]
    if job_details:
        meta_rows.extend([
            ("Job Number", str(format_null(job_details.get("job_number")))),
            ("Customer", str(format_null(job_details.get("customer_name")))),
            ("Vehicle", f"{format_null(job_details.get('registration_number'))} ({format_null(job_details.get('make'))} {format_null(job_details.get('model'))})"),
        ])

    for label, val in meta_rows:
        draw.text((70, y), f"{label}:", fill=muted, font=font_bold)
        draw.text((310, y), val, fill=navy, font=font_regular)
        y += 38

    y += 25
    draw.line((70, y, width - 70, y), fill=border, width=2)
    y += 30
    draw.text((70, y), "Cost Breakdown", fill=navy, font=font_heading)
    y += 45

    draw.rectangle((70, y, width - 70, y + 48), fill=(241, 245, 249))
    draw.text((90, y + 12), "Charge Component", fill=navy, font=font_bold)
    draw.text((920, y + 12), "Amount", fill=navy, font=font_bold)
    y += 62

    cost_rows = [
        ("Labour", _pdf_money(invoice.get("labour_cost"))),
        ("Parts", _pdf_money(invoice.get("parts_cost"))),
        ("Other Charges", _pdf_money(invoice.get("other_charges"))),
        ("Tax", _pdf_money(invoice.get("tax_amount"))),
        ("Discount", _pdf_money(invoice.get("discount"), show_neg=True)),
    ]
    for label, val in cost_rows:
        draw.text((90, y), label, fill=navy, font=font_regular)
        draw.text((920, y), val, fill=navy, font=font_regular)
        y += 42
        draw.line((70, y - 6, width - 70, y - 6), fill=(226, 232, 240), width=1)

    y += 14
    draw.rectangle((70, y, width - 70, y + 58), fill=(239, 246, 255), outline=accent, width=2)
    draw.text((90, y + 16), "Grand Total", fill=navy, font=font_heading)
    draw.text((920, y + 16), _pdf_money(invoice.get("grand_total")), fill=accent, font=font_heading)
    y += 95

    notes_text = format_null(invoice.get("notes"))
    draw.text((70, y), "Notes:", fill=muted, font=font_bold)
    draw.text((180, y), str(notes_text), fill=navy, font=font_regular)

    draw.line((70, height - 110, width - 70, height - 110), fill=border, width=1)
    draw.text((70, height - 85), "Generated by AutoCare Vehicle Service Centre Management", fill=muted, font=font_regular)

    buf = BytesIO()
    img.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()
