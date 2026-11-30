import streamlit as st
from home_page import render_home
from risk_page import render_risk_calculator
from settings_page import render_settings
from storage import load_data

st.set_page_config(
    page_title="TradeDesk — ট্রেড ডেস্ক",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0b0f17;
            color: #e6edf3;
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .block-container {
            padding-top: 1.1rem;
            padding-bottom: 3rem;
            max-width: 540px;
        }
        div[data-testid="stContainer"] {
            background-color: #131b2b;
            border: 1px solid #233048;
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .stButton > button, .stFormSubmitButton > button {
            border-radius: 10px;
            font-weight: 700;
            width: 100%;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: #131b2b;
            border-radius: 10px;
            padding: 8px 14px;
            color: #9fb0c7;
            font-weight: 700;
        }
        .stTabs [aria-selected="true"] {
            background-color: #1f6feb !important;
            color: #ffffff !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

data = load_data()

tab_home, tab_risk, tab_settings = st.tabs(["হোম", "রিস্ক ক্যালকুলেটর", "সেটিংস"])

with tab_home:
    render_home(data)

with tab_risk:
    render_risk_calculator(data)

with tab_settings:
    render_settings(data)
