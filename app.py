import datetime
import re

import pandas as pd
import streamlit as st

from agent import ask, extract_loan
from auth import check_login, sign_up
from logic import affordability, loan_cost, payoff

from html import escape

st.set_page_config(page_title="LoanLens AI", page_icon=":material/finance:", layout="wide")

st.html("""
<style>
[data-testid=stMainBlockContainer]{max-width:1300px;padding:3.4rem 3.5vw 3rem}
[data-testid=stHeader]{background:transparent;height:2.7rem;pointer-events:none}
[data-testid=stToolbar]{pointer-events:auto}
[data-testid=stVerticalBlockBorderWrapper], [data-testid=stVerticalBlock][data-border="true"],
[data-testid=stExpander] details,.st-key-entry,.st-key-summary,[class*="st-key-panel_"],.st-key-access{background:white;border-radius:13px}
[data-testid=stForm]{padding:0;border:none}
[data-baseweb=input],[data-baseweb=select]>div{background:white}
[data-baseweb=tab-list]{gap:32px;border-bottom:1px solid #d5e0e4}
[data-baseweb=tab] p{font-size:15px;font-weight:550}
[data-baseweb=tab]{height:44px}
[data-testid=stMetricValue]{font-size:clamp(18px,1.7vw,26px);font-weight:600;letter-spacing:-.03em}
[data-testid=stMetricLabel] p,[data-testid=stWidgetLabel] p{font-size:14px;color:#425965}
[data-testid=stHeading] h3{font-size:1.23rem;letter-spacing:-.025em;padding:0 0 11px}
.ll-brand{display:flex;align-items:center;gap:10px;font-size:24px;letter-spacing:-1px;font-weight:750}
.ll-mark{width:33px;height:33px;background:#0b675e;display:flex;align-items:end;justify-content:center;gap:3px;padding:7px;border-radius:9px}
.ll-mark i{background:white;width:4px;height:45%;border-radius:1px}
.ll-mark i:nth-child(2){height:72%}.ll-mark i:last-child{height:100%;background:#9de7ce}
.ll-heading{font-size:30px;letter-spacing:-1.1px;font-weight:690;line-height:1.2;margin:10px 0 5px}
.ll-muted{font-size:15px;color:#526977}
.ll-top{background:#103c42;color:white;border-radius:10px;display:flex;align-items:center;justify-content:space-between;padding:21px 26px;gap:10px;flex-wrap:wrap}
.ll-top small{display:block;font-size:14px;color:#c5e3df}
.ll-top strong{display:block;font-size:32px;letter-spacing:-1px;line-height:1.35}
.ll-top b{font-size:21px}
.ll-break{display:flex;align-items:center;gap:6%;margin:15px 8px;flex-wrap:wrap}
.ll-ring{width:28%;max-width:143px;aspect-ratio:1;border-radius:50%;display:grid;place-items:center}
.ll-ring:after{content:"";width:72%;height:72%;background:white;border-radius:50%}
.ll-ledger{flex:1;min-width:190px}
.ll-line{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:15px;padding:8px 0;flex-wrap:wrap}
.ll-line i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:9px}
.ll-total{border-top:1px solid #dbe5e7;margin-top:4px;padding-top:12px;font-weight:650}
.ll-rates{display:grid;grid-template-columns:repeat(3,1fr);background:#eff5f5;border-radius:8px;padding:15px;gap:8px;color:#47606a;font-size:14px}
.ll-rates b{display:block;font-size:20px;color:#153740}
.ll-table{overflow:auto}
.ll-table table{width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
.ll-table :is(th,td){text-align:right;border:0;border-bottom:1px solid #e0e8ea;padding:10px;font-size:15px}
.ll-table :is(th,td):first-child{text-align:left;position:sticky;left:0;background:white}
.ll-table th{background:#eff5f5}.ll-best{color:#096b60;font-weight:bold;background:#e6f6f1}
.ll-intro{margin:10vh auto 0;max-width:470px}
.ll-intro strong{display:block;font-size:clamp(34px,4vw,54px);font-weight:650;line-height:1.08;letter-spacing:-2px;margin:36px 0 20px}
.ll-intro section{font-size:18px;color:#506772;line-height:1.6}
@media(max-width:760px){
[data-testid=stMainBlockContainer]{padding:3rem 16px 2rem}
.st-key-masthead [data-testid=stHorizontalBlock],.st-key-entry [data-testid=stHorizontalBlock]{flex-wrap:nowrap;gap:8px}
.st-key-masthead [data-testid=stColumn],.st-key-entry [data-testid=stColumn]{min-width:0!important;flex:1 1 50%!important}
.ll-brand{font-size:19px;gap:6px}
.ll-intro{margin:0;max-width:none}.ll-intro strong,.ll-intro section{display:none}
.ll-heading{font-size:25px}[data-baseweb=tab-list]{gap:16px}
[data-baseweb=tab] p{font-size:13px}.ll-top{padding:15px}.ll-top strong{font-size:25px}
.ll-ring{display:none}.ll-rates{padding:10px;font-size:12px}.ll-rates b{font-size:16px}
}
</style>
""")

BRAND = """<div class="ll-brand"><span class="ll-mark"><i></i><i></i><i></i></span>
<span>LoanLens <span style="color:#097669">AI</span></span></div>"""


def heading(title, description):
    st.html(f'<div class="ll-heading">{title}</div><div class="ll-muted">{description}</div>')


def money(amount):
    """Group rupees in lakhs and crores."""
    digits, paise = f"{amount:.2f}".split(".")
    digits = re.sub(r"(\d)(?=(\d\d)*\d{3}$)", r"\1,", digits)
    return "₹" + digits + ("." + paise if paise != "00" else "")


def preview(cost):
    principal = cost["Loan amount"]
    total = cost["Total true outflow"]
    interest = cost["Total repayment"] - principal
    a = principal / total * 100
    b = cost["Total repayment"] / total * 100
    rows = "".join(
        f'<div class="ll-line"><span><i style="background:{color}"></i>{label}</span><b>{money(value)}</b></div>'
        for label, value, color in [
            ("Principal", principal, "#098577"),
            ("Interest", interest, "#4b79cb"),
            ("Fees & GST", cost["Fee + GST"], "#e5a234"),
        ]
    )
    st.html(f"""
    <div class="ll-top">
      <div><small>Monthly EMI</small><strong>{money(cost['EMI'])}</strong></div>
      <div><small>You receive</small><b>{money(cost['Amount you receive'])}</b></div>
    </div>
    <div class="ll-break">
      <div class="ll-ring" style="background:conic-gradient(#098577 {a}%,#4b79cb {a}% {b}%,#e5a234 {b}%)"></div>
      <div class="ll-ledger">{rows}
      <div class="ll-line ll-total"><span>Total outflow</span><b>{money(total)}</b></div></div>
    </div>
    <div class="ll-rates">
      <div>Advertised<b>{cost['Advertised %']:g}%</b></div>
      <div>Simple APR<b>{cost['APR %']:.2f}%</b></div>
      <div>Effective rate<b>{cost['Effective annual rate %']:.2f}%</b></div>
    </div>""")


def comparison(offers, winner):
    rows = []
    for label, field, fmt in [
        ("Loan amount", "Loan amount", money),
        ("Term", "Months", lambda x: f"{x} months"),
        ("Monthly EMI", "EMI", money),
        ("Fees & GST", "Fee + GST", money),
        ("You receive", "Amount you receive", money),
        ("Total outflow", "Total true outflow", money),
        ("Advertised", "Advertised %", lambda x: f"{x:g}%"),
        ("Simple APR", "APR %", lambda x: f"{x:.2f}%"),
        ("Effective rate", "Effective annual rate %", lambda x: f"{x:.2f}%"),
        ("EAR − advertised", None, lambda x: f"{x:+.2f} pp"),
    ]:
        cells = []
        for name, c in offers.items():
            value = c[field] if field else c["Effective annual rate %"] - c["Advertised %"]
            best = field == "Total true outflow" and value == winner[field] and len(offers) > 1
            css = "ll-best" if best else ""
            cells.append(f'<td class="{css}">{fmt(value)}</td>')
        rows.append(f'<tr><td>{label}</td>{"".join(cells)}</tr>')
    headers = "".join(f"<th>{escape(n)}</th>" for n in offers)
    st.html(f'<div class="ll-table"><table><thead><tr><th>Loan terms</th>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')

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
    intro, middle = st.columns([1, 1.1], gap="medium")
    with intro:
        st.html('<div class="ll-intro">' + BRAND + """
        <strong>What will your loan really cost?</strong>
        <section>Compare offers after fees and taxes, plan repayments and see how each EMI fits your monthly budget.</section></div>""")
    with middle:
        with st.container(border=True, key="access"):
            login_tab, onboard_tab = st.tabs(["Log in", "Create account"])

            with login_tab, st.form("login"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Log in →", type="primary", width="stretch"):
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

                if st.form_submit_button("Create account & continue →", type="primary", width="stretch"):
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
            if st.button("Explore as guest", type="secondary", width="stretch"):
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


# ---------------------------------------------------------------------------
# Small Helpers
# ---------------------------------------------------------------------------
def build_offer_record(principal: float, rate: float, months: int, fee: float, gst: float) -> dict:
    """Compute all metrics for a loan offer using exact Python math."""
    cost = loan_cost(principal, rate, months, fee, gst)
    upfront = round(fee + gst, 2)
    return {
        "Loan amount": round(principal, 2),
        "Months": int(months),
        "Advertised %": round(rate, 2),
        "Fee + GST": upfront,
        **cost,
        "Total true outflow": round(cost["Total repayment"] + upfront, 2),
    }


def projected_date_label(months_ahead: int) -> str:
    """Return a clean projected debt-free label like 'Nov 2027'."""
    today = datetime.date.today()
    total_months = (today.month - 1) + int(months_ahead)
    year = today.year + total_months // 12
    month = (total_months % 12) + 1
    return datetime.date(year, month, 1).strftime("%b %Y")


def run_safe_ai(question: str, context: str, language: str, style: str) -> str:
    """Wrapper adding clear formatting instructions to agent.ask()."""
    styled_question = (
        f"[Response style: {style}. Use clean bullet points and headings when helpful. "
        f"Base every number strictly on the provided data.]\n\n{question}"
    )
    return ask(styled_question, context, language)


login_slot = st.empty()
if "user" not in st.session_state:
    with login_slot.container():
        login_screen()
    st.stop()

profile = st.session_state.get("profile", {})


with st.container(key="masthead"):
    brand, account = st.columns([5, 1.25], vertical_alignment="center")
brand.html(BRAND)
with account.popover("Account", icon=":material/person:", width="stretch"):
    st.text(profile.get("full_name", st.session_state.user))
    st.caption(f"{profile.get('employment', '—')} · {profile.get('city', '—')}")
    st.text("PAN  " + profile.get("pan_masked", "—"))
    app_language = st.selectbox("Preferred language", ["English", "Hindi", "Gujarati"], key="global_lang")
    if st.button("Log out", width="stretch"):
        st.session_state.clear()
        st.rerun()

# Persistent session containers
offers = st.session_state.setdefault("offers", {})
st.session_state.setdefault("pdf_version", 0)
st.session_state.setdefault("chat_history", [])
st.session_state.setdefault("kfs_summary", None)

loan_tab, debt_tab, budget_tab, chat_tab = st.tabs(
    ["Compare loans", "Debt payoff", "My budget", "AI advisor"]
)

with loan_tab:
    title, demo = st.columns([4, 1.15], vertical_alignment="bottom")
    with title:
        heading("Compare loan offers", "Check how interest, processing fees and GST affect your repayments.")
    if demo.button("Try two sample offers", width="stretch"):
        offers["Offer A (Fair)"] = build_offer_record(100000.0, 12.0, 12, 2000.0, 360.0)
        offers["Offer B (Fee Trap)"] = build_offer_record(100000.0, 10.5, 12, 5000.0, 900.0)
        st.rerun()

    form_col, results_col = st.columns([1, 1.24], gap="medium")
    with form_col:
        with st.container(border=True, key="entry"):
            st.subheader("Offer details")
            with st.expander("Import a Key Facts Statement (PDF)", icon=":material/upload_file:"):
                pdf = st.file_uploader("Upload sample loan offer or KFS (PDF)", type="pdf")
                c_read, c_sum = st.columns(2)
                if c_read.button("Extract terms", type="primary", width="stretch", disabled=pdf is None):
                    with st.spinner("Reading PDF with Gemini..."):
                        try:
                            extracted = extract_loan(pdf.getvalue())
                            st.session_state.found = extracted
                            st.session_state.kfs_summary = None
                            st.session_state.pdf_version += 1
                            st.rerun()
                        except Exception as error:
                            st.error(f"Could not read PDF. Check API key or enter values below. ({error})")

                found = st.session_state.get("found")
                if c_sum.button(f"Summarize", type="secondary", width="stretch", disabled=found is None):
                    with st.spinner(f"Summarizing in {app_language}..."):
                        try:
                            kfs_prompt = (
                                "Summarize this extracted loan document clearly for a first-time borrower. "
                                "Include: (1) Key terms in short bullets, (2) Hidden-fee or red-flag warnings, "
                                "(3) Required documents (use extracted ones plus typical ones if missing), and "
                                "(4) What the borrower should verify before signing."
                            )
                            st.session_state.kfs_summary = run_safe_ai(
                                kfs_prompt, f"Extracted KFS:\n{found.model_dump_json(indent=2)}", app_language, "Detailed Breakdown"
                            )
                        except Exception as error:
                            st.error(f"Could not generate summary. Check API key. ({error})")

                if found:
                    missing_fields = [
                        label
                        for attr, label in [
                            ("principal", "Loan amount"),
                            ("annual_rate", "Interest rate"),
                            ("tenure_months", "Tenure"),
                            ("processing_fee", "Processing fee"),
                            ("gst", "GST"),
                        ]
                        if getattr(found, attr, None) is None
                    ]
                    conf = getattr(found, "confidence", None)
                    if missing_fields:
                        st.warning("Verify missing fields manually: " + ", ".join(missing_fields))
                    elif conf is not None and conf < 0.85:
                        st.warning(f"Extraction confidence is {conf:.0%} — double-check every number below.")
                    else:
                        conf_text = f" ({conf:.0%} confidence)" if conf is not None else ""
                        st.success(f"Core fields extracted{conf_text} — verify before adding.")

                    ec1, ec2 = st.columns(2)
                    ec1.write(f"**Lender:** {found.lender or 'Not stated'}")
                    ec2.write(f"**Late fee:** {found.late_payment_charge or 'Not stated'}")
                    st.write(f"**Prepayment:** {found.prepayment_charge or 'Not stated'}")
                    source_clause = getattr(found, "source_clause", None)
                    if source_clause:
                        st.caption(f"Source: {source_clause}")

                    req_docs = getattr(found, "required_docs", [])
                    if req_docs:
                        with st.expander("Required documents mentioned"):
                            for doc in req_docs:
                                st.checkbox(doc, key=f"kfs_doc_{doc}")

                    if found.red_flags:
                        with st.container(border=True, key="panel_0"):
                            st.markdown("**Clause & Fee Red Flags**")
                            for flag in found.red_flags:
                                st.warning(flag)

                    if st.session_state.kfs_summary:
                        with st.container(border=True, key="panel_1"):
                            st.markdown(f"**AI KFS Summary ({app_language})**")
                            st.markdown(st.session_state.kfs_summary)

                    with st.expander("View raw extracted JSON"):
                        st.json(found.model_dump())

            def get_found(field, default):
                val = getattr(found, field, None)
                return default if val is None else val

            ver = st.session_state.pdf_version
            next_index = len(offers) + 1
            while f"Offer {next_index}" in offers:
                next_index += 1
            default_name = get_found("lender", f"Offer {next_index}")
            name = st.text_input("Offer name", value=str(default_name), key=f"offer_name_{ver}_{next_index}")
            principal = st.number_input(
                "Loan amount (₹)",
                min_value=1000.0,
                value=float(get_found("principal", 100000.0)),
                key=f"offer_principal_{ver}",
            )
            left, right = st.columns(2)
            rate = left.number_input(
                "Annual rate (%)",
                min_value=0.0,
                value=float(get_found("annual_rate", 12.0)),
                key=f"offer_rate_{ver}",
            )
            months = right.number_input(
                "Tenure (months)",
                min_value=1,
                value=int(get_found("tenure_months", 12)),
                key=f"offer_months_{ver}",
            )
            left, right = st.columns(2)
            fee = left.number_input(
                "Processing fee (₹)",
                min_value=0.0,
                value=float(get_found("processing_fee", 2000.0)),
                key=f"offer_fee_{ver}",
            )
            gst = right.number_input(
                "GST on fee (₹)",
                min_value=0.0,
                value=float(get_found("gst", 360.0)),
                key=f"offer_gst_{ver}",
            )

            action = "Update saved offer" if name.strip() in offers else "Add to comparison"
            if st.button(action, type="primary", width="stretch"):
                clean_name = name.strip() or f"Offer {len(offers) + 1}"
                if fee + gst >= principal:
                    st.error("Fees + GST must be less than the loan amount.")
                else:
                    offers[clean_name] = build_offer_record(principal, rate, int(months), fee, gst)
                    st.success(f"Added **{clean_name}** to comparison.")
                    st.rerun()

    with results_col, st.container(border=True, key="summary"):
        st.subheader("Repayment breakdown")
        if fee + gst < principal:
            preview(build_offer_record(principal, rate, int(months), fee, gst))
            st.caption("Total outflow includes all EMIs and upfront charges. EAR includes fees and compounding.")
        else:
            st.warning("Enter fees and GST below the loan amount to see the breakdown.")

    if offers:
        with st.container(border=True, key="panel_2"):
            label, remove, clear = st.columns([3, 1, 0.8], vertical_alignment="center")
            label.subheader(f"Saved offers ({len(offers)})")
            with remove.popover("Remove", width="stretch"):
                for offer_name in list(offers):
                    if st.button(offer_name, key=f"rm_{offer_name}", width="stretch"):
                        offers.pop(offer_name)
                        st.rerun()
            if clear.button("Clear all", type="tertiary", width="stretch"):
                offers.clear()
                st.rerun()
            cheapest_name, cheapest = min(offers.items(), key=lambda item: item[1]["Total true outflow"])
            lowest_rate_name, lowest_rate = min(offers.items(), key=lambda item: item[1]["Advertised %"])

            if len(offers) >= 2:
                if cheapest["Total true outflow"] < lowest_rate["Total true outflow"] and cheapest["Advertised %"] > lowest_rate["Advertised %"]:
                    diff = lowest_rate["Total true outflow"] - cheapest["Total true outflow"]
                    st.warning(
                        f"**Higher total cost.** **{lowest_rate_name}** shows the lowest advertised rate "
                        f"({lowest_rate['Advertised %']}%), but actually costs **₹{diff:,.0f} more** in total outflow "
                        f"than **{cheapest_name}** including fees and GST."
                    )
                else:
                    st.success(f"**{cheapest_name}** has the lowest total outflow.")

                tenures = {v["Months"] for v in offers.values()}
                amounts = {v["Loan amount"] for v in offers.values()}
                if len(tenures) > 1 or len(amounts) > 1:
                    st.caption("Offers have different amounts or tenures — compare **EAR %** alongside total outflow.")

            comparison(offers, cheapest)

            with st.expander("Compare annual rates"):
                rate_df = pd.DataFrame(
                    {
                        name: {
                            "Advertised %": c["Advertised %"],
                            "Simple APR %": c["APR %"],
                            "Effective Rate (EAR) %": c["Effective annual rate %"],
                        }
                        for name, c in offers.items()
                    }
                ).T
                st.bar_chart(rate_df, stack=False, color=["#098577", "#4b79cb", "#e5a234"], height=260)

            with st.expander("Full side-by-side comparison table", expanded=False):
                st.dataframe(pd.DataFrame(offers).T, width="stretch")
                st.caption(
                    "**Nominal rate** = stated rate · **Simple APR** = monthly IRR × 12 · "
                    "**EAR** = compounded effective annual rate including upfront fee + GST."
                )


    st.subheader("Other borrowing costs")
    bnpl_col, cc_col = st.columns(2, gap="medium")
    with bnpl_col, st.expander("Buy now, pay later", expanded=False):
        b1, b2 = st.columns(2)
        bnpl_amt = b1.number_input("Purchase amount (₹)", 100.0, value=12000.0, key="bnpl_amt")
        bnpl_m = b2.number_input("Instalments (months)", 1, value=3, key="bnpl_m")
        bnpl_fee = b1.number_input("Convenience / proc. fee (₹)", 0.0, value=300.0, key="bnpl_fee")
        bnpl_gst = b2.number_input("GST on fee (₹)", 0.0, value=54.0, key="bnpl_gst")
        bnpl_extra = bnpl_fee + bnpl_gst
        if bnpl_extra >= bnpl_amt:
            st.error("Fees must be less than the purchase amount.")
            bnpl_summary = "Invalid BNPL fee input."
        else:
            bnpl_cost = loan_cost(bnpl_amt, 0.0, int(bnpl_m), bnpl_fee, bnpl_gst)
            bm1, bm2, bm3 = st.columns(3)
            bm1.metric("Monthly Instalment", f"₹{bnpl_cost['EMI']:,.0f}")
            bm2.metric("Extra Fee + GST", f"₹{bnpl_extra:,.0f}")
            bm3.metric("Effective Rate (EAR)", f"{bnpl_cost['Effective annual rate %']}%")
            if bnpl_extra > 0:
                st.warning("Zero interest does **not** mean zero cost — upfront fees raise your true rate.")
            else:
                st.success("Genuine zero-fee, zero-interest BNPL (still watch out for late penalties).")
            bnpl_summary = (
                f"Purchase ₹{bnpl_amt:,.0f}, {int(bnpl_m)} months, Fee+GST ₹{bnpl_extra:,.0f}, "
                f"EAR {bnpl_cost['Effective annual rate %']}%"
            )

    with cc_col, st.expander("Credit card minimum payments", expanded=False):
        c1, c2 = st.columns(2)
        cc_bal = c1.number_input("Statement balance (₹)", 0.0, value=25000.0, key="cc_bal")
        cc_rate = c2.number_input("Annual finance charge (% — see MITC)", 0.0, value=42.0, key="cc_rate")
        cc_min_due = round(max(cc_bal * 0.05, 100.0) if cc_bal > 0 else 0.0, 2)
        carried = max(cc_bal - cc_min_due, 0.0)
        monthly_interest = round(carried * (cc_rate / 1200.0), 2)
        cm1, cm2, cm3 = st.columns(3)
        cm1.metric("Full Pay Interest", "₹0")
        cm2.metric("Est. Minimum Due (5%)", f"₹{cc_min_due:,.0f}")
        cm3.metric("Est. Next-Month Interest", f"₹{monthly_interest:,.0f}")
        st.caption(
            "Paying only the minimum due loses your **interest-free period**. "
            "Verify exact rules on your bank and card variant's latest MITC."
        )
        cc_summary = (
            f"Balance ₹{cc_bal:,.0f}, Annual rate {cc_rate}%, Est. min due ₹{cc_min_due:,.0f}, "
            f"Est. next-month interest if carrying balance ₹{monthly_interest:,.0f}"
        )


# ===========================================================================
# TAB 2: PAY OFF DEBTS
# ===========================================================================
with debt_tab:
    heading("Debt payoff", "Compare paying the highest rate first with clearing the smallest balance first.")
    with st.container(border=True, key="panel_3"):
        st.subheader("Outstanding balances")
        st.caption("Replace the examples with your balances, annual rates and minimum monthly payments.")
        default_debts = pd.DataFrame([
            {"name": "Personal loan", "type": "Personal Loan", "balance": 60000.0, "rate": 14.0, "minimum": 3000.0},
            {"name": "Credit card", "type": "Credit Card", "balance": 25000.0, "rate": 42.0, "minimum": 1500.0},
            {"name": "BNPL", "type": "BNPL", "balance": 8000.0, "rate": 0.0, "minimum": 2000.0},
        ])
        table = st.data_editor(
            default_debts,
            num_rows="dynamic",
            width="stretch",
            column_config={
                "name": st.column_config.TextColumn("Debt name"),
                "type": st.column_config.SelectboxColumn(
                    "Type",
                    options=["Personal Loan", "Credit Card", "BNPL", "Other Loan"],
                    default="Personal Loan",
                ),
                "balance": st.column_config.NumberColumn("Balance (₹)", min_value=0.0, format="₹%.0f"),
                "rate": st.column_config.NumberColumn("Interest (%/yr)", min_value=0.0, format="%.1f%%"),
                "minimum": st.column_config.NumberColumn("Min payment (₹)", min_value=0.0, format="₹%.0f"),
            },
            key="debt_editor",
        )

    clean_df = table.copy()
    for col in ("balance", "rate", "minimum"):
        clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(0.0)
    clean_df["name"] = clean_df["name"].fillna("").astype(str).str.strip()
    debts = [row for row in clean_df.to_dict("records") if row["name"] and row["balance"] > 0]

    total_debt = sum(d["balance"] for d in debts)
    minimums = sum(d["minimum"] for d in debts)
    weighted_rate = (sum(d["balance"] * d["rate"] for d in debts) / total_debt) if total_debt > 0 else 0.0
    highest_debt = max(debts, key=lambda d: d["rate"]) if debts else None

    dm1, dm2, dm3, dm4 = st.columns(4)
    dm1.metric("Total Outstanding Debt", f"₹{total_debt:,.0f}")
    dm2.metric("Monthly Minimum Dues", f"₹{minimums:,.0f}")
    dm3.metric("Weighted Avg Rate", f"{weighted_rate:.1f}%")
    dm4.metric(
        "Most Expensive Debt",
        highest_debt["name"] if highest_debt else "None",
        delta=f"{highest_debt['rate']:.1f}% APR" if highest_debt else None,
        delta_color="inverse",
    )

    with st.container(border=True, key="panel_4"):
        bud_col, sync_col = st.columns([2.2, 1], vertical_alignment="bottom")
        rec_budget = st.session_state.get("recommended_debt_budget")
        st.session_state.setdefault("debt_budget_input", float(max(minimums + 3500.0, 10000.0)))
        budget = bud_col.number_input(
            "Total monthly repayment budget (₹ — includes minimums + extra)",
            min_value=0.0,
            key="debt_budget_input",
        )
        def apply_budget():
            st.session_state["debt_budget_input"] = float(max(rec_budget, minimums))

        sync_col.button(
            "Use my budget",
            type="secondary",
            disabled=rec_budget is None,
            width="stretch",
            on_click=apply_budget,
        )
        if rec_budget is not None:
            sync_col.caption(f"Recommended total: **₹{rec_budget:,.0f}/mo**")

    plans = (
        {m: payoff(debts, budget, m) for m in ("avalanche", "snowball")}
        if debts
        else {"avalanche": None, "snowball": None}
    )
    av, sn = plans["avalanche"], plans["snowball"]

    if not debts:
        st.info("Add at least one debt row above with a name and balance greater than ₹0.")
    elif av and sn:
        interest_diff = round(sn["interest"] - av["interest"], 2)
        month_diff = sn["months"] - av["months"]
        if interest_diff > 0:
            st.success(
                f"**Avalanche** saves **₹{interest_diff:,.0f}** in total interest "
                f"compared to Snowball"
                + (f" and finishes **{month_diff} month(s) faster**!" if month_diff > 0 else "!")
            )
        elif interest_diff < 0:
            st.info(f"**Snowball** costs **₹{abs(interest_diff):,.0f}** less here.")
        else:
            st.info("Both strategies cost the exact same interest on your current debts and budget.")

        col_av, col_sn = st.columns(2, gap="medium")
        for col, method, subtitle, plan in [
            (col_av, "avalanche", "Highest interest rate first", av),
            (col_sn, "snowball", "Smallest balance first", sn),
        ]:
            with col, st.container(border=True, key=f"panel_{method}"):
                st.subheader(method.title())
                st.caption(subtitle)
                m1, m2, m3 = st.columns(3)
                m1.metric("Total Interest", f"₹{plan['interest']:,.0f}")
                m2.metric("Total Repaid", f"₹{total_debt + plan['interest']:,.0f}")
                m3.metric("Debt-Free In", f"{plan['months']} mo", delta=projected_date_label(plan["months"]), delta_color="off")
                st.markdown("**Closure Order:** " + " → ".join(f"`{i + 1}. {n}`" for i, n in enumerate(plan["order"])))

        ch1, ch2 = st.columns(2, gap="medium")
        with ch1, st.container(border=True, key="panel_6"):
            st.markdown("**Total Interest Comparison (₹)**")
            st.bar_chart(
                pd.DataFrame({"Interest (₹)": {"Avalanche": av["interest"], "Snowball": sn["interest"]}}),
                color="#0F6E5C",
            )
        with ch2, st.container(border=True, key="panel_7"):
            st.markdown("**Months to Debt-Free**")
            st.bar_chart(
                pd.DataFrame({"Months": {"Avalanche": av["months"], "Snowball": sn["months"]}}),
                color="#2D9A84",
            )

        boost_plan = payoff(debts, budget + 2000.0, "avalanche")
        if boost_plan:
            saved_boost = av["interest"] - boost_plan["interest"]
            months_boost = av["months"] - boost_plan["months"]
            st.info(
                f"Paying **₹2,000/month** more (total ₹{budget + 2000:,.0f}/mo) on Avalanche "
                f"cuts **{months_boost} month(s)** and saves **₹{saved_boost:,.0f}** in interest!"
            )

        st.caption("Estimate only (monthly interest, fixed minimums, no prepayment fees). Card & BNPL rules vary by provider.")
    else:
        st.warning(
            f"Budget is too low or cannot clear accruing interest. Minimum payments alone total **₹{minimums:,.0f}/month**."
        )


# ===========================================================================
# TAB 3: MY BUDGET
# ===========================================================================
with budget_tab:
    heading("Monthly budget", "See how much remains after expenses, minimum payments and emergency savings.")
    in_col, out_col = st.columns([1, 1.45], gap="medium")

    with in_col, st.container(border=True, key="panel_8"):
        st.subheader("Income & Expenses")
        gross = st.number_input("Gross monthly salary (₹ — before deductions)", 0.0, value=52000.0, step=1000.0)
        take_home = st.number_input("Take-home salary (₹ — in bank)", 0.0, value=45000.0, step=1000.0)
        if take_home > gross and gross > 0:
            st.caption("Take-home salary is higher than gross salary — please double-check.")
        essentials = st.number_input("Essential expenses (₹ — rent, food, bills)", 0.0, value=22000.0, step=500.0)
        other = st.number_input("Other expenses (₹ — lifestyle, travel)", 0.0, value=5000.0, step=500.0)
        savings = st.number_input("Current emergency savings (₹)", 0.0, value=15000.0, step=1000.0)
        ef_pct = st.slider("Emergency saving rate (% of take-home, if below 3 months)", 0, 20, 5)
        st.info(f"Minimum payments from Debt payoff: **₹{minimums:,.0f}/month**")

    result = affordability(take_home, essentials, other, minimums, savings)
    dti_pct = (minimums / gross * 100.0) if gross > 0 else 0.0
    ef_target_3m = 3.0 * essentials
    ef_target_6m = 6.0 * essentials
    surplus = result["surplus"]
    months_covered = result["months_covered"]

    custom_to_savings = 0.0
    if surplus > 0 and savings < ef_target_3m:
        custom_to_savings = min((ef_pct / 100.0) * take_home, surplus)
    custom_extra_for_debt = max(surplus - custom_to_savings, 0.0)
    recommended_total_budget = round(minimums + custom_extra_for_debt, 2)
    st.session_state["recommended_debt_budget"] = recommended_total_budget

    with out_col:
        if surplus <= 0:
            st.error(
                "**Stage 1 — Negative / Zero Cash Flow:** Do **not** allocate extra debt repayment or take a new loan. "
                "Focus on essential expenses and minimum contractual dues first."
            )
        elif savings < ef_target_3m:
            st.warning(
                f"**Stage 2 — Building Safety Buffer:** Savings cover **{months_covered:.1f} months** "
                f"(below your 3-month target of ₹{ef_target_3m:,.0f}). "
                f"Save **₹{custom_to_savings:,.0f}/mo ({ef_pct}%)** first, then put **₹{custom_extra_for_debt:,.0f}/mo** toward extra debt."
            )
        else:
            st.success(
                f"**Stage 3 — Stable Safety Buffer:** Your 3-month emergency fund is covered! "
                f"Up to **₹{custom_extra_for_debt:,.0f}/mo** can safely accelerate debt payoff while building toward 6 months."
            )

        k1, k2 = st.columns(2)
        k3, k4 = st.columns(2)
        dti_label = "Healthy" if dti_pct < 30 else ("Moderate" if dti_pct <= 40 else "High")
        k1.metric("DTI Ratio (Gross)", f"{dti_pct:.1f}%", delta=dti_label, delta_color="normal" if dti_pct < 30 else "inverse")
        k2.metric("Monthly Surplus", f"₹{surplus:,.0f}")
        k3.metric("EF Coverage", f"{months_covered:.1f} mo", delta="Goal: 3.0 mo", delta_color="off")
        k4.metric("Safe Extra to Debt", f"₹{custom_extra_for_debt:,.0f}/mo")

        with st.container(border=True, key="panel_9"):
            st.markdown("**Emergency fund**")
            prog = min(max(savings / ef_target_3m, 0.0), 1.0) if ef_target_3m > 0 else 1.0
            st.progress(prog)
            ef_gap = max(ef_target_3m - savings, 0.0)
            p_l, p_m, p_r = st.columns(3)
            p_l.caption(f"Current: **₹{savings:,.0f}**")
            p_m.caption(f"3-Month Target: **₹{ef_target_3m:,.0f}** (Gap: ₹{ef_gap:,.0f})")
            p_r.caption(f"6-Month Target: **₹{ef_target_6m:,.0f}**")

        with st.container(border=True, key="panel_10"):
            st.markdown("**Monthly allocation**")
            alloc_df = pd.DataFrame({
                "Amount (₹)": {
                    "1. Essentials": essentials,
                    "2. Other": other,
                    "3. Min Debt": minimums,
                    "4. Emergency Save": custom_to_savings,
                    "5. Extra Debt": custom_extra_for_debt,
                }
            })
            st.bar_chart(alloc_df, horizontal=True, height=230, color="#0F6E5C")

        if surplus > 0 and debts:
            safe_plan = payoff(debts, minimums + custom_extra_for_debt, "avalanche")
            agg_plan = payoff(debts, minimums + surplus, "avalanche")
            months_to_3m = (
                f"{ef_gap / custom_to_savings:.1f} mo"
                if (ef_gap > 0 and custom_to_savings > 0)
                else ("Reached" if ef_gap == 0 else "Never (₹0 saved)")
            )
            scen_df = pd.DataFrame([
                {
                    "Approach": f"Balanced ({ef_pct}% EF first)",
                    "Monthly Savings": f"₹{custom_to_savings:,.0f}",
                    "Total Debt Budget": f"₹{minimums + custom_extra_for_debt:,.0f}",
                    "Time to 3m EF": months_to_3m,
                    "Debt-Free In": f"{safe_plan['months']} mo" if safe_plan else "Too low",
                    "Interest Paid": f"₹{safe_plan['interest']:,.0f}" if safe_plan else "—",
                },
                {
                    "Approach": "Aggressive (All surplus to debt)",
                    "Monthly Savings": "₹0",
                    "Total Debt Budget": f"₹{minimums + surplus:,.0f}",
                    "Time to 3m EF": "Paused" if ef_gap > 0 else "Reached",
                    "Debt-Free In": f"{agg_plan['months']} mo" if agg_plan else "Too low",
                    "Interest Paid": f"₹{agg_plan['interest']:,.0f}" if agg_plan else "—",
                },
            ])
            with st.container(border=True, key="panel_11"):
                st.markdown("**Balanced vs. Aggressive Allocation Comparison**")
                st.dataframe(scen_df, hide_index=True, width="stretch")


# ===========================================================================
# TAB 4: ASK AI ADVISOR
# ===========================================================================
with chat_tab:
    heading("AI advisor", "Ask about your current offers, debts and monthly budget.")
    full_context = (
        f"User Profile: Employment={profile.get('employment')}, City={profile.get('city')}\n"
        f"Compared Loan Offers: {offers}\n"
        f"Uploaded KFS Document: {st.session_state.get('found')}\n"
        f"BNPL Check: {bnpl_summary}\n"
        f"Credit Card Check: {cc_summary}\n"
        f"Existing Debts: {debts} (Total=₹{total_debt:,.0f}, Min dues=₹{minimums:,.0f})\n"
        f"Payoff Budget Used: ₹{budget:,.0f}/mo | Avalanche & Snowball Results: {plans}\n"
        f"Salary & Budget: Gross=₹{gross:,.0f}, Take-home=₹{take_home:,.0f}, "
        f"Essentials=₹{essentials:,.0f}, Other=₹{other:,.0f}, DTI={dti_pct:.1f}%, "
        f"Surplus=₹{surplus:,.0f}, Emergency Savings=₹{savings:,.0f} ({months_covered:.1f} months), "
        f"Suggested EF Save=₹{custom_to_savings:,.0f}/mo, Safe Extra Debt=₹{custom_extra_for_debt:,.0f}/mo"
    )

    with st.container(border=True, key="panel_12"):
        ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.2, 1.45, 0.9, 1.35], vertical_alignment="bottom")
        language = ctrl1.selectbox(
            "Answer language",
            ["English", "Hindi", "Gujarati"],
            index=["English", "Hindi", "Gujarati"].index(app_language),
            key="chat_lang",
        )
        style = ctrl2.selectbox(
            "Answer style",
            ["Simple & Short", "Detailed Breakdown", "Step-by-Step Action Plan"],
            key="chat_style",
        )
        if ctrl3.button("Clear chat", type="tertiary", width="stretch", disabled=not st.session_state.chat_history):
            st.session_state.chat_history = []
            st.rerun()

        report_lines = [
            "=== LoanLens AI Financial Snapshot ===",
            f"Date: {datetime.date.today()}",
            f"Profile: {profile.get('full_name', 'User')} | {profile.get('employment', '')} | {profile.get('city', '')}",
            "",
            "--- Compared Loan Offers ---",
            str(offers) if offers else "No offers added.",
            "",
            "--- BNPL & Credit Card Checks ---",
            f"BNPL: {bnpl_summary}",
            f"Credit Card: {cc_summary}",
            "",
            "--- Debt Portfolio & Strategies ---",
            f"Total Debt: Rs.{total_debt:,.0f} | Min Dues: Rs.{minimums:,.0f} | Budget: Rs.{budget:,.0f}/mo",
            f"Avalanche: {plans.get('avalanche')}",
            f"Snowball: {plans.get('snowball')}",
            "",
            "--- Budget & Emergency Fund ---",
            f"Gross: Rs.{gross:,.0f} | Take-Home: Rs.{take_home:,.0f} | DTI: {dti_pct:.1f}%",
            f"Surplus: Rs.{surplus:,.0f} | EF Savings: Rs.{savings:,.0f} ({months_covered:.1f} mo)",
            f"Suggested EF Save: Rs.{custom_to_savings:,.0f}/mo | Safe Extra Debt: Rs.{custom_extra_for_debt:,.0f}/mo",
            "",
            "--- Disclaimer ---",
            "Informational estimate only — not regulated lending or credit-bureau advice. Verify against official KFS/MITC.",
        ]
        ctrl4.download_button(
            "Download report",
            data="\n".join(report_lines),
            file_name="loanlens_report.txt",
            mime="text/plain",
            width="stretch",
        )

    st.markdown("**Suggested questions**")
    quick_questions = [
        "Compare my loan offers and point out any hidden fee traps or trade-offs.",
        "Why is my APR / Effective Annual Rate higher than the advertised rate?",
        "Should I choose Avalanche or Snowball for my debts? Explain the trade-offs.",
        "How should I split my salary between emergency savings and extra debt payoff?",
        "List the red flags and typical documents required before taking a loan.",
        "Explain what happens if I pay only my credit card minimum due vs. full balance.",
    ]
    pending_question = None
    for q_row in (quick_questions[:3], quick_questions[3:]):
        cols = st.columns(3)
        for col, q in zip(cols, q_row):
            if col.button(q, type="secondary", width="stretch"):
                pending_question = q

    with st.container(border=True, key="panel_13"):
        if not st.session_state.chat_history:
            st.info(
                "Click any quick question above or type your own below — "
                "all answers use your live numbers in **English, Hindi, or Gujarati**."
            )
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        with st.form("chat_form", clear_on_submit=True):
            inp_c, send_c = st.columns([4.5, 1])
            typed = inp_c.text_input(
                "Your question",
                placeholder="Ask anything about your loans, hidden fees, debts, or budget...",
                label_visibility="collapsed",
            )
            submitted = send_c.form_submit_button("Send →", type="primary", width="stretch")
            if submitted and typed.strip():
                pending_question = typed.strip()

        if pending_question:
            recent_turns = "\n".join(
                f"{m['role'].upper()}: {m['content'][:400]}" for m in st.session_state.chat_history[-6:]
            )
            chat_context = f"{full_context}\n\nRecent Conversation:\n{recent_turns}" if recent_turns else full_context
            st.session_state.chat_history.append({"role": "user", "content": pending_question})
            with st.chat_message("user"):
                st.markdown(pending_question)
            with st.chat_message("assistant"), st.spinner(f"Thinking in {language}..."):
                try:
                    reply = run_safe_ai(pending_question, chat_context, language, style)
                except Exception as error:
                    reply = (
                        f"Could not reach Gemini right now — please verify `GEMINI_API_KEY` and `GEMINI_MODEL`.\n\n"
                        f"*(Technical detail: `{error}`)*"
                    )
                st.markdown(reply)
                st.session_state.chat_history.append({"role": "assistant", "content": reply})

st.divider()
st.caption("LoanLens AI  ·  Estimates and AI responses are for information only. Verify terms against your lender’s Key Facts Statement (KFS) and Most Important Terms and Conditions (MITC).")
