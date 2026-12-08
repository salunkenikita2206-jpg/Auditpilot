"""Deterministic generators for synthetic employees and vendors."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta

from auditpilot.data_gen.config import TOTAL_EMPLOYEES, TOTAL_VENDORS

FIRST_NAMES: tuple[str, ...] = (
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Bhavna", "Chirag", "Deepak",
    "Divya", "Gaurav", "Harish", "Isha", "Karan", "Kavita", "Manish", "Meera",
    "Nikhil", "Nisha", "Pranav", "Priya", "Rahul", "Rashi", "Rohan", "Sakshi",
    "Sameer", "Shreya", "Siddharth", "Sneha", "Suresh", "Tanvi", "Varun", "Vidya",
)

LAST_NAMES: tuple[str, ...] = (
    "Agarwal", "Bhat", "Chatterjee", "Desai", "Deshmukh", "Gupta", "Iyer", "Joshi",
    "Kapoor", "Kulkarni", "Malhotra", "Mehta", "Menon", "Nair", "Patel", "Rao",
    "Reddy", "Sen", "Sharma", "Singh", "Subramanian", "Verma",
)

DEPARTMENTS: tuple[str, ...] = (
    "Finance",
    "Procurement",
    "Engineering",
    "Operations",
    "IT",
    "Admin",
    "Sales",
)

VENDOR_PREFIXES: tuple[str, ...] = (
    "Aether", "Apex", "Astra", "Bharat", "crestline", "Deccan", "Delta", "Eastern",
    "Eclat", "Frontier", "Ganga", "Harbor", "Horizon", "Indus", "Kaveri", "Kiran",
    "Lakshmi", "Malabar", "Metro", "Navkar", "Nimbus", "Orion", "Pacific", "Pinnacle",
    "Pragati", "Prime", "Quantum", "Sahyadri", "Sankalp", "Shakti", "Sigma", "Southern",
    "Sterling", "Summit", "Surya", "Swastik", "TechNova", "Trident", "Vanguard", "Zenith",
)

VENDOR_SUFFIXES: tuple[str, ...] = (
    "Components Pvt Ltd",
    "Engineering Services",
    "Cloud Solutions LLP",
    "Logistics Pvt Ltd",
    "Industrial Supplies",
    "Tech Systems",
    "Precision Tools",
    "Consultants LLP",
)

CITIES: tuple[tuple[str, str], ...] = (
    ("Bengaluru", "29"),
    ("Pune", "27"),
    ("Mumbai", "27"),
    ("Chennai", "33"),
    ("Hyderabad", "36"),
    ("Gurugram", "06"),
    ("Ahmedabad", "24"),
)

VENDOR_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("Raw Materials", "5000"),
    ("Cloud & IT", "5100"),
    ("Logistics", "5300"),
    ("Professional Services", "5400"),
    ("Facilities & Rent", "5500"),
    ("Travel & Hospitality", "5600"),
    ("Office Supplies", "5700"),
)

IFSC_PREFIXES: tuple[str, ...] = ("HDFC000", "ICIC000", "SBIN000", "AXIS000", "KKBK000")


@dataclass(frozen=True)
class EmployeeRecord:
    """Synthetic employee master record."""

    employee_id: str
    name: str
    department: str
    role: str
    designation: str
    approval_limit_inr: float
    bank_account: str
    ifsc_code: str
    email: str
    status: str


@dataclass(frozen=True)
class VendorRecord:
    """Synthetic vendor master record."""

    vendor_id: str
    vendor_name: str
    category: str
    default_account_code: str
    gstin: str
    pan: str
    bank_account: str
    ifsc_code: str
    city: str
    address: str
    kyc_status: str
    status: str
    onboarding_date: str


@dataclass(frozen=True)
class EntityCatalog:
    """Generated employees, vendors, and planted vendor-entity metadata."""

    employees: list[EmployeeRecord]
    vendors: list[VendorRecord]
    ghost_vendor_ids: list[str]
    shared_bank_pairs: list[tuple[str, str]]  # (vendor_id, employee_id)


def _make_pan(index: int, rng: random.Random) -> str:
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    c4 = rng.choice("CFPH")
    c5 = letters[index % len(letters)]
    return f"AA{c4}{c5}M{1000 + index:04d}{letters[(index * 3) % len(letters)]}"


def _make_gstin(state_code: str, pan: str, index: int) -> str:
    check_chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return f"{state_code}{pan}1Z{check_chars[index % len(check_chars)]}"


def generate_entities(seed: int) -> EntityCatalog:
    """Generate 40 employees and 120 vendors deterministically."""
    rng = random.Random(seed + 101)
    employees: list[EmployeeRecord] = []
    used_names: set[str] = set()

    for idx in range(1, TOTAL_EMPLOYEES + 1):
        emp_id = f"EMP-{idx:03d}"
        while True:
            name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
            if name not in used_names:
                used_names.add(name)
                break

        if idx <= 4:
            dept = "Finance" if idx <= 3 else "Procurement"
            role = "EXECUTIVE"
            designation = ("CFO", "VP Finance", "Finance Controller", "Head of Procurement")[idx - 1]
            limit = 1000000.0 if idx <= 2 else 500000.0
        elif idx <= 16:
            dept = DEPARTMENTS[(idx - 1) % len(DEPARTMENTS)]
            role = "MANAGER"
            designation = f"{dept} Manager"
            limit = 50000.0 if idx <= 12 else 250000.0
        else:
            dept = DEPARTMENTS[(idx - 1) % len(DEPARTMENTS)]
            role = "STAFF"
            designation = f"{dept} Specialist"
            limit = 25000.0

        bank_acct = f"9100{idx:08d}"
        ifsc = f"{IFSC_PREFIXES[idx % len(IFSC_PREFIXES)]}{1000 + idx:04d}"
        slug = name.lower().replace(" ", ".")
        email = f"{slug}@meridian-precision.example"

        employees.append(
            EmployeeRecord(
                employee_id=emp_id,
                name=name,
                department=dept,
                role=role,
                designation=designation,
                approval_limit_inr=limit,
                bank_account=bank_acct,
                ifsc_code=ifsc,
                email=email,
                status="ACTIVE",
            )
        )

    vendors: list[VendorRecord] = []
    used_vendor_names: set[str] = set()
    ghost_vendor_ids: list[str] = []
    shared_bank_pairs: list[tuple[str, str]] = []

    # Employees selected for shared vendor-employee bank accounts (non-executive staff/managers)
    shared_employees = [employees[17], employees[23], employees[30]]  # EMP-018, EMP-024, EMP-031

    for idx in range(1, TOTAL_VENDORS + 1):
        vnd_id = f"VND-{idx:03d}"
        city_name, state_code = CITIES[(idx - 1) % len(CITIES)]
        category, default_acct = VENDOR_CATEGORIES[(idx - 1) % len(VENDOR_CATEGORIES)]

        while True:
            prefix = rng.choice(VENDOR_PREFIXES).title()
            suffix = rng.choice(VENDOR_SUFFIXES)
            vname = f"{prefix} {suffix}"
            if vname not in used_vendor_names:
                used_vendor_names.add(vname)
                break

        if 113 <= idx <= 117:
            # 5 Ghost Vendors: missing KYC/tax IDs, suspended status, PO-box address
            ghost_vendor_ids.append(vnd_id)
            pan = ""
            gstin = ""
            bank_acct = f"9299{idx:08d}"
            ifsc = f"{IFSC_PREFIXES[idx % len(IFSC_PREFIXES)]}{8000 + idx:04d}"
            address = f"P.O. Box {400 + idx}, Industrial Annex, {city_name}"
            kyc_status = "UNVERIFIED"
            status = "SUSPENDED"
            onboard_date = (date(2025, 4, 15) + timedelta(days=idx * 2)).isoformat()
        elif 118 <= idx <= 120:
            # 3 Vendors sharing bank accounts with employees
            emp = shared_employees[idx - 118]
            shared_bank_pairs.append((vnd_id, emp.employee_id))
            pan = _make_pan(idx, rng)
            gstin = _make_gstin(state_code, pan, idx)
            bank_acct = emp.bank_account
            ifsc = emp.ifsc_code
            address = f"Plot {10 + idx}, Phase II Tech Park, {city_name}"
            kyc_status = "VERIFIED"
            status = "ACTIVE"
            onboard_date = (date(2024, 6, 1) + timedelta(days=idx * 5)).isoformat()
        else:
            pan = _make_pan(idx, rng)
            gstin = _make_gstin(state_code, pan, idx)
            bank_acct = f"9200{idx:08d}"
            ifsc = f"{IFSC_PREFIXES[idx % len(IFSC_PREFIXES)]}{2000 + idx:04d}"
            address = f"No. {12 + idx}, MG Industrial Corridor, {city_name}"
            kyc_status = "VERIFIED"
            status = "ACTIVE"
            onboard_date = (date(2022, 1, 10) + timedelta(days=idx * 9)).isoformat()

        vendors.append(
            VendorRecord(
                vendor_id=vnd_id,
                vendor_name=vname,
                category=category,
                default_account_code=default_acct,
                gstin=gstin,
                pan=pan,
                bank_account=bank_acct,
                ifsc_code=ifsc,
                city=city_name,
                address=address,
                kyc_status=kyc_status,
                status=status,
                onboarding_date=onboard_date,
            )
        )

    return EntityCatalog(
        employees=employees,
        vendors=vendors,
        ghost_vendor_ids=ghost_vendor_ids,
        shared_bank_pairs=shared_bank_pairs,
    )
