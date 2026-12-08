"""Deterministic baseline ledger generation and chronological finalization."""

from __future__ import annotations

import random
from datetime import date, timedelta

import numpy as np

from auditpilot.data_gen.config import (
    ACCOUNT_BY_CODE,
    CURRENCY,
    FY_END,
    FY_START,
    REVENUE_ACCOUNT_CODES,
    SPLIT_THRESHOLD_INR,
    TOTAL_BASELINE_ENTRIES,
)
from auditpilot.data_gen.entities import EmployeeRecord, EntityCatalog, VendorRecord
from auditpilot.data_gen.models import LedgerDraft, LedgerRow


def _business_days(start: date, end: date) -> list[date]:
    days: list[date] = []
    cur = start
    while cur <= end:
        if cur.weekday() < 6:
            days.append(cur)
        cur += timedelta(days=1)
    return days


def _sample_lognormal_amount(
    np_rng: np.random.Generator,
    mu: float,
    sigma: float,
    min_val: float,
    max_val: float,
) -> float:
    raw = float(np_rng.lognormal(mean=mu, sigma=sigma))
    clipped = max(min_val, min(max_val, raw))
    amt = round(clipped, 2)
    # Prevent accidental exact round multiples of INR 1,000 / 10,000
    if round(amt % 1000.0, 2) == 0.0:
        amt = round(amt + 43.25, 2)
    return amt


def _pick_approver(
    poster: EmployeeRecord,
    amount: float,
    employees: list[EmployeeRecord],
    rng: random.Random,
) -> str:
    eligible = [
        e.employee_id
        for e in employees
        if e.employee_id != poster.employee_id and e.approval_limit_inr >= amount
    ]
    if not eligible:
        eligible = [e.employee_id for e in employees[:4] if e.employee_id != poster.employee_id]
    return rng.choice(eligible)


def build_baseline_entries(
    catalog: EntityCatalog,
    planted_drafts: list[LedgerDraft],
    seed: int,
) -> list[LedgerDraft]:
    """Generate 5,913 balanced normal transactions with log-normal amounts."""
    rng = random.Random(seed + 303)
    np_rng = np.random.default_rng(seed)

    biz_days = _business_days(FY_START, FY_END)
    employees = catalog.employees
    normal_vendors = [v for v in catalog.vendors if v.vendor_id <= "VND-112"]
    staff_posters = [e for e in employees if e.role in ("STAFF", "MANAGER")]
    finance_posters = [e for e in employees if e.department == "Finance" and e.role != "EXECUTIVE"]

    # Track vendor dates used in planted anomalies so baseline never collides
    vendor_blocked_dates: dict[str, set[date]] = {}
    for d in planted_drafts:
        if d.vendor_id:
            s = vendor_blocked_dates.setdefault(d.vendor_id, set())
            for offset in range(-5, 6):
                s.add(d.tx_date + timedelta(days=offset))

    drafts: list[LedgerDraft] = []

    # 1. Monthly Payroll: 40 employees x 12 months = 480 entries
    month_pay_days: list[date] = []
    for month_offset in range(12):
        y = 2025 + (3 + month_offset) // 12
        m = ((3 + month_offset) % 12) + 1
        candidate = date(y, m, 28)
        while candidate.weekday() == 6:
            candidate -= timedelta(days=1)
        month_pay_days.append(candidate)

    payroll_acct = ACCOUNT_BY_CODE["5200"]
    payroll_bank = ACCOUNT_BY_CODE["1020"]
    base_salaries = {
        emp.employee_id: _sample_lognormal_amount(
            np_rng,
            mu=11.35 if emp.role == "EXECUTIVE" else (11.05 if emp.role == "MANAGER" else 10.65),
            sigma=0.25,
            min_val=32000.0,
            max_val=450000.0,
        )
        for emp in employees
    }

    for pay_date in month_pay_days:
        for emp in employees:
            poster = rng.choice(finance_posters)
            amt = base_salaries[emp.employee_id]
            approver = _pick_approver(poster, amt, employees, rng)
            drafts.append(
                LedgerDraft(
                    tx_date=pay_date,
                    posted_by=poster.employee_id,
                    approved_by=approver,
                    account_code=payroll_acct.code,
                    account_name=payroll_acct.name,
                    vendor_id="",
                    amount_inr=amt,
                    description=f"Monthly salary disbursement ({pay_date.strftime('%b %Y')}) - {emp.department}",
                    offset_account_code=payroll_bank.code,
                    offset_account_name=payroll_bank.name,
                    debit_account_code=payroll_acct.code,
                    credit_account_code=payroll_bank.code,
                    debit=amt,
                    credit=amt,
                    transaction_type="PAYROLL",
                    payment_mode="NEFT",
                    invoice_number="",
                )
            )

    # 2. Revenue Receipts: 900 entries across FY 2025-26
    rev_count = 900
    bank_acct = ACCOUNT_BY_CODE["1010"]
    for i in range(rev_count):
        tx_d = rng.choice(biz_days)
        rev_code = REVENUE_ACCOUNT_CODES[i % len(REVENUE_ACCOUNT_CODES)]
        rev_acct = ACCOUNT_BY_CODE[rev_code]
        amt = _sample_lognormal_amount(np_rng, mu=11.95, sigma=0.55, min_val=25000.0, max_val=1200000.0)
        poster = rng.choice(finance_posters)
        approver = _pick_approver(poster, amt, employees, rng)
        inv_no = f"REV-2526-{i + 1:05d}"
        drafts.append(
            LedgerDraft(
                tx_date=tx_d,
                posted_by=poster.employee_id,
                approved_by=approver,
                account_code=rev_acct.code,
                account_name=rev_acct.name,
                vendor_id="",
                amount_inr=amt,
                description=f"Customer receipt against {inv_no} ({rev_acct.name})",
                offset_account_code=bank_acct.code,
                offset_account_name=bank_acct.name,
                debit_account_code=bank_acct.code,
                credit_account_code=rev_acct.code,
                debit=amt,
                credit=amt,
                transaction_type="REVENUE",
                payment_mode="RTGS" if amt >= 200000.0 else "NEFT",
                invoice_number=inv_no,
            )
        )

    # 3. Remaining Vendor & Operating Expense entries: 5,913 - 480 - 900 = 4,533
    vendor_tx_count = TOTAL_BASELINE_ENTRIES - len(drafts)
    for i in range(vendor_tx_count):
        amt = _sample_lognormal_amount(np_rng, mu=9.75, sigma=0.72, min_val=1800.0, max_val=420000.0)
        # Pick vendor & date avoiding proximity collisions for <50k or duplicate checks
        vendor: VendorRecord
        tx_d: date
        for _ in range(50):
            candidate_v = rng.choice(normal_vendors)
            candidate_d = rng.choice(biz_days)
            blocked = vendor_blocked_dates.get(candidate_v.vendor_id, set())
            if candidate_d not in blocked:
                vendor = candidate_v
                tx_d = candidate_d
                break
        else:
            vendor = normal_vendors[i % len(normal_vendors)]
            tx_d = biz_days[i % len(biz_days)]

        # Enforce 4-day spacing for all baseline vendor transactions to prevent split clusters
        s = vendor_blocked_dates.setdefault(vendor.vendor_id, set())
        if amt < SPLIT_THRESHOLD_INR:
            for offset in range(-3, 4):
                s.add(tx_d + timedelta(days=offset))
        else:
            s.add(tx_d)

        exp_acct = ACCOUNT_BY_CODE[vendor.default_account_code]
        poster = rng.choice(staff_posters)
        approver = _pick_approver(poster, amt, employees, rng)
        inv_no = f"INV-2526-{i + 1:05d}"
        mode = "RTGS" if amt >= 200000.0 else ("IMPS" if amt < 25000.0 else "NEFT")
        drafts.append(
            LedgerDraft(
                tx_date=tx_d,
                posted_by=poster.employee_id,
                approved_by=approver,
                account_code=exp_acct.code,
                account_name=exp_acct.name,
                vendor_id=vendor.vendor_id,
                amount_inr=amt,
                description=f"{vendor.category} invoice {inv_no} - {vendor.vendor_name}",
                offset_account_code=bank_acct.code,
                offset_account_name=bank_acct.name,
                debit_account_code=exp_acct.code,
                credit_account_code=bank_acct.code,
                debit=amt,
                credit=amt,
                transaction_type="VENDOR_PAYMENT",
                payment_mode=mode,
                invoice_number=inv_no,
            )
        )

    return drafts


def finalize_ledger(
    drafts: list[LedgerDraft],
) -> tuple[list[LedgerRow], list[dict[str, str | float]]]:
    """Sort all drafts chronologically and assign entry_ids + ground_truth rows."""
    sorted_drafts = sorted(
        drafts,
        key=lambda d: (
            d.tx_date,
            d.transaction_type,
            d.vendor_id,
            d.invoice_number,
            d.amount_inr,
            d.posted_by,
        ),
    )

    rows: list[LedgerRow] = []
    ground_truth: list[dict[str, str | float]] = []

    for idx, d in enumerate(sorted_drafts, start=1):
        entry_id = f"ENT-{idx:04d}"
        voucher_no = f"VCH-2526-{idx:05d}"
        date_str = d.tx_date.isoformat()
        fiscal_month = d.tx_date.strftime("%Y-%m")

        rows.append(
            LedgerRow(
                entry_id=entry_id,
                date=date_str,
                posted_by=d.posted_by,
                approved_by=d.approved_by,
                account_code=d.account_code,
                account_name=d.account_name,
                vendor_id=d.vendor_id,
                amount_inr=round(d.amount_inr, 2),
                description=d.description,
                voucher_no=voucher_no,
                fiscal_month=fiscal_month,
                transaction_type=d.transaction_type,
                offset_account_code=d.offset_account_code,
                offset_account_name=d.offset_account_name,
                debit_account_code=d.debit_account_code,
                credit_account_code=d.credit_account_code,
                debit=round(d.debit, 2),
                credit=round(d.credit, 2),
                currency=CURRENCY,
                payment_mode=d.payment_mode,
                invoice_number=d.invoice_number,
            )
        )

        if d.anomaly_type is not None:
            ground_truth.append(
                {
                    "entry_id": entry_id,
                    "anomaly_type": d.anomaly_type,
                    "group_id": d.group_id or "",
                    "severity": d.severity or "MEDIUM",
                    "vendor_id": d.vendor_id,
                    "posted_by": d.posted_by,
                    "approved_by": d.approved_by,
                    "account_code": d.account_code,
                    "amount_inr": round(d.amount_inr, 2),
                    "summary": d.anomaly_summary or "",
                    "expected_rule": d.expected_rule or "",
                }
            )

    return rows, ground_truth
