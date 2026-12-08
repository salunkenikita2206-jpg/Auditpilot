"""Shared dataclasses for synthetic ledger generation and ground-truth tracking."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class LedgerDraft:
    """In-memory ledger entry before chronological sorting and entry_id assignment."""

    tx_date: date
    posted_by: str
    approved_by: str
    account_code: str
    account_name: str
    vendor_id: str
    amount_inr: float
    description: str
    offset_account_code: str
    offset_account_name: str
    debit_account_code: str
    credit_account_code: str
    debit: float
    credit: float
    transaction_type: str
    payment_mode: str
    invoice_number: str
    # Traceability fields (never written to ledger.csv)
    anomaly_type: str | None = None
    group_id: str | None = None
    severity: str | None = None
    anomaly_summary: str | None = None
    expected_rule: str | None = None


@dataclass(frozen=True)
class LedgerRow:
    """Finalized ledger row with assigned entry_id and voucher_no."""

    entry_id: str
    date: str
    posted_by: str
    approved_by: str
    account_code: str
    account_name: str
    vendor_id: str
    amount_inr: float
    description: str
    voucher_no: str
    fiscal_month: str
    transaction_type: str
    offset_account_code: str
    offset_account_name: str
    debit_account_code: str
    credit_account_code: str
    debit: float
    credit: float
    currency: str
    payment_mode: str
    invoice_number: str
