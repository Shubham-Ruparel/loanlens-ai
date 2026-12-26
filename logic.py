"""All money calculations. No AI here."""
import numpy_financial as npf


def emi(principal, annual_rate, months):
    r = annual_rate / 1200
    if r == 0:
        return principal / months
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def loan_cost(principal, annual_rate, months, fee=0.0, gst=0.0):
    pay = emi(principal, annual_rate, months)
    net = principal - fee - gst
    monthly = npf.irr([net] + [-pay] * months)
    return {
        "EMI": round(pay, 2),
        "Amount you receive": round(net, 2),
        "Total repayment": round(pay * months, 2),
        "Total interest": round(pay * months - principal, 2),
        "APR %": round(float(monthly) * 1200, 2),
        "Effective annual rate %": round(((1 + float(monthly)) ** 12 - 1) * 100, 2),
    }


def payoff(debts, budget, method="avalanche"):
    """debts: dicts with name, balance, rate, minimum. Returns None if never cleared.
    Simplified: monthly interest, fixed minimums, no fees."""
    debts = [dict(d) for d in debts if d["balance"] > 0]
    if budget < sum(d["minimum"] for d in debts):
        return None
    key = (lambda d: -d["rate"]) if method == "avalanche" else (lambda d: d["balance"])
    order = sorted(debts, key=key)
    months, interest, closed = 0, 0.0, []
    while any(d["balance"] > 0 for d in order):
        months += 1
        if months > 600:
            return None
        money = budget
        for d in order:
            charge = d["balance"] * d["rate"] / 1200
            d["balance"] += charge
            interest += charge
        for d in order:  # minimums first
            paid = min(d["minimum"], d["balance"])
            d["balance"] -= paid
            money -= paid
        for d in order:  # extra goes to the target debt
            paid = min(money, d["balance"])
            d["balance"] -= paid
            money -= paid
        for d in order:
            if d["balance"] < 0.01 and d["name"] not in closed:
                d["balance"] = 0
                closed.append(d["name"])
    return {"months": months, "interest": round(interest, 2), "order": closed}


def affordability(take_home, essentials, other, minimums, savings):
    surplus = take_home - essentials - other - minimums
    to_savings = 0.0
    if surplus > 0 and savings < 3 * essentials:
        to_savings = min(0.05 * take_home, surplus)
    return {
        "surplus": surplus,
        "to_savings": to_savings,
        "extra_for_debt": max(surplus - to_savings, 0),
        "months_covered": savings / essentials if essentials else 0,
    }
