"""Reproducibility tests for seed=42 dataset generation."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from auditpilot.data_gen.config import SEED
from auditpilot.data_gen.generate import generate_dataset


def test_seed_42_generation_is_byte_identical(tmp_path: Path) -> None:
    run1 = generate_dataset(data_dir=tmp_path / "run1_data", eval_dir=tmp_path / "run1_eval", seed=SEED)
    run2 = generate_dataset(data_dir=tmp_path / "run2_data", eval_dir=tmp_path / "run2_eval", seed=SEED)

    for key in run1:
        assert run1[key].read_bytes() == run2[key].read_bytes()


def test_workspace_dataset_matches_seed_42_generator(tmp_path: Path) -> None:
    fresh = generate_dataset(data_dir=tmp_path / "data", eval_dir=tmp_path / "eval", seed=SEED)
    workspace_paths = {
        "employees": Path("data/employees.csv"),
        "vendors": Path("data/vendors.csv"),
        "ledger": Path("data/ledger.csv"),
        "trial_balance": Path("data/trial_balance.csv"),
        "financials": Path("data/financials.csv"),
        "policy": Path("data/policy.md"),
        "ground_truth": Path("eval/ground_truth.csv"),
    }
    for key, ws_path in workspace_paths.items():
        assert ws_path.is_file()
        assert ws_path.read_bytes() == fresh[key].read_bytes()


def test_make_data_script_matches_workspace_dataset(tmp_path: Path) -> None:
    out_data = tmp_path / "cli_data"
    out_eval = tmp_path / "cli_eval"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_data.py",
            "--data-dir",
            str(out_data),
            "--eval-dir",
            str(out_eval),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Generated ledger:" in result.stdout
    for rel in (
        ("employees.csv", out_data / "employees.csv", Path("data/employees.csv")),
        ("vendors.csv", out_data / "vendors.csv", Path("data/vendors.csv")),
        ("ledger.csv", out_data / "ledger.csv", Path("data/ledger.csv")),
        ("trial_balance.csv", out_data / "trial_balance.csv", Path("data/trial_balance.csv")),
        ("financials.csv", out_data / "financials.csv", Path("data/financials.csv")),
        ("policy.md", out_data / "policy.md", Path("data/policy.md")),
        ("ground_truth.csv", out_eval / "ground_truth.csv", Path("eval/ground_truth.csv")),
    ):
        _, generated_path, ws_path = rel
        assert generated_path.read_bytes() == ws_path.read_bytes()
