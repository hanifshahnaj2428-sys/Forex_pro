import streamlit as st
from home_page import render_home
from risk_page import render_risk_calculator
from settings_page import render_settings
from storage import load_data

st.set_page_config(
    page_title="TradeDesk",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed",
)

data = load_data()

tab_home, tab_risk, tab_settings = st.tabs(["Home", "Risk Calc", "Settings"])

with tab_home:
    render_home(data)

with tab_risk:
    render_risk_calculator(data)

with tab_settings:
    render_settings(data)
