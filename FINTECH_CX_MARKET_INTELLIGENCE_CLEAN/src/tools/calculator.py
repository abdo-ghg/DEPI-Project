"""Deterministic Python Decimal Financial Calculator (ODP-006 Option A)."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

TWO_PLACES = Decimal("0.01")


def _round2(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate(
    calculation_type: str,
    principal_egp: float | int | str | None = None,
    annual_rate_percent: float | int | str | None = None,
    months: int | None = None,
    installment_amount: float | int | str | None = None,
    count: int | None = None,
) -> dict[str, Any]:
    """Execute deterministic financial calculations using Python Decimal.

    Supported types:
    - simple_flat_rate: principal + principal * (annual_rate_percent / 100) * (months / 12)
    - installment_multiplication: installment_amount * count

    Unsupported types (early_repayment_penalty, reducing_balance, daily_accrual, reconciled_schedule):
    Explicitly refused with UNSUPPORTED_OR_UNCONFIGURED_FORMULA.
    """
    if calculation_type == "installment_multiplication":
        if installment_amount is None or count is None or count <= 0:
            return {
                "calculation_success": False,
                "error_code": "INVALID_OR_MISSING_INPUTS",
                "message": "installment_amount and positive count are required.",
            }
        amt = Decimal(str(installment_amount))
        cnt = Decimal(str(count))
        if amt < 0:
            return {
                "calculation_success": False,
                "error_code": "INVALID_OR_MISSING_INPUTS",
                "message": "installment_amount cannot be negative.",
            }
        total = _round2(amt * cnt)
        return {
            "calculation_success": True,
            "calculation_type": "installment_multiplication",
            "exact_total_egp": str(total),
            "indicative_monthly_egp": str(_round2(amt)),
            "rounded_installments_sum_egp": str(total),
            "rounding_difference_egp": "0.00",
            "formula_used": "installment_amount * count",
            "assumptions": ["Deterministic multiplication using exact Decimal values."],
        }

    if calculation_type == "simple_flat_rate":
        if principal_egp is None or annual_rate_percent is None or months is None or months <= 0:
            return {
                "calculation_success": False,
                "error_code": "INVALID_OR_MISSING_INPUTS",
                "message": "principal_egp, annual_rate_percent, and positive months are required.",
            }
        principal = Decimal(str(principal_egp))
        rate = Decimal(str(annual_rate_percent))
        m = Decimal(str(months))
        if principal < 0 or rate < 0:
            return {
                "calculation_success": False,
                "error_code": "INVALID_OR_MISSING_INPUTS",
                "message": "principal_egp and annual_rate_percent cannot be negative.",
            }

        raw_total = principal + (principal * (rate / Decimal("100")) * (m / Decimal("12")))
        exact_total = _round2(raw_total)
        indicative_monthly = _round2(exact_total / m)
        rounded_sum = _round2(indicative_monthly * m)
        rounding_diff = _round2(exact_total - rounded_sum)

        assumptions = [
            "Simple flat-rate illustrative formula only; rounded HALF_UP to 0.01 EGP.",
            "Indicative monthly installment is not a fully reconciled amortization schedule.",
        ]
        if rounding_diff != Decimal("0.00"):
            assumptions.append(
                f"Rounding disclosure: {months} indicative monthly installments of {indicative_monthly} EGP "
                f"sum to {rounded_sum} EGP (rounding difference of {rounding_diff} EGP vs. exact total {exact_total} EGP)."
            )

        return {
            "calculation_success": True,
            "calculation_type": "simple_flat_rate",
            "exact_total_egp": str(exact_total),
            "indicative_monthly_egp": str(indicative_monthly),
            "rounded_installments_sum_egp": str(rounded_sum),
            "rounding_difference_egp": str(rounding_diff),
            "formula_used": "principal + principal * (annual_rate_percent / 100) * (months / 12)",
            "assumptions": assumptions,
        }

    return {
        "calculation_success": False,
        "error_code": "UNSUPPORTED_OR_UNCONFIGURED_FORMULA",
        "message": f"Calculation type '{calculation_type}' is not configured or requires business formula approval.",
    }
