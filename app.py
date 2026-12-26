import re
import pandas as pd
import streamlit as st

from agent import ask, extract_loan
from auth import check_login, sign_up
from logic import affordability, loan_cost, payoff

st.set_page_config(page_title="LoanLens AI", page_icon="🔍", layout="wide")


def mask_pan(pan: str) -> str:
    """Keep only the last 5 characters visible for privacy."""
    pan = pan.strip().upper()
    return f"XXXXX{pan[-5:]}" if len(pan) == 10 else ""


def validate_onboarding(
    full_name: str,
    username: str,
    email: str,
    mobile: str,
    pan: str,
    city: str,
    password: str,
    confirm_password: str,
    consent: bool,
) -> str | None:
    """Return the first validation error found, or None if everything is valid."""
    if len(full_name.strip()) < 2:
        return "Enter your full name."
    if len(username.strip()) < 3:
        return "Username must be at least 3 characters."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
        return "Enter a valid email address."
    if not re.fullmatch(r"[6-9]\d{9}", mobile.strip()):
        return "Enter a valid 10-digit Indian mobile number."
    if not re.fullmatch(r"[A-Z]{5}[0-9]{4}[A-Z]", pan.strip().upper()):
        return "Enter a valid PAN number (format: ABCDE1234F)."
    if len(city.strip()) < 2:
        return "Enter your city."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if password != confirm_password:
        return "Passwords do not match."
    if not consent:
        return "Please accept the consent checkbox to continue."
    return None


def login_screen():
    _, middle, _ = st.columns([1, 1.5, 1])
    with middle:
        st.title("LoanLens AI")
        st.write("Transparent borrowing costs, fee-trap detection & smart debt payoff.")
        login_tab, onboard_tab = st.tabs(["Log in", "Create account"])

        with login_tab, st.form("login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in", type="primary", width="stretch"):
                if check_login(username, password):
                    st.session_state.user = username.strip().lower()
                    st.session_state.profile = {
                        "full_name": username.strip(),
                        "employment": "Salaried",
                        "city": "Not set",
                        "pan_masked": "Verified",
                        "consent": True,
                    }
                    st.rerun()
                st.error("Wrong username or password.")

        with onboard_tab, st.form("onboarding"):
            col1, col2 = st.columns(2)
            full_name = col1.text_input("Full name *", placeholder="Aarav Shah")
            username = col2.text_input("Username *", placeholder="aarav123")
            email = col1.text_input("Email ID *", placeholder="aarav@example.com")
            mobile = col2.text_input("Mobile number *", placeholder="9876543210", max_chars=10)
            pan = col1.text_input("PAN number *", placeholder="ABCDE1234F", max_chars=10)
            city = col2.text_input("City *", placeholder="Ahmedabad")
            employment = st.selectbox(
                "Employment type *",
                ["Salaried", "Self-employed", "Student / First-time earner", "Freelancer / Gig worker"],
            )
            p1, p2 = st.columns(2)
            password = p1.text_input("Password * (min 8 chars)", type="password")
            confirm_password = p2.text_input("Confirm password *", type="password")
            consent = st.checkbox(
                "I consent to LoanLens AI processing my entered details for this session "
                "to calculate loan costs and repayment insights. No spam calls or lender sharing."
            )

            if st.form_submit_button("Create account & continue", type="primary", width="stretch"):
                error = validate_onboarding(
                    full_name, username, email, mobile, pan, city, password, confirm_password, consent
                )
                if error:
                    st.error(error)
                else:
                    auth_error = sign_up(username, password)
                    if auth_error:
                        st.error(auth_error)
                    else:
                        st.session_state.user = username.strip().lower()
                        st.session_state.profile = {
                            "full_name": full_name.strip(),
                            "email": email.strip(),
                            "mobile_masked": f"XXXXXX{mobile.strip()[-4:]}",
                            "pan_masked": mask_pan(pan),
                            "city": city.strip(),
                            "employment": employment,
                            "consent": consent,
                        }
                        st.rerun()

        st.divider()
        if st.button("Continue with Demo Profile (Guest)", width="stretch"):
            st.session_state.user = "guest"
            st.session_state.profile = {
                "full_name": "Demo User",
                "mobile_masked": "XXXXXX3210",
                "pan_masked": "XXXXX1234F",
                "city": "Gandhinagar",
                "employment": "Salaried",
                "consent": True,
            }
            st.rerun()


if "user" not in st.session_state:
    login_screen()
    st.stop()

profile = st.session_state.get("profile", {})

with st.sidebar:
    st.header("LoanLens AI")
    st.write(f"Signed in as **{profile.get('full_name', st.session_state.user)}**")
    st.caption(
        f"Employment: {profile.get('employment', '—')}  \n"
        f"City: {profile.get('city', '—')}  \n"
        f"PAN: `{profile.get('pan_masked', '—')}`"
    )
    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()
    st.divider()
    st.caption(
        "**Disclosure:** Calculations and AI insights are for informational purposes only "
        "and do not constitute regulated lending or credit-bureau advice. Always verify against "
        "the lender's official KFS and MITC."
    )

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