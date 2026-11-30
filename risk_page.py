import streamlit as st


def render_risk_calculator(data: dict) -> None:
    st.markdown('<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>🧮 রিস্ক ও পজিশন ক্যালকুলেটর</b></div>', unsafe_allow_html=True)

    with st.container(border=True):
        c1, c2 = st.columns(2)
        balance = c1.number_input(
            "**অ্যাকাউন্ট ব্যালেন্স ($)**",
            min_value=1.0,
            value=float(data.get("balance", 1000.0)),
            step=50.0,
            key="rc_balance",
        )
        risk_pct = c2.number_input(
            "**রিস্ক (%)**",
            min_value=0.1,
            max_value=50.0,
            value=float(data.get("risk_pct", 1.0)),
            step=0.1,
            key="rc_risk",
        )

        pair_list = list(data["pairs"].keys())
        selected_pair = st.selectbox("**ট্রেডিং পেয়ার**", pair_list, key="rc_pair")
        default_mult = 100.0 if "XAU" in selected_pair else (1.0 if "ETH" in selected_pair else 100000.0)
        contract_size = st.number_input(
            "**লট / কন্ট্রাক্ট গুণক (Gold: ১০০, FX: ১০০০০০, ETH: ১)**",
            min_value=0.0001,
            value=default_mult,
            step=1.0,
            key="rc_mult",
        )

        e1, e2 = st.columns(2)
        entry = e1.number_input("**এন্ট্রি প্রাইস (Entry)**", min_value=0.0, value=0.0, format="%.5f", key="rc_entry")
        sl = e2.number_input("**স্টপ লস (Stop Loss)**", min_value=0.0, value=0.0, format="%.5f", key="rc_sl")

    risk_amount = balance * (risk_pct / 100.0)
    price_diff = abs(entry - sl)

    st.markdown(
        f"""
        <div class="tv-panel">
            <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                <span style="color:#9598a1;"><b>সর্বোচ্চ রিস্ক পরিমাণ:</b></span>
                <span class="mono" style="color:#ef5350;"><b>${risk_amount:,.2f}</b></span>
            </div>
            <div style="display:flex; justify-content:space-between;">
                <span style="color:#9598a1;"><b>স্টপ লস দূরত্ব:</b></span>
                <span class="mono" style="color:#ffffff;"><b>{price_diff:.5f}</b></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if price_diff > 0 and contract_size > 0:
        position_size = risk_amount / (price_diff * contract_size)
        st.markdown(
            f"""
            <div class="tv-panel" style="border-color:#26a69a;">
                <div style="font-size:13px; color:#26a69a;"><b>প্রস্তাবিত পজিশন সাইজ ({selected_pair})</b></div>
                <div class="mono" style="font-size:24px; color:#ffffff; margin-top:4px;"><b>{position_size:.4f}</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info("**এন্ট্রি প্রাইস এবং স্টপ লস প্রাইস বসালে পজিশন সাইজ দেখাবে।**")
