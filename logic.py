"""Pure calculations. Rates are annual percentages and amounts are rupees."""
from math import expm1, log1p, isfinite


def emi(principal, annual_rate, months):
    if not (principal > 0 and annual_rate >= 0 and isinstance(months, int) and months > 0):
        raise ValueError("Invalid loan amount, rate or term")
    r = annual_rate / 1200
    return principal * r / -expm1(-months * log1p(r)) if r else principal / months


def loan_cost(principal, annual_rate, months, fee=0.0, gst=0.0):
    if not all(map(isfinite, (principal, annual_rate, fee, gst))) or min(fee, gst) < 0:
        raise ValueError("Invalid loan terms")
    net = principal - (fee + gst)
    if net <= 0:
        raise ValueError("Fees must be below principal")
    pay = emi(principal, annual_rate, months)
    # Solve PV(instalments) = net proceeds. PV decreases monotonically in i.
    low, high = annual_rate / 1200, pay / net
    if net < principal:
        for _ in range(80):
            i = (low + high) / 2
            pv = pay * -expm1(-months * log1p(i)) / i
            if pv > net:
                low = i
            else:
                high = i
    return {
        "EMI": round(pay, 2),
        "Amount you receive": round(net, 2),
        "Total repayment": round(pay * months, 2),
        "Total interest": round(pay * months - principal, 2),
        "APR %": round(low * 1200, 2),
        "Effective annual rate %": round(expm1(12 * log1p(low)) * 100, 2),
    }


def schedule(principal, rate, months):
    """Monthly amortisation, with rounding only for display."""
    payment = emi(principal, rate, months)
    rows = []
    for month in range(1, months + 1):
        interest = principal * rate / 1200
        repaid = principal if month == months else min(payment - interest, principal)
        principal -= repaid
        rows.append({"Month": month, "EMI": round(payment, 2), "Principal": round(repaid, 2),
                     "Interest": round(interest, 2), "Balance": round(principal, 2)})
    return rows


def payoff(debts, budget, method="avalanche"):
    """debts: dicts with name, balance, rate, minimum. Returns None if never cleared.
    Simplified: monthly interest, fixed minimums, no fees."""
    debts = [dict(d) for d in debts if d["balance"] > 0]
    if budget < sum(d["minimum"] for d in debts):
        return None
    key = (lambda d: -d["rate"]) if method == "avalanche" else (lambda d: d["balance"])
    order = sorted(debts, key=key)
    months, interest, closed = 0, 0.0, []
    balances = [round(sum(d["balance"] for d in order), 2)]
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
            paid = min(max(money, 0), d["balance"])
            d["balance"] -= paid
            money -= paid
        for d in order:
            if d["balance"] < 0.01 and not d.get("_closed"):
                d["balance"] = 0
                closed.append(d["name"])
                d["_closed"] = True
        balances.append(round(sum(d["balance"] for d in order), 2))
    return {"months": months, "interest": round(interest, 2), "order": closed, "balances": balances}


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
