"""Unit tests for refund.py (standard library only).

Run with: python -m unittest -v
"""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from refund import (
    DECISION_APPROVE,
    DECISION_ASK_MANAGER,
    DECISION_REJECT,
    evaluate_refund,
    run_refund_check,
)


class EvaluateRefundTests(unittest.TestCase):
    def test_day_boundary_within_seven_days(self) -> None:
        self.assertEqual(evaluate_refund(7, True, False, 100).decision, DECISION_APPROVE)
        self.assertEqual(evaluate_refund(0, True, False, 100).decision, DECISION_APPROVE)
        self.assertEqual(evaluate_refund(7.01, True, False, 100).decision, DECISION_REJECT)
        self.assertEqual(evaluate_refund(8, True, False, 100).decision, DECISION_REJECT)

    def test_missing_bill_rejects_even_above_500(self) -> None:
        result = evaluate_refund(1, False, False, 1000, payment_method="cash")
        self.assertEqual(result.decision, DECISION_REJECT)
        self.assertIsNone(result.refund_method)

    def test_opened_item_rejects_even_above_500(self) -> None:
        result = evaluate_refund(1, True, True, 1000, payment_method="upi")
        self.assertEqual(result.decision, DECISION_REJECT)
        self.assertIsNone(result.refund_method)

    def test_manager_threshold_is_strictly_above_500(self) -> None:
        self.assertEqual(evaluate_refund(2, True, False, 500).decision, DECISION_APPROVE)
        self.assertEqual(evaluate_refund(2, True, False, 500.01).decision, DECISION_ASK_MANAGER)
        self.assertEqual(evaluate_refund(2, True, False, 650).decision, DECISION_ASK_MANAGER)

    def test_refund_paid_back_via_original_payment_method(self) -> None:
        cash = evaluate_refund(1, True, False, 200, payment_method="cash")
        upi = evaluate_refund(1, True, False, 200, payment_method="upi")
        upper_upi = evaluate_refund(1, True, False, 200, payment_method=" UPI ")
        self.assertEqual(cash.refund_method, "cash")
        self.assertEqual(upi.refund_method, "UPI")
        self.assertEqual(upper_upi.refund_method, "UPI")

    def test_unsupported_payment_method_flagged(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_refund(1, True, False, 200, payment_method="card")

    def test_negative_values_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_refund(-1, True, False, 100)
        with self.assertRaises(ValueError):
            evaluate_refund(1, True, False, -50)


class InteractiveFlowTests(unittest.TestCase):
    def _run_with_answers(self, answers: list[str]) -> tuple[str, list[str]]:
        asked: list[str] = []
        remaining = list(answers)

        def fake_input(prompt: str) -> str:
            asked.append(prompt)
            if not remaining:
                raise AssertionError(f"Unexpected extra prompt: {prompt!r}")
            return remaining.pop(0)

        buffer = io.StringIO()
        with patch("builtins.input", fake_input), redirect_stdout(buffer):
            result = run_refund_check()
        self.assertEqual(remaining, [], "Not all provided answers were used")
        return buffer.getvalue(), asked

    def test_approve_flow_asks_payment_method_last(self) -> None:
        output, asked = self._run_with_answers(
            ["3", "yes", "no", "250", "UPI"]
        )
        self.assertEqual(len(asked), 5)
        self.assertIn("Decision: Approve — Refund ₹250 via UPI.", output)

    def test_reject_after_days_stops_immediately(self) -> None:
        output, asked = self._run_with_answers(["10"])
        self.assertEqual(len(asked), 1)
        self.assertIn("Decision: Reject", output)

    def test_reject_after_no_bill_stops_immediately(self) -> None:
        output, asked = self._run_with_answers(["2", "no"])
        self.assertEqual(len(asked), 2)
        self.assertIn("Decision: Reject", output)

    def test_reject_after_opened_stops_immediately(self) -> None:
        output, asked = self._run_with_answers(["2", "yes", "yes"])
        self.assertEqual(len(asked), 3)
        self.assertIn("Decision: Reject", output)

    def test_ask_manager_does_not_ask_payment_method(self) -> None:
        output, asked = self._run_with_answers(["1", "yes", "no", "600"])
        self.assertEqual(len(asked), 4)
        self.assertIn("Decision: Ask manager — Refunds above ₹500 need manager approval.", output)

    def test_invalid_inputs_reprompt(self) -> None:
        output, _ = self._run_with_answers(
            ["abc", "-1", "3", "maybe", "y", "n", "99.5", "card", "cash"]
        )
        self.assertIn("Decision: Approve — Refund ₹99.50 via cash.", output)


if __name__ == "__main__":
    unittest.main()
