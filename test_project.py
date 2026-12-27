"""Run with python -m unittest -v from the project root."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

import auth
from agent import local_answer
from documents import read_local, sample_pdf
from logic import affordability, loan_cost, payoff, schedule
from models import LoanOffer


class ProjectTests(unittest.TestCase):
    def test_fee_comparison(self):
        a = loan_cost(100000, 12, 12, 2000, 360)
        b = loan_cost(100000, 10.5, 12, 5000, 900)
        self.assertGreater(a["EMI"], b["EMI"])
        self.assertEqual(a["APR %"], 16.56)
        self.assertEqual(b["Effective annual rate %"], 24.57)
        self.assertAlmostEqual(b["Total repayment"] + 5900 - a["Total repayment"] - 2360, 2699.77)

    def test_zero(self):
        self.assertEqual(loan_cost(12000, 0, 3)["APR %"], 0)
        self.assertGreater(loan_cost(12000, 0, 3, 300, 54)["APR %"], 0)

    def test_invalid(self):
        for args in [(1000, 12, 0), (1000, -1, 12), (1000, 12, 10, 900, 100)]:
            with self.assertRaises(ValueError):
                loan_cost(*args)
        with self.assertRaises(ValueError):
            LoanOffer(tenure_months=-1)

    def test_long_term(self):
        self.assertEqual(loan_cost(2000000, 8, 360)["APR %"], 8)
        rows = schedule(2000000, 8, 360)
        self.assertEqual(rows[-1]["Balance"], 0)
        self.assertAlmostEqual(sum(r["Principal"] for r in rows), 2000000, delta=1)

    def test_payoff(self):
        debts = [dict(name="Card", balance=5000, minimum=500, rate=36),
                 dict(name="Loan", balance=1200, minimum=100, rate=9)]
        self.assertIsNone(payoff(debts, 599))
        a = payoff(debts, 1250)
        b = payoff(debts, 1250, "snowball")
        self.assertLess(a["interest"], b["interest"])
        self.assertEqual(b["order"][0], "Loan")
        self.assertEqual(a["balances"][-1], 0)
        self.assertEqual(a["months"] + 1, len(a["balances"]))
        self.assertEqual(debts[0]["balance"], 5000)

    def test_budget(self):
        data = affordability(45000, 22000, 5000, 6500, 15000)
        self.assertEqual(data["extra_for_debt"], 9250)
        self.assertEqual(affordability(1000, 1500, 0, 0, 0)["extra_for_debt"], 0)

    def test_statement(self):
        offer = read_local(sample_pdf())
        self.assertEqual(offer.processing_fee + offer.gst, 5900)
        self.assertEqual(len(offer.required_docs), 3)
        self.assertIn("Income statement", local_answer("documents", {}, None, None, 0, 0, 0, "", offer))
        with self.assertRaises(ValueError):
            read_local(b"wrong type")

    def test_login(self):
        with TemporaryDirectory() as folder, patch.object(auth, "DB", Path(folder)/"test.db"):
            self.assertIsNone(auth.sign_up("Example", "Example123!"))
            self.assertTrue(auth.check_login("example", "Example123!"))
            self.assertFalse(auth.check_login("example", "wrong"))
            self.assertIsNotNone(auth.sign_up("EXAMPLE", "Example123!"))

    def test_guest_session(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file("app.py", default_timeout=20).run()
        def press(label):
            next(b for b in app.button if b.label == label).click().run()
            self.assertFalse(app.exception)
        press("Explore as guest")
        press("Try two sample offers")
        self.assertEqual(len(app.session_state.offers), 2)
        press("Add to comparison")
        self.assertEqual(len(app.session_state.offers), 3)
        press("Offer A (Fair)")
        press("Clear all")
        self.assertFalse(app.session_state.offers)
        press("Use my budget")
        self.assertEqual(app.session_state.debt_budget_input, 15750)
        press("Compare my loan offers and point out any hidden fee traps or trade-offs.")
        self.assertIn("Local answer", app.session_state.chat_history[-1]["content"])
        press("Clear chat")
        press("Log out")


if __name__ == "__main__":
    unittest.main()
