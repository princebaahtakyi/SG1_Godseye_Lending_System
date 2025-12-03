
import streamlit as st
import requests

st.set_page_config(page_title='ApexLend SML', layout='wide')

st.title("ApexLend SML — Streamlit Frontend (Starter)")

page = st.sidebar.selectbox("Navigate", ["Home", "Loan Application", "Customer 360", "Analytics", "Master Cleaning", "Export Center", "ML Lab"])

if page == "Home":
    st.header("Home Dashboard")
    st.write("KPIs and quick metrics will appear here.")
if page == "Loan Application":
    st.header("Loan Application")
    amount = st.number_input('Loan Amount', min_value=0)
    term = st.number_input('Term (months)', min_value=1, value=12)
    if st.button("Get Amortization"):
        try:
            res = requests.post("http://backend_api:8000/amortize", json={"amount": amount, "term": term, "rate": 0.06})
            st.write(res.json())
        except Exception as e:
            st.error(f'API call failed: {e}')
