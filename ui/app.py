"""
SG1 Streamlit Dashboard (FULLY UPDATED)
Now compatible with updated FastAPI endpoints + Ghana Timezone Fix
"""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import pytz   # <<<< ADDED (Ghana timezone support)


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------
DEFAULT_API_LOCAL = "http://localhost:8005"
DEFAULT_API_DOCKER = "http://sg1-api:8000"
API_BASE = st.secrets.get("API_BASE", DEFAULT_API_DOCKER)

# Ghana timezone object
GHANA_TZ = pytz.timezone("Africa/Accra")


# ---------------------------------------------------------
# TIMEZONE HELPER
# ---------------------------------------------------------
def to_ghana_time(value):
    """Convert any datetime string returned from API into Africa/Accra timezone."""
    if not value:
        return value
    try:
        # Parse from string → convert to Ghana timezone → format nicely
        dt = pd.to_datetime(value, utc=True).tz_convert(GHANA_TZ)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return value


# ---------------------------------------------------------
# HTTP WRAPPERS
# ---------------------------------------------------------
def api_get(path):
    url = f"{API_BASE.rstrip('/')}/{path.lstrip('/')}"
    try:
        r = requests.get(url, timeout=6)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.warning(f"API GET failed: {e}")
        return None


def api_post(path, payload):
    url = f"{API_BASE.rstrip('/')}/{path.lstrip('/')}"
    try:
        r = requests.post(url, json=payload, timeout=6)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API POST failed: {e}")
        return None


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------
def fmt_money(x):
    try:
        return f"GH₵ {Decimal(x).quantize(Decimal('0.01')):,}"
    except:
        return f"{x}"


def compute_flat_rate_installment(amount, monthly_rate_percent, term_months):
    principal = Decimal(amount)
    rate = Decimal(monthly_rate_percent) / Decimal("100")
    term = Decimal(term_months)

    total_interest = (principal * rate * term).quantize(Decimal("0.01"))
    total_repayment = (principal + total_interest).quantize(Decimal("0.01"))
    monthly_installment = (total_repayment / term).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    return {
        "principal": principal,
        "monthly_rate": rate,
        "total_interest": total_interest,
        "total_repayment": total_repayment,
        "monthly_installment": monthly_installment,
    }


# ---------------------------------------------------------
# UI
# ---------------------------------------------------------
st.set_page_config(page_title="SG1 Dashboard", layout="wide")
st.sidebar.title("SG1 - Lending")

page = st.sidebar.radio(
    "Go to",
    ["Dashboard", "Borrowers", "Loans", "Payments", "Installments", "Reports", "Settings"],
)

st.markdown("## SG1 Lending Dashboard")
st.caption("Left sidebar navigation — beginner-friendly view")


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------
if page == "Dashboard":
    st.header("Overview")

    borrowers = api_get("/borrowers") or []
    loans = api_get("/loans") or []
    payments = api_get("/payments") or []

    total_borrowers = len(borrowers)
    total_loans = len(loans)

    total_outstanding = Decimal("0.00")
    total_principal = Decimal("0.00")
    total_interest_calc = Decimal("0.00")
    total_paid = Decimal("0.00")

    for loan in loans:
        amt = Decimal(str(loan.get("amount", "0")))
        ir = Decimal(str(loan.get("interest_rate", "0")))
        tm = int(loan.get("term_months", 0))

        calc = compute_flat_rate_installment(amt, ir, tm)

        total_principal += amt
        total_interest_calc += calc["total_interest"]

        paid_val = Decimal(str(loan.get("total_paid", "0")))
        total_paid += paid_val

        total_outstanding += (amt + calc["total_interest"] - paid_val)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Borrowers", total_borrowers)
    col2.metric("Loans", total_loans)
    col3.metric("Total Outstanding", fmt_money(total_outstanding))
    col4.metric("Total Paid", fmt_money(total_paid))

    st.markdown("---")
    st.subheader("Recent Loans")

    if loans:
        df = pd.DataFrame(loans)

        # Convert timestamps
        if "created_at" in df.columns:
            df["created_at"] = df["created_at"].apply(to_ghana_time)

        show_cols = [
            c for c in [
                "id", "borrower", "amount", "interest_rate",
                "term_months", "status", "created_at"
            ] if c in df.columns
        ]
        st.dataframe(df[show_cols].sort_values("created_at", ascending=False).head(20))
    else:
        st.info("No loans found via API.")


# ---------------------------------------------------------
# BORROWERS
# ---------------------------------------------------------
elif page == "Borrowers":
    st.header("Borrowers")

    with st.expander("Add borrower"):
        name = st.text_input("Full name")
        phone = st.text_input("Phone")
        email = st.text_input("Email")
        gender = st.selectbox("Gender", ["M", "F", "Other"])

        if st.button("Create borrower"):
            payload = {
                "name": name,
                "phone": phone,
                "email": email,
                "gender": gender,
            }
            res = api_post("/borrowers/", payload)
            if res:
                st.success("Borrower created")

    st.markdown("---")
    borrowers = api_get("/borrowers") or []

    df = pd.DataFrame(borrowers) if borrowers else pd.DataFrame()

    if "created_at" in df.columns:
        df["created_at"] = df["created_at"].apply(to_ghana_time)

    st.dataframe(df if not df.empty else st.info("No borrowers found."))


# ---------------------------------------------------------
# LOANS
# ---------------------------------------------------------
elif page == "Loans":
    st.header("Loans")

    with st.expander("Create Loan (flat-rate)"):
        borrowers = api_get("/borrowers") or []

        selected_borrower = st.selectbox(
            "Borrower",
            options=[(b["id"], b["name"]) for b in borrowers] if borrowers else [],
        )

        amount = st.number_input("Principal amount (GHS)", min_value=0.0, value=1000.0)
        interest_rate = st.number_input("Monthly interest (%)", min_value=0.0, value=5.0)
        term_months = st.number_input("Term (months)", min_value=1, value=3)

        if st.button("Create Loan"):
            payload = {
                "borrower_id": selected_borrower[0],
                "amount": float(amount),
                "interest_rate": float(interest_rate),
                "term_months": int(term_months),
            }
            res = api_post("/loans/", payload)
            if res:
                st.success("Loan created")

    st.markdown("---")
    loans = api_get("/loans") or []

    df = pd.DataFrame(loans) if loans else pd.DataFrame()

    if "created_at" in df.columns:
        df["created_at"] = df["created_at"].apply(to_ghana_time)

    st.dataframe(df if not df.empty else st.info("No loans found."))


# ---------------------------------------------------------
# PAYMENTS
# ---------------------------------------------------------
elif page == "Payments":
    st.header("Payments")

    loans = api_get("/loans") or []
    loan_choices = [(l["id"], f"{l.get('borrower')} - Loan #{l['id']}") for l in loans]

    with st.expander("Record payment"):
        chosen = st.selectbox("Loan", loan_choices)
        pay_amount = st.number_input("Amount (GHS)", min_value=0.0, value=0.0)

        if st.button("Record payment"):
            payload = {"amount": float(pay_amount)}
            res = api_post(f"/loans/{chosen[0]}/pay", payload)
            if res:
                st.success("Payment recorded")

    st.markdown("---")
    payments = api_get("/payments") or []

    df = pd.DataFrame(payments) if payments else pd.DataFrame()

    if "paid_at" in df.columns:
        df["paid_at"] = df["paid_at"].apply(to_ghana_time)

    st.dataframe(df if not df.empty else st.info("No payments found."))


# ---------------------------------------------------------
# INSTALLMENTS
# ---------------------------------------------------------
elif page == "Installments":
    st.header("Installment Schedules")

    loans = api_get("/loans") or []
    loan_id = st.selectbox("Select Loan", [l["id"] for l in loans] if loans else [])

    if loan_id:
        result = api_get(f"/loans/{loan_id}/installments/") or {}

        insts = result.get("installments", [])

        df = pd.DataFrame(insts) if insts else pd.DataFrame()

        for col in ["due_date", "paid_at"]:
            if col in df.columns:
                df[col] = df[col].apply(to_ghana_time)

        st.dataframe(df if not df.empty else st.info("No installments found."))

        if not df.empty:
            total_due = sum(Decimal(str(i.get("amount_due", "0"))) for i in insts)
            total_paid = sum(Decimal(str(i.get("paid_amount", "0"))) for i in insts)

            st.markdown(
                f"**Total Due:** {fmt_money(total_due)} — "
                f"**Total Paid:** {fmt_money(total_paid)} — "
                f"**Remaining:** {fmt_money(total_due - total_paid)}"
            )


# ---------------------------------------------------------
# REPORTS
# ---------------------------------------------------------
elif page == "Reports":
    st.header("Reports")

    loans = api_get("/loans") or []

    if st.button("Download loans CSV"):
        df = pd.DataFrame(loans)
        st.download_button("Download", df.to_csv(index=False), "loans.csv")


# ---------------------------------------------------------
# SETTINGS
# ---------------------------------------------------------
elif page == "Settings":
    st.header("Settings")

    st.write("Current API Base URL:")
    st.code(API_BASE)

    new_api = st.text_input("Edit API Base URL", value=API_BASE)

    if st.button("Save API url"):
        st.success("Saved (runtime only). To persist, update secrets.toml.")


# ---------------------------------------------------------
# END
# ---------------------------------------------------------
st.sidebar.markdown("---")
st.sidebar.caption("SG1 · Streamlit UI")