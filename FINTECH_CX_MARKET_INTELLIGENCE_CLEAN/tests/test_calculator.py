"""Unit tests for deterministic Python Decimal Financial Calculator (ODP-006)."""

from src.tools.calculator import calculate


def test_calc_01_zero_interest():
    res = calculate("simple_flat_rate", principal_egp=12000, annual_rate_percent=0, months=12)
    assert res["calculation_success"] is True
    assert res["exact_total_egp"] == "12000.00"
    assert res["indicative_monthly_egp"] == "1000.00"
    assert res["rounding_difference_egp"] == "0.00"


def test_calc_02_simple_flat_12_percent():
    res = calculate("simple_flat_rate", principal_egp=12000, annual_rate_percent=12, months=12)
    assert res["calculation_success"] is True
    assert res["exact_total_egp"] == "13440.00"
    assert res["indicative_monthly_egp"] == "1120.00"


def test_calc_03_rounding_difference_disclosure():
    res = calculate("simple_flat_rate", principal_egp=10000, annual_rate_percent=10, months=10)
    assert res["calculation_success"] is True
    assert res["exact_total_egp"] == "10833.33"
    assert res["indicative_monthly_egp"] == "1083.33"
    assert res["rounded_installments_sum_egp"] == "10833.30"
    assert res["rounding_difference_egp"] == "0.03"
    assert any("10833.30" in a and "0.03" in a for a in res["assumptions"])


def test_eval_05_installment_multiplication():
    res = calculate("installment_multiplication", installment_amount=1250, count=6)
    assert res["calculation_success"] is True
    assert res["exact_total_egp"] == "7500.00"


def test_unsupported_early_repayment_penalty_refused():
    res = calculate("early_repayment_penalty", principal_egp=10000)
    assert res["calculation_success"] is False
    assert res["error_code"] == "UNSUPPORTED_OR_UNCONFIGURED_FORMULA"
