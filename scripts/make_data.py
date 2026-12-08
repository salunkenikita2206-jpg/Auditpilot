"""Compatibility entry point to generate the Phase 1 AuditPilot dataset."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auditpilot.data_gen.generate import main

if __name__ == "__main__":
    main()
