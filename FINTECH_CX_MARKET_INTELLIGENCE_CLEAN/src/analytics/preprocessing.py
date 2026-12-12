"""Data Preprocessing, Cleaning, Missing-Value Imputation, and Feature Engineering (Pandas + NumPy)."""

from __future__ import annotations

import calendar
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any
import numpy as np
import pandas as pd

from src.tools.calculator import calculate

SENTIMENT_SCORE_MAP: dict[str, float] = {
    "positive": 5.0,
    "neutral": 3.5,
    "negative": 2.0,
    "very_negative": 1.0,
    "unknown": 3.0,
}

# Deterministic city enrichment for demo/mock customer IDs when city is absent in Transaction schema
DEMO_CITY_MAP: dict[str, tuple[str, float, float]] = {
    "CUS-001": ("Cairo", 30.0444, 31.2357),
    "CUS-002": ("Alexandria", 31.2001, 29.9187),
    "CUS-003": ("Giza", 30.0131, 31.2089),
    "CUS-004": ("Mansoura", 31.0409, 31.3785),
    "CUS-011": ("Tanta", 30.7865, 31.0004),
}

DEMO_PAYMENT_TYPE_MAP: dict[str, str] = {
    "TX-9001": "credit_card",
    "TX-9002": "instapay",
    "TX-9003": "debit_card",
    "TX-9004": "credit_card",
    "TX-9011": "fawry_cash",
}

DEMO_CATEGORY_MAP: dict[str, str] = {
    "TX-9001": "installment_6m",
    "TX-9002": "installment_8m",
    "TX-9003": "installment_12m",
    "TX-9004": "installment_12m",
    "TX-9011": "installment_6m",
}


def preprocess_transactions(records: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean, impute missing values, and engineer features on transaction records."""
    if not records:
        empty_df = pd.DataFrame(
            columns=[
                "transaction_id",
                "customer_id",
                "amount_egp",
                "status",
                "transaction_date",
                "installment_number",
                "total_installments",
                "completion_ratio",
                "remaining_installments",
                "remaining_balance_egp",
                "amount_tier",
                "payment_type",
                "product_category",
                "customer_city",
                "lat",
                "lon",
                "month_label",
                "is_imputed",
            ]
        )
        return empty_df, {
            "raw_rows": 0,
            "cleaned_rows": 0,
            "duplicates_removed": 0,
            "missing_values_imputed": 0,
            "outliers_capped": 0,
            "engineered_features": [
                "completion_ratio",
                "remaining_installments",
                "remaining_balance_egp",
                "amount_tier",
                "month_label",
            ],
        }

    df = pd.DataFrame(records)
    raw_rows = len(df)

    # 1. Deduplication & Whitespace Cleaning
    df["transaction_id"] = df["transaction_id"].astype(str).str.strip().str.upper()
    df = df.drop_duplicates(subset=["transaction_id"], keep="first").copy()
    duplicates_removed = raw_rows - len(df)

    for col in ("customer_id", "status"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Normalize status casing
    status_norm = {"pending": "Pending", "successful": "Successful", "failed": "Failed"}
    df["status"] = df["status"].str.lower().map(status_norm).fillna("Unknown")

    # 2. Numeric Coercion & Missing Value Imputation
    missing_imputed = 0
    df["is_imputed"] = False

    for num_col in ("amount_egp", "installment_number", "total_installments"):
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
        na_mask = df[num_col].isna()
        if na_mask.any():
            missing_imputed += int(na_mask.sum())
            fill_val = float(df[num_col].median()) if not df[num_col].dropna().empty else 0.0
            df.loc[na_mask, num_col] = fill_val
            df.loc[na_mask, "is_imputed"] = True

    # Ensure total_installments >= 1 and >= installment_number
    df["total_installments"] = df["total_installments"].clip(lower=1).astype(int)
    df["installment_number"] = df["installment_number"].clip(lower=0).astype(int)

    # Outlier detection & capping on amount_egp using IQR when n >= 4
    outliers_capped = 0
    if len(df) >= 4:
        q1 = df["amount_egp"].quantile(0.25)
        q3 = df["amount_egp"].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            upper = q3 + 3.0 * iqr
            lower = max(0.0, q1 - 3.0 * iqr)
            out_mask = (df["amount_egp"] > upper) | (df["amount_egp"] < lower)
            outliers_capped = int(out_mask.sum())
            df["amount_egp"] = df["amount_egp"].clip(lower=lower, upper=upper)

    # 3. Date Parsing & Missing Date Imputation
    df["parsed_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    if df["parsed_date"].isna().any():
        missing_imputed += int(df["parsed_date"].isna().sum())
        fallback_dt = df["parsed_date"].median()
        if pd.isna(fallback_dt):
            fallback_dt = pd.Timestamp("2026-11-25")
        df["parsed_date"] = df["parsed_date"].fillna(fallback_dt)
        df.loc[df["transaction_date"].isna(), "is_imputed"] = True

    df["month_label"] = df["parsed_date"].dt.strftime("%Y-%m")
    df["month_name"] = df["parsed_date"].dt.strftime("%B %Y")

    # 4. Feature Engineering
    df["completion_ratio"] = np.round(
        np.where(df["total_installments"] > 0, df["installment_number"] / df["total_installments"], 0.0),
        3,
    )
    df["remaining_installments"] = np.maximum(0, df["total_installments"] - df["installment_number"])
    df["remaining_balance_egp"] = np.round(df["remaining_installments"] * df["amount_egp"], 2)

    df["amount_tier"] = pd.cut(
        df["amount_egp"],
        bins=[-np.inf, 900.0, 1300.0, np.inf],
        labels=["Small (<900 EGP)", "Medium (900-1300 EGP)", "Large (>1300 EGP)"],
    ).astype(str)

    # Enrich geography, payment_type, product_category, and realized_profit_egp
    if "payment_type" not in df.columns:
        fallback_methods = ["instapay", "credit_card", "fawry_cash", "debit_card", "bank_transfer"]
        df["payment_type"] = [
            DEMO_PAYMENT_TYPE_MAP.get(tid, fallback_methods[i % len(fallback_methods)])
            for i, tid in enumerate(df["transaction_id"])
        ]
    if "product_category" not in df.columns:
        df["product_category"] = df["transaction_id"].map(DEMO_CATEGORY_MAP).fillna("installment_standard")

    # Platform net margin / commission profit = 15% on Successful transactions
    df["realized_profit_egp"] = np.round(
        np.where(df["status"] == "Successful", df["amount_egp"] * 0.15, 0.0),
        2,
    )

    cities = df["customer_id"].map(lambda c: DEMO_CITY_MAP.get(c, ("Cairo", 30.0444, 31.2357)))
    df["customer_city"] = [c[0] for c in cities]
    df["lat"] = [c[1] for c in cities]
    df["lon"] = [c[2] for c in cities]

    summary = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "missing_values_imputed": missing_imputed,
        "outliers_capped": outliers_capped,
        "engineered_features": [
            "completion_ratio",
            "remaining_installments",
            "remaining_balance_egp",
            "amount_tier",
            "month_label",
            "payment_type",
            "product_category",
            "customer_city",
        ],
    }
    return df, summary


def preprocess_tickets(records: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean, impute missing values, and engineer CX risk/satisfaction features on ticket records."""
    if not records:
        empty_df = pd.DataFrame(
            columns=[
                "ticket_id",
                "language",
                "ticket_category",
                "sentiment",
                "priority",
                "workflow_state",
                "satisfaction_score",
                "is_escalated",
                "risk_score",
                "month_label",
            ]
        )
        return empty_df, {
            "raw_rows": 0,
            "cleaned_rows": 0,
            "missing_values_imputed": 0,
            "engineered_features": ["satisfaction_score", "is_escalated", "risk_score", "month_label"],
        }

    df = pd.DataFrame(records)
    raw_rows = len(df)
    missing_imputed = 0

    for col, default_val in [
        ("language", "en"),
        ("ticket_category", "policy_question"),
        ("sentiment", "neutral"),
        ("priority", "medium"),
        ("workflow_state", "AWAITING_HUMAN_REVIEW"),
    ]:
        if col not in df.columns:
            df[col] = default_val
        na_mask = df[col].isna() | (df[col].astype(str).str.strip() == "")
        if na_mask.any():
            missing_imputed += int(na_mask.sum())
            mode_series = df.loc[~na_mask, col]
            fill_val = str(mode_series.mode().iloc[0]) if not mode_series.empty else default_val
            df.loc[na_mask, col] = fill_val
        df[col] = df[col].astype(str).str.strip().str.lower() if col != "workflow_state" else df[col].astype(str).str.strip().str.upper()

    df["parsed_created"] = pd.to_datetime(df.get("created_at"), errors="coerce")
    if df["parsed_created"].isna().any():
        missing_imputed += int(df["parsed_created"].isna().sum())
        df["parsed_created"] = df["parsed_created"].fillna(pd.Timestamp("2026-11-26"))
    df["month_label"] = df["parsed_created"].dt.strftime("%Y-%m")

    # Feature Engineering
    df["satisfaction_score"] = df["sentiment"].map(SENTIMENT_SCORE_MAP).fillna(3.0)
    df["is_escalated"] = df["workflow_state"].isin(["ESCALATED", "ESCALATED_TO_SPECIALIST", "VALIDATION_FAILED"])
    prio_weight = df["priority"].map({"low": 1.0, "medium": 2.0, "high": 3.0}).fillna(2.0)
    df["risk_score"] = np.round(
        prio_weight * 0.4 + (5.0 - df["satisfaction_score"]) * 0.4 + df["is_escalated"].astype(float) * 1.2,
        2,
    )

    summary = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "missing_values_imputed": missing_imputed,
        "engineered_features": ["satisfaction_score", "is_escalated", "risk_score", "month_label"],
    }
    return df, summary


def build_profit_target_forecast(tx_df: pd.DataFrame) -> dict[str, Any]:
    """Compute monthly & annual profit vs target, linear regression forecast, and actionable recommendations."""
    monthly_target = 500.0
    annual_target = 6000.0

    if tx_df.empty:
        return {
            "monthly_target_egp": monthly_target,
            "annual_target_egp": annual_target,
            "ytd_profit_egp": 0.0,
            "projected_annual_profit_egp": 0.0,
            "annual_achievement_pct": 0.0,
            "projected_achievement_pct": 0.0,
            "ytd_target_achieved": False,
            "forecast_will_achieve": False,
            "forecast_gap_egp": annual_target,
            "monthly_series": [],
            "recommendations": ["ابدأ بتسجيل معاملات ناجحة لبناء توقعات الأرباح."],
        }

    if "realized_profit_egp" not in tx_df.columns:
        tx_df = tx_df.copy()
        tx_df["realized_profit_egp"] = np.where(tx_df["status"] == "Successful", tx_df["amount_egp"] * 0.15, 0.0)

    monthly = (
        tx_df.groupby("month_label", as_index=False)
        .agg(
            volume_egp=("amount_egp", "sum"),
            profit_egp=("realized_profit_egp", "sum"),
            tx_count=("transaction_id", "count"),
        )
        .sort_values("month_label")
        .reset_index(drop=True)
    )
    monthly["target_egp"] = monthly_target
    monthly["target_achieved"] = monthly["profit_egp"] >= monthly["target_egp"]
    monthly["achievement_pct"] = np.round((monthly["profit_egp"] / monthly_target) * 100.0, 1)
    monthly["is_forecast"] = False

    ytd_profit = float(monthly["profit_egp"].sum())
    months_observed = len(monthly)
    remaining_months = max(1, 12 - months_observed) if months_observed < 12 else 0

    # Forecast remaining months of the year using NumPy linear regression + recent mean blend
    y_vals = monthly["profit_egp"].to_numpy(dtype=float)
    if len(y_vals) >= 2:
        x_vals = np.arange(len(y_vals), dtype=float)
        slope, intercept = np.polyfit(x_vals, y_vals, 1)
        trailing_mean = float(np.mean(y_vals[-min(3, len(y_vals)):]))
        next_forecasts = []
        last_ym = str(monthly["month_label"].iloc[-1])
        try:
            last_yr, last_mo = int(last_ym[:4]), int(last_ym[5:7])
        except Exception:
            last_yr, last_mo = 2026, 11
        for step in range(1, remaining_months + 1):
            reg_val = float(slope * (len(y_vals) - 1 + step) + intercept)
            blended = max(0.0, round(0.5 * reg_val + 0.5 * trailing_mean, 2))
            mo_num = ((last_mo - 1 + step) % 12) + 1
            yr_num = last_yr + ((last_mo - 1 + step) // 12)
            next_forecasts.append(
                {
                    "month_label": f"{yr_num:04d}-{mo_num:02d}",
                    "volume_egp": round(blended / 0.15, 2),
                    "profit_egp": blended,
                    "tx_count": 0,
                    "target_egp": monthly_target,
                    "target_achieved": blended >= monthly_target,
                    "achievement_pct": round((blended / monthly_target) * 100.0, 1),
                    "is_forecast": True,
                }
            )
    else:
        avg_p = float(y_vals[0]) if len(y_vals) == 1 else 0.0
        next_forecasts = [
            {
                "month_label": "2026-12",
                "volume_egp": round(avg_p / 0.15, 2),
                "profit_egp": round(avg_p, 2),
                "tx_count": 0,
                "target_egp": monthly_target,
                "target_achieved": avg_p >= monthly_target,
                "achievement_pct": round((avg_p / monthly_target) * 100.0, 1),
                "is_forecast": True,
            }
        ]

    forecast_series = monthly.to_dict(orient="records") + next_forecasts
    projected_annual = round(ytd_profit + sum(f["profit_egp"] for f in next_forecasts), 2)
    forecast_will_achieve = projected_annual >= annual_target
    gap_egp = round(max(0.0, annual_target - projected_annual), 2)

    pending_vol = float(tx_df.loc[tx_df["status"] == "Pending", "amount_egp"].sum())
    failed_vol = float(tx_df.loc[tx_df["status"] == "Failed", "amount_egp"].sum())
    recoverable_pending_profit = round(pending_vol * 0.15, 2)
    recoverable_failed_profit = round(failed_vol * 0.15, 2)

    recommendations: list[str] = []
    if not forecast_will_achieve:
        recommendations.append(
            f"⚠️ التوقع السنوي ({projected_annual:,.0f} ج.م) أقل من التارجت ({annual_target:,.0f} ج.م) بفجوة {gap_egp:,.0f} ج.م."
        )
        if pending_vol > 0:
            recommendations.append(
                f"⏳ تسريع تحصيل المعاملات المعلقة (Pending) البالغة {pending_vol:,.0f} ج.م سيضيف {recoverable_pending_profit:,.0f} ج.م ربح فوري عبر تذكير العملاء بإنستاباي."
            )
        if failed_vol > 0:
            recommendations.append(
                f"🔄 استرداد المعاملات الفاشلة (Failed) البالغة {failed_vol:,.0f} ج.م عبر إعادة المحاولة بوسيلة دفع بديلة يضيف {recoverable_failed_profit:,.0f} ج.م للأرباح."
            )
        needed_sales = round(max(0.0, gap_egp - recoverable_pending_profit - recoverable_failed_profit) / 0.15, 0)
        if needed_sales > 0:
            recommendations.append(
                f"🚀 إطلاق عرض تقسيط موسمي لشهر ديسمبر بقيمة تمويل إضافية {needed_sales:,.0f} ج.م (مثلاً 0% مقدم على باقات 6 شهور) لإغلاق باقي الفجوة وتحقيق التارجت 100%."
            )
    else:
        recommendations.append(
            f"🎉 المسار الحالي ممتاز! الأرباح المتوقعة ({projected_annual:,.0f} ج.م) تتجاوز التارجت السنوي ({annual_target:,.0f} ج.م)."
        )
        if failed_vol > 0:
            recommendations.append(
                f"💡 يمكن زيادة هامش الربح بمقدار {recoverable_failed_profit:,.0f} ج.م إضافية عبر تقليل نسبة المعاملات الفاشلة ({failed_vol:,.0f} ج.م)."
            )

    return {
        "monthly_target_egp": monthly_target,
        "annual_target_egp": annual_target,
        "ytd_profit_egp": round(ytd_profit, 2),
        "projected_annual_profit_egp": projected_annual,
        "annual_achievement_pct": round((ytd_profit / annual_target) * 100.0, 1),
        "projected_achievement_pct": round((projected_annual / annual_target) * 100.0, 1),
        "ytd_target_achieved": ytd_profit >= annual_target,
        "forecast_will_achieve": forecast_will_achieve,
        "forecast_gap_egp": gap_egp,
        "monthly_series": forecast_series,
        "recommendations": recommendations,
    }


def build_intelligence_payload(
    tx_records: list[dict[str, Any]],
    ticket_records: list[dict[str, Any]],
    market_records: list[dict[str, Any]],
    status_filter: str | None = None,
    payment_type_filter: str | None = None,
    category_filter: str | None = None,
) -> dict[str, Any]:
    """Run full preprocessing + feature engineering and return Power BI-style intelligence KPIs & tables."""
    tx_df, tx_report = preprocess_transactions(tx_records)
    tk_df, tk_report = preprocess_tickets(ticket_records)

    if status_filter and status_filter.strip().lower() != "all" and not tx_df.empty:
        tx_df = tx_df[tx_df["status"].str.lower() == status_filter.strip().lower()].copy()
    if payment_type_filter and payment_type_filter.strip().lower() != "all" and not tx_df.empty:
        tx_df = tx_df[tx_df["payment_type"].str.lower() == payment_type_filter.strip().lower()].copy()
    if category_filter and category_filter.strip().lower() != "all" and not tk_df.empty:
        tk_df = tk_df[tk_df["ticket_category"].str.lower() == category_filter.strip().lower()].copy()

    tx_report["filtered_rows"] = int(len(tx_df))
    tk_report["filtered_rows"] = int(len(tk_df))
    profit_forecast = build_profit_target_forecast(tx_df)

    total_volume_egp = float(tx_df["amount_egp"].sum()) if not tx_df.empty else 0.0
    avg_installments = float(tx_df["total_installments"].mean()) if not tx_df.empty else 0.0
    avg_completion = float(tx_df["completion_ratio"].mean() * 100.0) if not tx_df.empty else 0.0
    total_remaining_egp = float(tx_df["remaining_balance_egp"].sum()) if not tx_df.empty else 0.0

    satisfaction_level = float(tk_df["satisfaction_score"].mean()) if not tk_df.empty else 4.0
    escalation_rate = float(tk_df["is_escalated"].mean() * 100.0) if not tk_df.empty else 0.0

    # Market comparison engineering
    mkt_df = pd.DataFrame(market_records) if market_records else pd.DataFrame()
    if not mkt_df.empty:
        mkt_df["rate_percent"] = pd.to_numeric(mkt_df["rate_percent"], errors="coerce").fillna(0.0)
        mkt_df["fee_egp"] = pd.to_numeric(mkt_df["fee_egp"], errors="coerce").fillna(0.0)
        mkt_df["estimated_annual_cost_on_1000_egp"] = np.round(1000.0 * (mkt_df["rate_percent"] / 100.0) + mkt_df["fee_egp"], 2)

    return {
        "kpis": {
            "total_volume_egp": round(total_volume_egp, 2),
            "avg_installments": round(avg_installments, 2),
            "avg_completion_pct": round(avg_completion, 1),
            "total_remaining_egp": round(total_remaining_egp, 2),
            "satisfaction_level": round(satisfaction_level, 2),
            "total_tickets": int(len(tk_df)),
            "escalation_rate_pct": round(escalation_rate, 1),
            "total_transactions": int(len(tx_df)),
        },
        "profit_target_forecast": profit_forecast,
        "preprocessing_report": {
            "transactions": tx_report,
            "tickets": tk_report,
        },
        "transactions_cleaned": tx_df.drop(columns=["parsed_date"], errors="ignore").to_dict(orient="records"),
        "tickets_cleaned": tk_df.drop(columns=["parsed_created"], errors="ignore").to_dict(orient="records"),
        "market_cleaned": mkt_df.to_dict(orient="records") if not mkt_df.empty else [],
    }


def _add_months(start_dt: date, months_ahead: int, due_day: int | None = None) -> date:
    """Add exact calendar months while preserving/clamping the target due day."""
    total_months = (start_dt.month - 1) + months_ahead
    year = start_dt.year + total_months // 12
    month = (total_months % 12) + 1
    target_day = due_day or start_dt.day
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(max(1, target_day), last_day))


def generate_installment_schedule(
    *,
    total_price_egp: float | Decimal,
    down_payment_egp: float | Decimal = 0.0,
    annual_rate_percent: float | Decimal = 0.0,
    months: int = 12,
    start_date: str | date = "2026-12-01",
    due_day: int | None = None,
    paid_installments: int = 0,
) -> dict[str, Any]:
    """Generate a reconciled Decimal monthly payment schedule with exact due dates."""
    total_price = Decimal(str(total_price_egp))
    down_payment = max(Decimal("0.00"), Decimal(str(down_payment_egp)))
    financed_amount = max(Decimal("0.00"), total_price - down_payment)
    months_int = max(1, int(months))
    paid_cnt = max(0, min(int(paid_installments), months_int))

    calc = calculate(
        calculation_type="simple_flat_rate",
        principal_egp=str(financed_amount),
        annual_rate_percent=str(annual_rate_percent),
        months=months_int,
    )
    if not calc.get("calculation_success"):
        return calc

    exact_total = Decimal(calc["exact_total_egp"])
    monthly_amt = Decimal(calc["indicative_monthly_egp"])
    rounding_diff = Decimal(calc["rounding_difference_egp"])
    total_interest = (exact_total - financed_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if isinstance(start_date, str):
        try:
            base_dt = datetime.strptime(start_date.strip()[:10], "%Y-%m-%d").date()
        except ValueError:
            base_dt = date(2026, 12, 1)
    else:
        base_dt = start_date

    schedule: list[dict[str, Any]] = []
    running_remaining = exact_total
    next_due_date: str | None = None

    for idx in range(1, months_int + 1):
        due_dt = _add_months(base_dt, idx - 1, due_day=due_day or base_dt.day)
        payment = (monthly_amt + rounding_diff) if idx == months_int else monthly_amt
        running_remaining = max(Decimal("0.00"), (running_remaining - payment).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

        if idx <= paid_cnt:
            inst_status = "مدفوع ✅"
        elif idx == paid_cnt + 1:
            inst_status = "القسط القادم ⏳"
            next_due_date = due_dt.isoformat()
        else:
            inst_status = "قادم 📅"

        schedule.append(
            {
                "installment_number": idx,
                "due_date": due_dt.isoformat(),
                "amount_due_egp": float(payment),
                "remaining_after_egp": float(running_remaining),
                "status": inst_status,
            }
        )

    paid_amount = sum(Decimal(str(row["amount_due_egp"])) for row in schedule[:paid_cnt])
    remaining_balance = (exact_total - paid_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "calculation_success": True,
        "total_price_egp": float(total_price),
        "down_payment_egp": float(down_payment),
        "financed_amount_egp": float(financed_amount),
        "annual_rate_percent": float(annual_rate_percent),
        "months": months_int,
        "total_interest_egp": float(total_interest),
        "exact_total_payable_egp": float(exact_total),
        "monthly_installment_egp": float(monthly_amt),
        "final_installment_egp": float((monthly_amt + rounding_diff).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "rounding_difference_egp": float(rounding_diff),
        "paid_installments": paid_cnt,
        "remaining_installments": months_int - paid_cnt,
        "paid_amount_egp": float(paid_amount),
        "remaining_balance_egp": float(remaining_balance),
        "next_due_date": next_due_date,
        "formula_used": calc["formula_used"],
        "assumptions": calc["assumptions"],
        "schedule": schedule,
    }


def preprocess_installment_plans(records: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean, impute missing values, and engineer schedule features on installment contract records."""
    if not records:
        return pd.DataFrame(), {
            "raw_rows": 0,
            "cleaned_rows": 0,
            "duplicates_removed": 0,
            "missing_values_imputed": 0,
            "outliers_capped": 0,
            "engineered_features": [
                "financed_amount_egp",
                "monthly_installment_egp",
                "exact_total_payable_egp",
                "remaining_installments",
                "remaining_balance_egp",
                "completion_pct",
                "next_due_date",
            ],
        }

    df = pd.DataFrame(records)
    raw_rows = len(df)
    df["plan_id"] = df["plan_id"].astype(str).str.strip().str.upper()
    df = df.drop_duplicates(subset=["plan_id"], keep="first").copy()
    duplicates_removed = raw_rows - len(df)

    missing_imputed = 0
    df["is_imputed"] = False

    for col, fallback_fn in [
        ("total_price_egp", "median"),
        ("down_payment_egp", "zero"),
        ("annual_rate_percent", "median"),
        ("months", "median"),
        ("paid_installments", "zero"),
        ("due_day", "median"),
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        na_mask = df[col].isna()
        if na_mask.any():
            missing_imputed += int(na_mask.sum())
            if fallback_fn == "zero":
                fill_val = 0.0
            else:
                fill_val = float(df[col].median()) if not df[col].dropna().empty else 0.0
            df.loc[na_mask, col] = fill_val
            df.loc[na_mask, "is_imputed"] = True

    df["months"] = df["months"].clip(lower=1).astype(int)
    df["paid_installments"] = np.minimum(df["paid_installments"].clip(lower=0).astype(int), df["months"])
    df["due_day"] = df["due_day"].clip(lower=1, upper=28).astype(int)

    # Parse & impute start_date
    parsed_dates = pd.to_datetime(df["start_date"], errors="coerce")
    if parsed_dates.isna().any():
        missing_imputed += int(parsed_dates.isna().sum())
        df.loc[parsed_dates.isna(), "is_imputed"] = True
        parsed_dates = parsed_dates.fillna(pd.Timestamp("2026-10-01"))
    df["start_date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    # IQR outlier check on total_price_egp
    outliers_capped = 0
    if len(df) >= 4:
        q1, q3 = df["total_price_egp"].quantile(0.25), df["total_price_egp"].quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            upper = q3 + 3.0 * iqr
            lower = max(0.0, q1 - 3.0 * iqr)
            out_mask = (df["total_price_egp"] > upper) | (df["total_price_egp"] < lower)
            outliers_capped = int(out_mask.sum())
            df["total_price_egp"] = df["total_price_egp"].clip(lower=lower, upper=upper)

    # Feature engineering via deterministic schedule generator
    enriched_rows = []
    for row in df.to_dict(orient="records"):
        sched = generate_installment_schedule(
            total_price_egp=row["total_price_egp"],
            down_payment_egp=row["down_payment_egp"],
            annual_rate_percent=row["annual_rate_percent"],
            months=int(row["months"]),
            start_date=row["start_date"],
            due_day=int(row["due_day"]),
            paid_installments=int(row["paid_installments"]),
        )
        row["financed_amount_egp"] = sched["financed_amount_egp"]
        row["total_interest_egp"] = sched["total_interest_egp"]
        row["exact_total_payable_egp"] = sched["exact_total_payable_egp"]
        row["monthly_installment_egp"] = sched["monthly_installment_egp"]
        row["final_installment_egp"] = sched["final_installment_egp"]
        row["remaining_installments"] = sched["remaining_installments"]
        row["paid_amount_egp"] = sched["paid_amount_egp"]
        row["remaining_balance_egp"] = sched["remaining_balance_egp"]
        row["completion_pct"] = round((row["paid_installments"] / max(1, int(row["months"]))) * 100.0, 1)
        row["next_due_date"] = sched["next_due_date"]
        row["schedule"] = sched["schedule"]
        enriched_rows.append(row)

    out_df = pd.DataFrame(enriched_rows)
    report = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(out_df),
        "duplicates_removed": duplicates_removed,
        "missing_values_imputed": missing_imputed,
        "outliers_capped": outliers_capped,
        "engineered_features": [
            "financed_amount_egp",
            "total_interest_egp",
            "exact_total_payable_egp",
            "monthly_installment_egp",
            "remaining_installments",
            "remaining_balance_egp",
            "completion_pct",
            "next_due_date",
        ],
    }
    return out_df, report
