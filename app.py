import streamlit as st
from home_page import render_home
from settings_page import render_settings
from smc_page import render_smc_tool
from storage import load_data

st.set_page_config(
    page_title="ট্রেডডেস্ক প্রো • বাংলা টার্মিনাল",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;600;700&family=JetBrains+Mono:wght@600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Hind Siliguri', sans-serif;
        }
        .stApp {
            background: linear-gradient(180deg, #0a0d12 0%, #06080c 100%);
            color: #d1d4dc;
        }
        [data-testid="stHeader"], footer {
            background: transparent;
        }
        .block-container {
            padding-top: 0.9rem;
            padding-bottom: 3rem;
            max-width: 520px;
        }
        section[data-testid="stSidebar"] {
            background-color: #11151f;
            border-right: 1px solid #2a2e39;
        }
        .tv-panel {
            background: #131722;
            border: 1px solid #2a2e39;
            border-radius: 12px;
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
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
        }
        .tv-pill-gray {
            background: rgba(120, 123, 134, 0.15);
            color: #9598a1;
            border: 1px solid rgba(120, 123, 134, 0.3);
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
        }
        .tv-pill-amber {
            background: rgba(247, 166, 0, 0.16);
            color: #f7a600;
            border: 1px solid rgba(247, 166, 0, 0.4);
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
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

with st.sidebar:
    st.markdown('<div style="font-size:18px; color:#ffffff; margin-bottom:4px;"><b>⚡ ট্রেডডেস্ক মেনু</b></div>', unsafe_allow_html=True)
    st.markdown('<div style="font-size:12px; color:#9598a1; margin-bottom:12px;"><b>প্রো ট্রেডিং টার্মিনাল • UTC+6</b></div>', unsafe_allow_html=True)

    menu_page = st.radio(
        "**নেভিগেশন মেনু**",
        ["📊 হোম ও চার্ট", "🧠 ADVANCE SMC TOOL", "⚙️ সেটিংস"],
        label_visibility="collapsed",
        key="sidebar_nav_page",
    )

    st.divider()
    st.markdown('<div style="font-size:12px; color:#9598a1;"><b>মেনু আপডেট:</b> নতুন SMC টুল সক্রিয় হয়েছে।</div>', unsafe_allow_html=True)

if menu_page == "📊 হোম ও চার্ট":
    render_home(data)
elif menu_page == "🧠 ADVANCE SMC TOOL":
    render_smc_tool(data)
else:
    render_settings(data)
