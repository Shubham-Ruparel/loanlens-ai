"""All financial calculations for LoanLens AI. Pure Python — zero AI here."""
import math

import numpy_financial as npf


def emi(principal: float, annual_rate: float, months: int) -> float:
    """Calculate fixed monthly EMI using the standard reducing-balance formula."""
    if principal <= 0 or months <= 0:
        return 0.0
    r = annual_rate / 1200.0
    if r == 0:
        return principal / months
    factor = (1.0 + r) ** months
    return principal * r * factor / (factor - 1.0)


def loan_cost(
    principal: float,
    annual_rate: float,
    months: int,
    fee: float = 0.0,
    gst: float = 0.0,
) -> dict:
    """Compute EMI, net disbursal, total repayment/interest, simple APR, and EAR."""
    if principal <= 0 or months <= 0:
        raise ValueError("Principal and tenure must be greater than zero.")

    net = principal - fee - gst
    if net <= 0:
        raise ValueError("Upfront fees + GST must be less than the loan amount.")

    pay = emi(principal, annual_rate, months)
    raw_irr = float(npf.irr([net] + [-pay] * months))
    monthly_rate = 0.0 if (math.isnan(raw_irr) or math.isinf(raw_irr)) else raw_irr

    total_repayment = pay * months
    total_interest = total_repayment - principal
    simple_apr = monthly_rate * 1200.0
    ear = ((1.0 + monthly_rate) ** 12 - 1.0) * 100.0

    return {
        "EMI": round(pay, 2),
        "Amount you receive": round(net, 2),
        "Total repayment": round(total_repayment, 2),
        "Total interest": round(total_interest, 2),
        "APR %": round(simple_apr, 2),
        "Effective annual rate %": round(ear, 2),
    }


def payoff(debts: list[dict], budget: float, method: str = "avalanche") -> dict | None:
    """Simulate Avalanche (highest rate first) or Snowball (smallest balance first).

    debts: list of dicts with keys: name, balance, rate, minimum.
    Returns None if budget cannot cover minimums or never clears the debts.
    Simplified: monthly interest accrual, fixed minimums, no prepayment penalties.
    """
    active = [dict(d) for d in debts if d.get("balance", 0) > 0]
    if not active:
        return {"months": 0, "interest": 0.0, "order": []}

    if budget < sum(d["minimum"] for d in active):
        return None

    months = 0
    total_interest = 0.0
    closed: list[str] = []

    while any(d["balance"] > 0 for d in active):
        months += 1
        if months > 600:
            return None

        money = float(budget)

        # 1. Accrue monthly interest on remaining balances
        for d in active:
            if d["balance"] > 0:
                charge = d["balance"] * (d["rate"] / 1200.0)
                d["balance"] += charge
                total_interest += charge

        # 2. Pay required minimum on every active debt first
        for d in active:
            if d["balance"] > 0:
                paid = min(d["minimum"], d["balance"])
                d["balance"] -= paid
                money -= paid

        # 3. Re-rank remaining debts each month so Snowball stays exact
        if method == "avalanche":
            priority = sorted(active, key=lambda d: (-d["rate"], d["balance"]))
        else:
            priority = sorted(active, key=lambda d: (d["balance"], -d["rate"]))

        # 4. Cascade all extra cash into priority debts
        for d in priority:
            if money <= 0:
                break
            if d["balance"] > 0:
                paid = min(money, d["balance"])
                d["balance"] -= paid
                money -= paid

        # 5. Record newly closed debts
        for d in active:
            if d["balance"] < 0.01 and d["name"] not in closed:
                d["balance"] = 0.0
                closed.append(d["name"])

    return {
        "months": months,
        "interest": round(total_interest, 2),
        "order": closed,
    }


def affordability(
    take_home: float,
    essentials: float,
    other: float,
    minimums: float,
    savings: float,
) -> dict:
    """Assess monthly surplus and suggest a 5% emergency-savings buffer when below 3 months."""
    surplus = take_home - essentials - other - minimums
    to_savings = 0.0
    if surplus > 0 and savings < 3.0 * essentials:
        to_savings = min(0.05 * take_home, surplus)
    extra_for_debt = max(surplus - to_savings, 0.0)
    months_covered = (savings / essentials) if essentials > 0 else 0.0

    return {
        "surplus": round(surplus, 2),
        "to_savings": round(to_savings, 2),
        "extra_for_debt": round(extra_for_debt, 2),
        "months_covered": round(months_covered, 2),
    }


if __name__ == "__main__":
    print("=== Offer A vs Offer B ===")
    print("Offer A:", loan_cost(100000, 12.0, 12, fee=2000, gst=360))
    print("Offer B:", loan_cost(100000, 10.5, 12, fee=5000, gst=900))
    print("BNPL Trap:", loan_cost(12000, 0.0, 3, fee=300, gst=54))

    print("\n=== Payoff Simulation ===")
    sample_debts = [
        {"name": "Personal loan", "balance": 60000.0, "rate": 14.0, "minimum": 3000.0},
        {"name": "Credit card", "balance": 25000.0, "rate": 42.0, "minimum": 1500.0},
        {"name": "BNPL", "balance": 8000.0, "rate": 0.0, "minimum": 2000.0},
    ]
    print("Avalanche:", payoff(sample_debts, 10000, "avalanche"))
    print("Snowball:", payoff(sample_debts, 10000, "snowball"))

    print("\n=== Affordability (₹45k Take-Home) ===")
    print(affordability(45000, 22000, 5000, 11000, 20000))