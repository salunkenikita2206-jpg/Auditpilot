"""Schema, accounting reconciliation, and distribution tests for Phase 1 dataset."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
import statistics

import pandas as pd

from auditpilot.data_gen.config import (
    CHART_OF_ACCOUNTS,
    FY_END,
    FY_START,
    REQUIRED_LEDGER_COLUMNS,
    TOTAL_EMPLOYEES,
    TOTAL_LEDGER_ENTRIES,
    TOTAL_VENDORS,
)

DATA_DIR = Path("data")
EVAL_DIR = Path("eval")


def test_required_files_exist_and_ground_truth_is_isolated() -> None:
    expected_data_files = {
        "ledger.csv",
        "vendors.csv",
        "employees.csv",
        "trial_balance.csv",
        "financials.csv",
        "policy.md",
    }
    actual_data_files = {p.name for p in DATA_DIR.iterdir() if p.is_file()}
    assert expected_data_files.issubset(actual_data_files)
    assert "ground_truth.csv" not in actual_data_files
    assert (EVAL_DIR / "ground_truth.csv").is_file()


def test_entity_and_ledger_counts_and_columns() -> None:
    employees = pd.read_csv(DATA_DIR / "employees.csv", dtype=str)
    vendors = pd.read_csv(DATA_DIR / "vendors.csv", dtype=str)
    ledger = pd.read_csv(DATA_DIR / "ledger.csv", dtype={"vendor_id": str, "account_code": str})
    financials = pd.read_csv(DATA_DIR / "financials.csv")
    trial_balance = pd.read_csv(DATA_DIR / "trial_balance.csv", dtype={"account_code": str})

    assert len(employees) == TOTAL_EMPLOYEES
    assert len(vendors) == TOTAL_VENDORS
    assert len(ledger) == TOTAL_LEDGER_ENTRIES
    assert len(financials) == 12
    assert len(trial_balance) == len(CHART_OF_ACCOUNTS)

    for col in REQUIRED_LEDGER_COLUMNS:
        assert col in ledger.columns
    assert {"debit", "credit", "debit_account_code", "credit_account_code"}.issubset(ledger.columns)

    # Ensure no evaluation label columns leak into ledger.csv
    for forbidden in ("anomaly_type", "is_anomaly", "group_id", "severity"):
        assert forbidden not in ledger.columns

    assert ledger["entry_id"].is_unique
    parsed_dates = [date.fromisoformat(d) for d in ledger["date"]]
    assert all(FY_START <= d <= FY_END for d in parsed_dates)


def test_trial_balance_and_financials_reconciliation() -> None:
    with (DATA_DIR / "ledger.csv").open(encoding="utf-8") as fh:
        ledger_rows = list(csv.DictReader(fh))
    with (DATA_DIR / "trial_balance.csv").open(encoding="utf-8") as fh:
        tb_rows = list(csv.DictReader(fh))
    with (DATA_DIR / "financials.csv").open(encoding="utf-8") as fh:
        fin_rows = list(csv.DictReader(fh))

    open_dr = sum(Decimal(r["opening_debit"]) for r in tb_rows)
    open_cr = sum(Decimal(r["opening_credit"]) for r in tb_rows)
    assert open_dr == open_cr

    ledger_dr_by_acct: dict[str, Decimal] = {}
    ledger_cr_by_acct: dict[str, Decimal] = {}
    for r in ledger_rows:
        da = r["debit_account_code"]
        ca = r["credit_account_code"]
        ledger_dr_by_acct[da] = ledger_dr_by_acct.get(da, Decimal("0")) + Decimal(r["debit"])
        ledger_cr_by_acct[ca] = ledger_cr_by_acct.get(ca, Decimal("0")) + Decimal(r["credit"])

    for tb in tb_rows:
        code = tb["account_code"]
        assert Decimal(tb["period_debit"]) == ledger_dr_by_acct.get(code, Decimal("0"))
        assert Decimal(tb["period_credit"]) == ledger_cr_by_acct.get(code, Decimal("0"))

    assert sum(int(r["transaction_count"]) for r in fin_rows) == TOTAL_LEDGER_ENTRIES
    expected_months = [
        "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
        "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
    ]
    assert [r["fiscal_month"] for r in fin_rows] == expected_months


def test_amounts_are_right_skewed_lognormal_like() -> None:
    ledger = pd.read_csv(DATA_DIR / "ledger.csv")
    vendor_amounts = ledger.loc[ledger["transaction_type"] == "VENDOR_PAYMENT", "amount_inr"].tolist()
    assert statistics.mean(vendor_amounts) > statistics.median(vendor_amounts)
    assert min(vendor_amounts) > 0
