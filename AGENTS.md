# AGENTS.md — Chai Corner Café Refund Agent

Guidelines for AI coding agents working in this repository.

## Project Overview

This project implements a customer refund decision agent for **Chai Corner Café**.
All refund decisions must strictly follow the café's Standard Operating Procedure (SOP).

## Authoritative Reference (Source of Truth)

- **File:** [`Cafe refund SOP.pdf`](./Cafe%20refund%20SOP.pdf)
- **Title:** *Chai Corner Café — Standard Operating Procedure: Customer Refunds*
- Always consult `Cafe refund SOP.pdf` before creating or modifying refund logic.
- **Do not delete, rename, move, or edit `Cafe refund SOP.pdf`.**
- If any code, prompt, test, or summary conflicts with the PDF, the **PDF wins**.
- Tip for agents without native PDF support: extract text with Python (`pypdf.PdfReader("Cafe refund SOP.pdf")`) and write output using UTF-8 encoding (the SOP contains the `₹` symbol).

## Implementation Language & Format

- **The agent must be implemented in Python** (Python 3.10+).
- Write the agent as a Python file (e.g., `agent.py`) with standard-library-only dependencies unless a dependency is clearly justified.
- Keep the code simple, readable, and deterministic — no external API calls needed for rule evaluation.
- Expose a clear, reusable function (e.g., `evaluate_refund(...)`) that returns:
  - the decision (`"Approve"`, `"Reject"`, or `"Ask manager"`), and
  - the refund method when approved (`"cash"` or `"UPI"`), matching how the customer originally paid.
- Include tests (e.g., `unittest` or `pytest`) covering every rule and boundary case, and run them after any change.

## SOP Summary (from `Cafe refund SOP.pdf`)

### Refund Rules

1. **Time limit:** A refund is allowed only **within 7 days** of purchase.
2. **Proof of purchase:** The customer **must show the bill**.
3. **Condition of item:** Food or drink that **has been opened gets no refund**.
4. **High-value limit:** Refunds **above ₹500** need **manager approval**.

### Decision Order (apply in this exact sequence)

| Condition | Decision |
| --- | --- |
| Any of rules 1, 2, or 3 fails | `Reject` |
| Rules 1–3 pass AND amount is above ₹500 | `Ask manager` |
| Otherwise | `Approve` |

### Payout Method

- Refunds are paid back **the same way the customer paid** — either **cash** or **UPI**.
- Never switch payment methods on an approved refund.

## Important Edge Cases

- **Exactly ₹500:** Does **not** exceed ₹500 → `Approve` (if rules 1–3 pass). Only amounts **strictly greater than ₹500** require `Ask manager`.
- **Boundary of 7 days:** "Within 7 days of purchase" means 7 days or less (`<= 7` days) qualifies; more than 7 days fails rule 1.
- **Rule 4 never rescues rules 1–3:** Manager approval is **only** asked when rules 1–3 all pass. An opened item older than 7 days without a bill is `Reject`, never `Ask manager`.
- **Invalid payment methods:** Only `cash` and `UPI` are supported payout methods per the SOP; flag or reject unsupported methods rather than guessing.

## Guardrails for Agents

- Do not invent exceptions (loyalty members, partial refunds, store credit, etc.) that are not in the SOP.
- Do not auto-approve refunds above ₹500; they must go to `Ask manager`.
- Keep currency in INR (`₹`) and preserve the exact decision labels: `Approve`, `Reject`, `Ask manager`.
