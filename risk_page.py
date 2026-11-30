import streamlit as st


def render_risk_calculator(data: dict) -> None:
    st.subheader("**রিস্ক ও পজিশন ক্যালকুলেটর**")

    col_a, col_b = st.columns(2)
    balance = col_a.number_input(
        "অ্যাকাউন্ট ব্যালেন্স ($)",
        min_value=1.0,
        value=float(data.get("balance", 1000.0)),
        step=50.0,
        key="rc_balance",
    )
    risk_pct = col_b.number_input(
        "রিস্ক (%)",
        min_value=0.1,
        max_value=50.0,
        value=float(data.get("risk_pct", 1.0)),
        step=0.1,
        key="rc_risk",
    )

    pair_list = list(data["pairs"].keys())
    selected_pair = st.selectbox("ট্রেডিং পেয়ার", pair_list, key="rc_pair")
    contract_size = st.number_input(
        "কন্ট্রাক্ট / লট গুণক (Gold: ১০০, FX: ১০০০০০, ETH: ১)",
        min_value=0.0001,
        value=100.0 if "XAU" in selected_pair else (1.0 if "ETH" in selected_pair else 100000.0),
        step=1.0,
        key="rc_mult",
    )

    c1, c2 = st.columns(2)
    entry = c1.number_input("এন্ট্রি প্রাইস (Entry)", min_value=0.0, value=0.0, format="%.5f", key="rc_entry")
    sl = c2.number_input("স্টপ লস প্রাইস (Stop Loss)", min_value=0.0, value=0.0, format="%.5f", key="rc_sl")

    risk_amount = balance * (risk_pct / 100.0)
    price_diff = abs(entry - sl)

    st.divider()
    m1, m2 = st.columns(2)
    m1.metric("**সর্বোচ্চ রিস্ক পরিমাণ**", f"${risk_amount:,.2f}")
    m2.metric("**স্টপ লস দূরত্ব**", f"{price_diff:.5f}")

    if price_diff > 0 and contract_size > 0:
        position_size = risk_amount / (price_diff * contract_size)
        st.success(f"**প্রস্তাবিত পজিশন সাইজ:** **{position_size:.4f}**")
    else:
        st.info("**এন্ট্রি প্রাইস এবং স্টপ লস প্রাইস বসালে পজিশন সাইজ দেখাবে।**")
