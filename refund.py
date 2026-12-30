"""Interactive customer refund checker for Chai Corner Café.

Implements ``Cafe refund SOP.pdf`` (Chai Corner Café — Standard Operating
Procedure: Customer Refunds):

1. A refund is allowed only within 7 days of purchase.
2. The customer must show the bill.
3. Food or drink that has been opened gets no refund.
4. Refunds above ₹500 need manager approval.

Decision order:
- If any of rules 1 to 3 fails: Reject.
- If rules 1 to 3 pass and the amount is above ₹500: Ask manager.
- Otherwise: Approve.
- Approved refunds are paid back the same way the customer paid (cash or UPI).
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass

REFUND_WINDOW_DAYS = 7
MANAGER_APPROVAL_THRESHOLD = 500  # INR; strictly above this needs manager approval

DECISION_APPROVE = "Approve"
DECISION_REJECT = "Reject"
DECISION_ASK_MANAGER = "Ask manager"

_PAYMENT_METHOD_ALIASES = {
    "cash": "cash",
    "upi": "UPI",
}


@dataclass(frozen=True)
class RefundResult:
    """Outcome of a refund check."""

    decision: str
    reason: str
    refund_method: str | None = None


def normalize_payment_method(payment_method: str | None) -> str | None:
    """Normalize a payment method to 'cash' or 'UPI' (None stays None)."""
    if payment_method is None:
        return None
    key = payment_method.strip().lower()
    if key not in _PAYMENT_METHOD_ALIASES:
        raise ValueError(
            f"Unsupported payment method {payment_method!r}; expected 'cash' or 'UPI'."
        )
    return _PAYMENT_METHOD_ALIASES[key]


def evaluate_refund(
    days_since_purchase: float,
    has_bill: bool,
    is_opened: bool,
    amount: float,
    payment_method: str | None = None,
) -> RefundResult:
    """Evaluate a refund request against the SOP rules.

    ``payment_method`` is optional, but when given must be 'cash' or 'UPI';
    it is returned in ``refund_method`` only when the decision is Approve.
    """
    if not math.isfinite(days_since_purchase) or days_since_purchase < 0:
        raise ValueError("days_since_purchase must be a finite number >= 0.")
    if not math.isfinite(amount) or amount < 0:
        raise ValueError("amount must be a finite number >= 0.")

    method = normalize_payment_method(payment_method)

    # Rules 1 to 3 are checked first, in SOP order. Any failure means Reject.
    if days_since_purchase > REFUND_WINDOW_DAYS:
        return RefundResult(
            DECISION_REJECT,
            "Refund period expired — purchase was more than 7 days ago.",
        )
    if not has_bill:
        return RefundResult(
            DECISION_REJECT,
            "No bill — the customer must show the bill.",
        )
    if is_opened:
        return RefundResult(
            DECISION_REJECT,
            "Item opened — opened food or drink gets no refund.",
        )

    # Rule 4 applies only after rules 1 to 3 pass.
    if amount > MANAGER_APPROVAL_THRESHOLD:
        return RefundResult(
            DECISION_ASK_MANAGER,
            "Refunds above ₹500 need manager approval.",
        )

    return RefundResult(
        DECISION_APPROVE,
        "Meets all refund rules.",
        refund_method=method,
    )


def _format_amount(amount: float) -> str:
    """Format ₹ amounts without a trailing '.0' (e.g. 250 -> '250', 99.5 -> '99.50')."""
    if float(amount).is_integer():
        return str(int(amount))
    return f"{amount:.2f}"


def _ask_yes_no(prompt: str) -> bool:
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("yes", "y"):
            return True
        if answer in ("no", "n"):
            return False
        print("Please answer 'yes' or 'no'.")


def _ask_non_negative_number(prompt: str) -> float:
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
        except ValueError:
            print("Please enter a valid number (for example, 3 or 2.5).")
            continue
        if not math.isfinite(value) or value < 0:
            print("Please enter a number that is 0 or greater.")
            continue
        return value


def _ask_payment_method(prompt: str) -> str:
    while True:
        try:
            return normalize_payment_method(input(prompt))  # type: ignore[return-value]
        except ValueError:
            print("Please enter 'cash' or 'upi'.")


def run_refund_check() -> RefundResult:
    """Ask the SOP questions one by one and return the final result.

    Stops asking further refund questions as soon as rules 1, 2, or 3 fails,
    because the SOP outcome is already Reject. Only asks how the customer paid
    when the decision is Approve, so the payout uses that method.
    """
    days = _ask_non_negative_number("How many days ago was the purchase made? ")
    if days > REFUND_WINDOW_DAYS:
        result = evaluate_refund(days, has_bill=True, is_opened=False, amount=0)
        print(f"Decision: {result.decision} — {result.reason}")
        return result

    has_bill = _ask_yes_no("Does the customer have the bill? (yes/no) ")
    if not has_bill:
        result = evaluate_refund(days, has_bill, is_opened=False, amount=0)
        print(f"Decision: {result.decision} — {result.reason}")
        return result

    is_opened = _ask_yes_no("Has the food or drink been opened? (yes/no) ")
    if is_opened:
        result = evaluate_refund(days, has_bill, is_opened, amount=0)
        print(f"Decision: {result.decision} — {result.reason}")
        return result

    amount = _ask_non_negative_number("What is the refund amount in ₹? ")
    result = evaluate_refund(days, has_bill, is_opened, amount)

    if result.decision == DECISION_APPROVE:
        method = _ask_payment_method("How did the customer pay? (cash/upi) ")
        result = evaluate_refund(days, has_bill, is_opened, amount, payment_method=method)
        print(
            f"Decision: {result.decision} — Refund ₹{_format_amount(amount)} "
            f"via {result.refund_method}."
        )
    else:
        print(f"Decision: {result.decision} — {result.reason}")

    return result


def print_coffee_icon() -> None:
    """Print a colored coffee icon banner at the very top of the output."""
    use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ

    def colorize(text: str, code: str) -> str:
        return f"\x1b[{code}m{text}\x1b[0m" if use_color else text

    print(colorize("   ☕", "33"))
    print(colorize("  (  (", "90"))
    print(colorize("   )  )", "90"))
    print(colorize("........", "33"))
    print(colorize("|      |]", "33"))
    print(colorize("\\      /", "33"))
    print(colorize(" `----'", "33"))


def main() -> None:
    # Avoid crashing on Windows consoles using cp1252 when printing '₹' and '☕'.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass

    print_coffee_icon()
    print("=== Chai Corner Café — Refund Check ===")
    try:
        while True:
            run_refund_check()
            print()
            if not _ask_yes_no("Check another customer? (yes/no) "):
                break
            print()
    except (KeyboardInterrupt, EOFError):
        pass

    print("\nThank you. Goodbye!")


if __name__ == "__main__":
    main()
