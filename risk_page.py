import streamlit as st


def render_risk_calculator(data: dict) -> None:
    st.subheader("Risk & Position Calculator")

    col_a, col_b = st.columns(2)
    balance = col_a.number_input(
        "Account Balance ($)",
        min_value=1.0,
        value=float(data.get("balance", 1000.0)),
        step=50.0,
        key="rc_balance",
    )
    risk_pct = col_b.number_input(
        "Risk (%)",
        min_value=0.1,
        max_value=50.0,
        value=float(data.get("risk_pct", 1.0)),
        step=0.1,
        key="rc_risk",
    )

    pair_list = list(data["pairs"].keys())
    selected_pair = st.selectbox("Pair", pair_list, key="rc_pair")
    contract_size = st.number_input(
        "Contract / Lot Multiplier (e.g. 100 for Gold, 100000 for FX, 1 for ETH)",
        min_value=0.0001,
        value=100.0 if "XAU" in selected_pair else (1.0 if "ETH" in selected_pair else 100000.0),
        step=1.0,
        key="rc_mult",
    )

    c1, c2 = st.columns(2)
    entry = c1.number_input("Entry Price", min_value=0.0, value=0.0, format="%.5f", key="rc_entry")
    sl = c2.number_input("Stop Loss Price", min_value=0.0, value=0.0, format="%.5f", key="rc_sl")

    risk_amount = balance * (risk_pct / 100.0)
    price_diff = abs(entry - sl)

    st.divider()
    m1, m2 = st.columns(2)
    m1.metric("Max Risk Amount", f"${risk_amount:,.2f}")
    m2.metric("SL Distance", f"{price_diff:.5f}")

    if price_diff > 0 and contract_size > 0:
        position_size = risk_amount / (price_diff * contract_size)
        st.success(f"Recommended Position Size: **{position_size:.4f}**")
    else:
        st.info("Entry Price এবং Stop Loss Price বসালে পজিশন সাইজ দেখাবে।")
