import streamlit as st
from home_page import render_home
from risk_page import render_risk_calculator
from settings_page import render_settings
from storage import load_data

st.set_page_config(
    page_title="ট্রেডডেস্ক প্রো • বাংলা টার্মিনাল",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;600;700&family=JetBrains+Mono:wght@600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Hind Siliguri', sans-serif;
        }
        .stApp {
            background: linear-gradient(180deg, #0b0e14 0%, #07090d 100%);
            color: #d1d4dc;
        }
        [data-testid="stHeader"], [data-testid="stToolbar"], footer {
            visibility: hidden;
            height: 0px;
        }
        .block-container {
            padding-top: 0.9rem;
            padding-bottom: 4.5rem;
            max-width: 500px;
        }
        .tv-panel {
            background: #131722;
            border: 1px solid #2a2e39;
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .mono {
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
        }
        .tv-pill-green {
            background: rgba(38, 166, 154, 0.16);
            color: #26a69a;
            border: 1px solid rgba(38, 166, 154, 0.4);
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
        }
        .tv-pill-gray {
            background: rgba(120, 123, 134, 0.15);
            color: #9598a1;
            border: 1px solid rgba(120, 123, 134, 0.3);
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
        }
        .tv-pill-amber {
            background: rgba(247, 166, 0, 0.16);
            color: #f7a600;
            border: 1px solid rgba(247, 166, 0, 0.4);
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
        }
        .stTabs [data-baseweb="tab-list"] {
            position: fixed;
            bottom: 0;
            left: 50%;
            transform: translateX(-50%);
            width: 100%;
            max-width: 500px;
            background: #131722;
            border-top: 1px solid #2a2e39;
            padding: 6px 8px;
            z-index: 999;
            gap: 6px;
        }
        .stTabs [data-baseweb="tab"] {
            flex: 1;
            border-radius: 8px;
            padding: 7px 6px;
            color: #9598a1;
            font-weight: 700;
            font-size: 13px;
            background: #1e222d;
        }
        .stTabs [aria-selected="true"] {
            background: #2962ff !important;
            color: #ffffff !important;
        }
        .stButton > button, .stFormSubmitButton > button {
            background: #2962ff;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            font-weight: 700;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background: #1e53e5;
            color: #ffffff;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

data = load_data()

tab_home, tab_risk, tab_settings = st.tabs([
    "📊 হোম ও চার্ট",
    "🧮 রিস্ক ক্যালকুলেটর",
    "⚙️ সেটিংস",
])

with tab_home:
    render_home(data)

with tab_risk:
    render_risk_calculator(data)

with tab_settings:
    render_settings(data)
