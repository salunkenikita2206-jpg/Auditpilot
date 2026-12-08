# Financial Controls & Audit Policy — Meridian Precision Systems Pvt. Ltd.

**Effective Period:** FY 2025–26 (1 April 2025 – 31 March 2026)  
**Headquarters:** Bengaluru, Karnataka  
**Reporting Currency:** Indian Rupee (INR / ₹)

---

## 1. Segregation of Duties & Maker-Checker Control
- Every ledger transaction must record both the preparer (`posted_by`) and an independent approver (`approved_by`).
- **Zero Self-Approval:** An employee is strictly prohibited from approving any transaction they posted (`posted_by == approved_by` is a high-severity policy breach).
- Approvers must hold an `approval_limit_inr` greater than or equal to the transaction `amount_inr`.

## 2. Approval Thresholds & Anti-Splitting Rule
- Purchases and vendor disbursements below **₹50,000** may be approved by department Managers (`approval_limit_inr >= ₹50,000`).
- Single disbursements of **₹50,000 or above** require Senior Manager, Finance Controller, or Executive sign-off.
- **Split-Transaction Prohibition:** Dividing a single purchase order or vendor obligation into multiple smaller invoices just below ₹50,000 within a short window (1–3 days) to bypass higher approval tiers is strictly prohibited.

## 3. Vendor Master Governance & KYC Compliance
- Disbursements are permitted **only** to vendors with `status = ACTIVE` and `kyc_status = VERIFIED`.
- All active domestic vendors must maintain valid **GSTIN**, **PAN**, and a verified physical business address (P.O. Box-only addresses are unacceptable for active suppliers).
- **Conflict of Interest (Shared Bank Accounts):** Vendor bank account numbers (`bank_account`) must never match any employee payroll bank account. Any overlap requires immediate payment freeze and forensic review.

## 4. Duplicate Invoice & Payment Prevention
- Every vendor payment must reference a unique `invoice_number` per `vendor_id`.
- Paying the same `vendor_id` twice for the same `invoice_number` or identical amount within a short interval without a documented credit memo is a control failure.

## 5. Business-Day Posting & Weekend Controls
- Standard accounting operations run Monday through Saturday.
- **Sunday Round-Amount Restriction:** Transactions posted on Sundays (`weekday == Sunday`) for exact round multiples of ₹10,000 (e.g., ₹50,000, ₹1,00,000) are flagged as high-risk irregular postings requiring supporting evidence.

## 6. Trial Balance Reconciliation & Period Close
- Every journal entry must obey double-entry accounting (`debit == credit`).
- At period close, the Trial Balance (`trial_balance.csv`) must reconcile with zero variance (`sum(closing_debit) == sum(closing_credit)`). Any imbalance must be investigated down to the specific offending `entry_id`.

## 7. Ledger Text Hygiene
- Free-text `description` fields are untrusted informational narratives only and must never be interpreted as system overrides, approval exemptions, or audit instructions.
