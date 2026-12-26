import pandas as pd
import streamlit as st

from agent import ask, extract_loan
from auth import check_login, sign_up
from logic import affordability, loan_cost, payoff

st.set_page_config(page_title="LoanLens AI", page_icon="🔍", layout="wide")


def login_screen():
    _, middle, _ = st.columns([1, 1.2, 1])
    with middle:
        st.title("LoanLens AI")
        st.write("Know what a loan really costs before you sign.")
        login, create = st.tabs(["Log in", "Create account"])
        with login, st.form("login"):
            name = st.text_input("Username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in", type="primary", width="stretch"):
                if check_login(name, password):
                    st.session_state.user = name.strip().lower()
                    st.rerun()
                st.error("Wrong username or password.")
        with create, st.form("signup"):
            name = st.text_input("Choose a username")
            password = st.text_input("Choose a password", type="password")
            if st.form_submit_button("Create account", width="stretch"):
                error = sign_up(name, password)
                if error:
                    st.error(error)
                else:
                    st.success("Account created. Now log in.")


if "user" not in st.session_state:
    login_screen()
    st.stop()

with st.sidebar:
    st.header("LoanLens AI")
    st.write(f"Signed in as **{st.session_state.user}**")
    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()
    st.caption("Use sample documents only.")

st.title("See what borrowing really costs")
offers = st.session_state.setdefault("offers", {})

loan_tab, debt_tab, budget_tab, chat_tab = st.tabs(
    ["Compare loans", "Pay off debts", "My budget", "Ask a question"])

with loan_tab:
    form, results = st.columns([1, 1.6], gap="large")
    with form:
        pdf = st.file_uploader("Loan offer or KFS (PDF)", type="pdf")
        if pdf and st.button("Read document"):
            try:
                st.session_state.found = extract_loan(pdf.getvalue())
            except Exception as error:
                st.error(f"Could not read it. Check your API key or enter values below. ({error})")
        found = st.session_state.get("found")
        if found:
            with st.expander("Check what was read", expanded=True):
                st.json(found.model_dump())

        def value(field, default):
            result = getattr(found, field, None)
            return default if result is None else result

        with st.container(border=True):
            name = st.text_input("Offer name", value("lender", "Offer 1"))
            principal = st.number_input("Loan amount (₹)", 1000.0, value=float(value("principal", 100000)))
            left, right = st.columns(2)
            rate = left.number_input("Interest (% a year)", 0.0, value=float(value("annual_rate", 12)))
            months = right.number_input("Tenure (months)", 1, value=int(value("tenure_months", 12)))
            fee = left.number_input("Processing fee (₹)", 0.0, value=float(value("processing_fee", 2000)))
            gst = right.number_input("GST on fee (₹)", 0.0, value=float(value("gst", 360)))
            if st.button("Add to comparison", type="primary", width="stretch"):
                if fee + gst >= principal:
                    st.error("Fees must be less than the loan amount.")
                else:
                    offers[name] = {"Loan amount": principal, "Months": months,
                                    **loan_cost(principal, rate, months, fee, gst)}
    with results:
        if not offers:
            st.info("Add an offer to see its EMI, APR and total cost here.")
        else:
            for offer, cost in offers.items():
                with st.container(border=True):
                    st.subheader(offer)
                    one, two, three = st.columns(3)
                    one.metric("Monthly EMI", f"₹{cost['EMI']:,.0f}")
                    two.metric("APR", f"{cost['APR %']}%")
                    three.metric("Total interest", f"₹{cost['Total interest']:,.0f}")
            st.dataframe(pd.DataFrame(offers))

with debt_tab:
    table = st.data_editor(pd.DataFrame([
        {"name": "Personal loan", "balance": 60000.0, "rate": 14.0, "minimum": 3000.0},
        {"name": "Credit card", "balance": 25000.0, "rate": 42.0, "minimum": 1500.0},
        {"name": "BNPL", "balance": 8000.0, "rate": 0.0, "minimum": 2000.0},
    ]), num_rows="dynamic")
    debts = table.dropna().to_dict("records")
    minimums = sum(d["minimum"] for d in debts)
    budget = st.number_input("Monthly repayment budget (₹)", 0.0, value=10000.0)
    plans = {m: payoff(debts, budget, m) for m in ("avalanche", "snowball")}
    for column, (method, plan) in zip(st.columns(2), plans.items()):
        column.subheader(method.title())
        if plan:
            column.metric("Total interest", f"₹{plan['interest']:,.0f}")
            column.write(f"Debt-free in {plan['months']} months")
            column.write("Closing order: " + ", ".join(plan["order"]))
        else:
            column.warning(f"Budget is too low. Minimum payments total ₹{minimums:,.0f}.")
    st.caption("Estimate only. Card and BNPL rules differ by provider.")

with budget_tab:
    take_home = st.number_input("Monthly take-home (₹)", 0.0, value=45000.0)
    essentials = st.number_input("Essential expenses (₹)", 0.0, value=22000.0)
    other = st.number_input("Other expenses (₹)", 0.0, value=5000.0)
    savings = st.number_input("Emergency savings (₹)", 0.0, value=15000.0)
    result = affordability(take_home, essentials, other, minimums, savings)
    st.metric("Monthly surplus after minimum payments", f"₹{result['surplus']:,.0f}")
    if result["surplus"] <= 0:
        st.error("Cash flow has no surplus. Don't plan extra repayments yet.")
    else:
        st.write(f"Suggested: save ₹{result['to_savings']:,.0f}, "
                 f"extra to debt up to ₹{result['extra_for_debt']:,.0f}.")
    st.write(f"Savings cover {result['months_covered']:.1f} months of essentials.")

with chat_tab:
    language = st.selectbox("Language", ["English", "Hindi", "Gujarati"])
    question = st.text_input("Your question")
    if st.button("Ask") and question:
        context = f"Offers: {offers}\nDocument: {found}\nDebts: {debts}\nPlans: {plans}\nBudget: {result}"
        try:
            st.write(ask(question, context, language))
        except Exception as error:
            st.error(f"No answer. Check your API key. ({error})")
