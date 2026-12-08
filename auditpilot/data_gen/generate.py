"""CLI and programmatic entry point to generate all Phase 1 AuditPilot datasets."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Mapping

from auditpilot.data_gen.anomalies import build_planted_anomalies
from auditpilot.data_gen.config import (
    ALL_LEDGER_COLUMNS,
    DEFAULT_DATA_DIR,
    DEFAULT_EVAL_DIR,
    GROUND_TRUTH_COLUMNS,
    SEED,
)
from auditpilot.data_gen.entities import generate_entities
from auditpilot.data_gen.ledger import build_baseline_entries, finalize_ledger
from auditpilot.data_gen.summaries import (
    build_monthly_financials,
    build_policy_markdown,
    build_trial_balance,
)


def _write_csv(
    path: Path,
    fieldnames: Iterable[str],
    rows: Iterable[Mapping[str, object]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(fieldnames)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def generate_dataset(
    data_dir: Path = DEFAULT_DATA_DIR,
    eval_dir: Path = DEFAULT_EVAL_DIR,
    seed: int = SEED,
) -> dict[str, Path]:
    """Generate all 6 company files in data_dir and ground_truth.csv in eval_dir."""
    data_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    catalog = generate_entities(seed=seed)
    planted = build_planted_anomalies(catalog=catalog, seed=seed)
    baseline = build_baseline_entries(catalog=catalog, planted_drafts=planted, seed=seed)

    ledger_rows, ground_truth_rows = finalize_ledger(planted + baseline)
    tb_rows = build_trial_balance(ledger_rows)
    financial_rows = build_monthly_financials(ledger_rows)
    policy_text = build_policy_markdown()

    employees_path = data_dir / "employees.csv"
    vendors_path = data_dir / "vendors.csv"
    ledger_path = data_dir / "ledger.csv"
    trial_balance_path = data_dir / "trial_balance.csv"
    financials_path = data_dir / "financials.csv"
    policy_path = data_dir / "policy.md"
    ground_truth_path = eval_dir / "ground_truth.csv"

    _write_csv(
        employees_path,
        [
            "employee_id", "name", "department", "role", "designation",
            "approval_limit_inr", "bank_account", "ifsc_code", "email", "status",
        ],
        (asdict(e) for e in catalog.employees),
    )
    _write_csv(
        vendors_path,
        [
            "vendor_id", "vendor_name", "category", "default_account_code",
            "gstin", "pan", "bank_account", "ifsc_code", "city", "address",
            "kyc_status", "status", "onboarding_date",
        ],
        (asdict(v) for v in catalog.vendors),
    )
    _write_csv(ledger_path, ALL_LEDGER_COLUMNS, (asdict(r) for r in ledger_rows))
    _write_csv(
        trial_balance_path,
        [
            "account_code", "account_name", "account_type",
            "opening_debit", "opening_credit",
            "period_debit", "period_credit",
            "closing_debit", "closing_credit",
        ],
        (asdict(t) for t in tb_rows),
    )
    _write_csv(
        financials_path,
        [
            "fiscal_month", "total_revenue", "direct_costs", "payroll_expense",
            "operating_expenses", "net_profit", "cash_inflows", "cash_outflows",
            "closing_cash_balance", "transaction_count", "vendor_spend",
        ],
        (asdict(f) for f in financial_rows),
    )
    policy_path.write_text(policy_text, encoding="utf-8")
    _write_csv(ground_truth_path, GROUND_TRUTH_COLUMNS, ground_truth_rows)

    return {
        "employees": employees_path,
        "vendors": vendors_path,
        "ledger": ledger_path,
        "trial_balance": trial_balance_path,
        "financials": financials_path,
        "policy": policy_path,
        "ground_truth": ground_truth_path,
    }


def main() -> None:
    """Parse CLI arguments and run dataset generation."""
    parser = argparse.ArgumentParser(description="Generate AuditPilot FY 2025-26 dataset.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--eval-dir", type=Path, default=DEFAULT_EVAL_DIR)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    outputs = generate_dataset(data_dir=args.data_dir, eval_dir=args.eval_dir, seed=args.seed)
    for name, path in outputs.items():
        print(f"Generated {name}: {path}")


if __name__ == "__main__":
    main()
