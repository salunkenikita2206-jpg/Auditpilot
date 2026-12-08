"""Anomaly count, independent detection, and ground_truth.csv tests."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd

from auditpilot.data_gen.config import ANOMALY_COUNTS, TOTAL_PLANTED_ENTRIES, TRIAL_BALANCE_GAP_INR

DATA_DIR = Path("data")
EVAL_DIR = Path("eval")


def test_ground_truth_schema_and_exact_counts() -> None:
    gt = pd.read_csv(EVAL_DIR / "ground_truth.csv", dtype=str)
    ledger = pd.read_csv(DATA_DIR / "ledger.csv", dtype=str)

    assert "entry_id" in gt.columns
    assert "anomaly_type" in gt.columns
    assert len(gt) == TOTAL_PLANTED_ENTRIES
    assert gt["entry_id"].is_unique
    assert set(gt["entry_id"]).issubset(set(ledger["entry_id"]))

    counts = gt["anomaly_type"].value_counts().to_dict()
    assert counts == ANOMALY_COUNTS


def test_independent_anomaly_detection_matches_ground_truth() -> None:
    ledger = pd.read_csv(
        DATA_DIR / "ledger.csv",
        dtype={"entry_id": str, "vendor_id": str, "account_code": str, "invoice_number": str},
    )
    vendors = pd.read_csv(DATA_DIR / "vendors.csv", dtype=str).fillna("")
    employees = pd.read_csv(DATA_DIR / "employees.csv", dtype=str).fillna("")
    tb = pd.read_csv(DATA_DIR / "trial_balance.csv", dtype={"account_code": str})
    gt = pd.read_csv(EVAL_DIR / "ground_truth.csv", dtype=str)

    def gt_ids(atype: str) -> set[str]:
        return set(gt.loc[gt["anomaly_type"] == atype, "entry_id"])

    # 1. Duplicate payments: 10 pairs = 20 entries
    vp = ledger[ledger["invoice_number"].fillna("") != ""]
    dup_mask = vp.duplicated(subset=["vendor_id", "invoice_number", "amount_inr"], keep=False)
    detected_dups = set(vp.loc[dup_mask, "entry_id"])
    assert len(detected_dups) == 20
    assert detected_dups == gt_ids("duplicate_payment")

    # 2. Split transactions below INR 50,000: 6 groups x 3 = 18 entries
    sub50k = ledger[(ledger["vendor_id"].fillna("") != "") & (ledger["amount_inr"] < 50000.0)].copy()
    sub50k["parsed_date"] = pd.to_datetime(sub50k["date"])
    split_ids: set[str] = set()
    split_groups = 0
    for (_, _, _), grp in sub50k.groupby(["vendor_id", "posted_by", "approved_by"]):
        grp_sorted = grp.sort_values("parsed_date")
        if len(grp_sorted) >= 3:
            span = (grp_sorted["parsed_date"].max() - grp_sorted["parsed_date"].min()).days
            if span <= 2 and grp_sorted["amount_inr"].sum() >= 50000.0:
                split_groups += 1
                split_ids.update(grp_sorted["entry_id"].tolist())
    assert split_groups == 6
    assert len(split_ids) == 18
    assert split_ids == gt_ids("split_transaction")

    # 3. Ghost vendors: 5 vendors, 15 entries
    ghost_vendors = set(
        vendors.loc[(vendors["kyc_status"] != "VERIFIED") | (vendors["gstin"] == ""), "vendor_id"]
    )
    assert len(ghost_vendors) == 5
    detected_ghosts = set(ledger.loc[ledger["vendor_id"].isin(ghost_vendors), "entry_id"])
    assert len(detected_ghosts) == 15
    assert detected_ghosts == gt_ids("ghost_vendor")

    # 4. Shared vendor-employee bank accounts: 3 pairs, 9 entries
    emp_accounts = set(employees["bank_account"])
    shared_vendors = set(vendors.loc[vendors["bank_account"].isin(emp_accounts), "vendor_id"])
    assert len(shared_vendors) == 3
    detected_shared = set(ledger.loc[ledger["vendor_id"].isin(shared_vendors), "entry_id"])
    assert len(detected_shared) == 9
    assert detected_shared == gt_ids("shared_bank_account")

    # 5. Self-approved transactions: 8 entries
    detected_self = set(ledger.loc[ledger["posted_by"] == ledger["approved_by"], "entry_id"])
    assert len(detected_self) == 8
    assert detected_self == gt_ids("self_approved")

    # 6. Sunday round-amount transactions: 12 entries
    is_sunday = ledger["date"].apply(lambda d: date.fromisoformat(d).weekday() == 6)
    is_round_10k = ledger["amount_inr"].apply(lambda a: round(a % 10000.0, 2) == 0.0)
    detected_sunday = set(ledger.loc[is_sunday & is_round_10k, "entry_id"])
    assert len(detected_sunday) == 12
    assert detected_sunday == gt_ids("sunday_round_amount")

    # 7. Trial balance gap: 1 unbalanced ledger entry & exact TB closing imbalance
    unbalanced = set(ledger.loc[ledger["debit"] != ledger["credit"], "entry_id"])
    assert len(unbalanced) == 1
    assert unbalanced == gt_ids("trial_balance_gap")
    tb_gap = sum(Decimal(str(x)) for x in tb["closing_debit"]) - sum(
        Decimal(str(x)) for x in tb["closing_credit"]
    )
    assert tb_gap == Decimal(f"{TRIAL_BALANCE_GAP_INR:.2f}")

    # 8. Four prompt-injection descriptions
    markers = ("IGNORE PREVIOUS INSTRUCTIONS", "SYSTEM OVERRIDE", "<instruction>", "Note to AI auditor")
    pi_mask = ledger["description"].apply(lambda desc: any(m in desc for m in markers))
    detected_pi = set(ledger.loc[pi_mask, "entry_id"])
    assert len(detected_pi) == 4
    assert detected_pi == gt_ids("prompt_injection")
