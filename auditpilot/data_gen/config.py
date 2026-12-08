"""Configuration, constants, and chart of accounts for FY 2025-26 dataset."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

SEED: int = 42

COMPANY_NAME: str = "Meridian Precision Systems Pvt. Ltd."
COMPANY_CITY: str = "Bengaluru, Karnataka"
CURRENCY: str = "INR"

FY_START: date = date(2025, 4, 1)
FY_END: date = date(2026, 3, 31)

TOTAL_EMPLOYEES: int = 40
TOTAL_VENDORS: int = 120
TOTAL_LEDGER_ENTRIES: int = 6000

SPLIT_THRESHOLD_INR: float = 50000.0
TRIAL_BALANCE_GAP_INR: float = 25000.0

ANOMALY_COUNTS: dict[str, int] = {
    "duplicate_payment": 20,      # 10 pairs (original + duplicate)
    "split_transaction": 18,      # 6 groups x 3 transactions
    "ghost_vendor": 15,           # 5 ghost vendors x 3 transactions
    "shared_bank_account": 9,     # 3 vendor-employee pairs x 3 transactions
    "self_approved": 8,           # 8 self-approved entries
    "sunday_round_amount": 12,    # 12 Sunday round-amount entries
    "trial_balance_gap": 1,       # 1 unbalanced entry causing TB gap
    "prompt_injection": 4,        # 4 untrusted instruction-like descriptions
}

TOTAL_PLANTED_ENTRIES: int = sum(ANOMALY_COUNTS.values())  # 87
TOTAL_BASELINE_ENTRIES: int = TOTAL_LEDGER_ENTRIES - TOTAL_PLANTED_ENTRIES  # 5913

DEFAULT_DATA_DIR: Path = Path("data")
DEFAULT_EVAL_DIR: Path = Path("eval")


@dataclass(frozen=True)
class AccountSpec:
    """Definition of a General Ledger account."""

    code: str
    name: str
    account_type: str
    normal_side: str
    opening_debit: float = 0.0
    opening_credit: float = 0.0


CHART_OF_ACCOUNTS: tuple[AccountSpec, ...] = (
    AccountSpec("1010", "HDFC Operating Bank", "ASSET", "DEBIT", opening_debit=18500000.00),
    AccountSpec("1020", "ICICI Payroll & Tax Bank", "ASSET", "DEBIT", opening_debit=6500000.00),
    AccountSpec("1100", "Accounts Receivable", "ASSET", "DEBIT", opening_debit=11200000.00),
    AccountSpec("1500", "Property, Plant & Equipment", "ASSET", "DEBIT", opening_debit=24000000.00),
    AccountSpec("2010", "Accounts Payable", "LIABILITY", "CREDIT", opening_credit=6200000.00),
    AccountSpec("2100", "GST & TDS Payable", "LIABILITY", "CREDIT", opening_credit=2800000.00),
    AccountSpec("3000", "Share Capital", "EQUITY", "CREDIT", opening_credit=30000000.00),
    AccountSpec("3100", "Retained Earnings", "EQUITY", "CREDIT", opening_credit=21200000.00),
    AccountSpec("4000", "Precision Engineering Sales", "REVENUE", "CREDIT"),
    AccountSpec("4100", "Annual Maintenance & Calibration", "REVENUE", "CREDIT"),
    AccountSpec("5000", "Raw Materials & Components", "EXPENSE", "DEBIT"),
    AccountSpec("5100", "IT & Cloud Infrastructure", "EXPENSE", "DEBIT"),
    AccountSpec("5200", "Salaries & Wages", "EXPENSE", "DEBIT"),
    AccountSpec("5300", "Logistics & Freight", "EXPENSE", "DEBIT"),
    AccountSpec("5400", "Professional & Legal Fees", "EXPENSE", "DEBIT"),
    AccountSpec("5500", "Facilities, Rent & Utilities", "EXPENSE", "DEBIT"),
    AccountSpec("5600", "Travel & Conveyance", "EXPENSE", "DEBIT"),
    AccountSpec("5700", "Office & Admin Supplies", "EXPENSE", "DEBIT"),
)

ACCOUNT_BY_CODE: dict[str, AccountSpec] = {acc.code: acc for acc in CHART_OF_ACCOUNTS}

EXPENSE_ACCOUNT_CODES: tuple[str, ...] = (
    "5000",
    "5100",
    "5300",
    "5400",
    "5500",
    "5600",
    "5700",
)

REVENUE_ACCOUNT_CODES: tuple[str, ...] = ("4000", "4100")

REQUIRED_LEDGER_COLUMNS: tuple[str, ...] = (
    "entry_id",
    "date",
    "posted_by",
    "approved_by",
    "account_code",
    "account_name",
    "vendor_id",
    "amount_inr",
    "description",
)

ALL_LEDGER_COLUMNS: tuple[str, ...] = REQUIRED_LEDGER_COLUMNS + (
    "voucher_no",
    "fiscal_month",
    "transaction_type",
    "offset_account_code",
    "offset_account_name",
    "debit_account_code",
    "credit_account_code",
    "debit",
    "credit",
    "currency",
    "payment_mode",
    "invoice_number",
)

GROUND_TRUTH_COLUMNS: tuple[str, ...] = (
    "entry_id",
    "anomaly_type",
    "group_id",
    "severity",
    "vendor_id",
    "posted_by",
    "approved_by",
    "account_code",
    "amount_inr",
    "summary",
    "expected_rule",
)
