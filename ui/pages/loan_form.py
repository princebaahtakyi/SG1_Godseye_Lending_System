# ui/pages/loan_form.py
import streamlit as st
import requests
import os

# inside container, service name 'admin' on port 8001
DJANGO_API_BASE = os.environ.get("DJANGO_API_BASE", "http://admin:8001")

st.title("Create Loan — SG1")

st.markdown("Fill borrower and loan details. On submit, Django will create installments.")

with st.form("loan_form"):
    st.subheader("Borrower")
    b_name = st.text_input("Full name")
    b_phone = st.text_input("Phone (unique)")
    b_email = st.text_input("Email")
    b_gender = st.selectbox("Gender", ["Male", "Female"])

    st.subheader("Loan")
    amount = st.number_input("Loan amount", min_value=1.0, value=1000.0, format="%.2f")
    term = st.number_input("Term (months)", min_value=1, value=3)
    interest_rate = st.number_input("Interest rate (%) per month (flat)", min_value=0.0, value=5.0, format="%.2f")

    submitted = st.form_submit_button("Create Loan")

if submitted:
    payload = {
        "borrower": {"name": b_name, "phone": b_phone, "email": b_email, "gender": b_gender},
        "loan": {"amount": str(amount), "term_months": int(term), "interest_rate": str(interest_rate)},
    }
    api_url = f"{DJANGO_API_BASE}/api/loans/create/"

    try:
        resp = requests.post(api_url, json=payload, timeout=10)
    except Exception as e:
        st.error(f"Failed to contact Django API: {e}")
    else:
        if resp.status_code in (200, 201):
            data = resp.json()
            st.success(f"Loan created — loan_id: {data.get('loan_id')} borrower_id: {data.get('borrower_id')}")
            st.info("Django will create the installment schedule via signals. Check Admin → Loan → Installments.")
        else:
            try:
                err = resp.json()
            except Exception:
                err = resp.text
            st.error(f"API error ({resp.status_code}): {err}")