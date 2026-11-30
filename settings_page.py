import streamlit as st
from storage import save_data


def render_settings(data: dict) -> None:
    st.subheader("Settings")

    with st.form("general_settings_form"):
        st.markdown("#### Account & Default Risk")
        c1, c2 = st.columns(2)
        balance = c1.number_input(
            "Starting / Current Balance ($)",
            min_value=1.0,
            value=float(data.get("balance", 1000.0)),
            step=50.0,
        )
        risk_pct = c2.number_input(
            "Default Risk (%)",
            min_value=0.1,
            max_value=50.0,
            value=float(data.get("risk_pct", 1.0)),
            step=0.1,
        )

        st.markdown("#### Watchlist Pairs & Prices")
        updated_pairs = {}
        for pair, cfg in data["pairs"].items():
            st.markdown(f"**{pair}**")
            p1, p2, p3, p4 = st.columns([1, 1.5, 1.5, 1.5])
            active = p1.checkbox("Show", value=bool(cfg.get("active", True)), key=f"act_{pair}")
            pdh = p2.number_input("PDH", value=float(cfg["pdh"]), format="%.5f", key=f"pdh_{pair}")
            pdl = p3.number_input("PDL", value=float(cfg["pdl"]), format="%.5f", key=f"pdl_{pair}")
            curr = p4.number_input("Current", value=float(cfg["current"]), format="%.5f", key=f"cur_{pair}")
            updated_pairs[pair] = {
                **cfg,
                "active": active,
                "pdh": pdh,
                "pdl": pdl,
                "current": curr,
            }

        if st.form_submit_button("Save Settings", type="primary"):
            data["balance"] = balance
            data["risk_pct"] = risk_pct
            data["pairs"] = updated_pairs
            save_data(data)
            st.success("সেটিংস সংরক্ষিত হয়েছে!")
            st.rerun()

    st.divider()
    st.markdown("#### News Alerts Manager")
    with st.form("add_news_form", clear_on_submit=True):
        n1, n2, n3 = st.columns(3)
        currency = n1.text_input("Currency (e.g. USD)")
        bd_time = n2.text_input("BD Time (e.g. 19:30)")
        impact = n3.selectbox("Impact", ["High", "Medium", "Low"])
        event = st.text_input("Event Name (e.g. Core CPI m/m)")
        if st.form_submit_button("Add News Alert"):
            if currency.strip() and event.strip():
                data.setdefault("news_alerts", []).append(
                    {
                        "currency": currency.strip().upper(),
                        "time": bd_time.strip(),
                        "impact": impact,
                        "event": event.strip(),
                    }
                )
                save_data(data)
                st.success("নিউজ অ্যালার্ট যুক্ত হয়েছে!")
                st.rerun()
            else:
                st.warning("Currency এবং Event Name দিন।")

    alerts = data.get("news_alerts", [])
    if alerts:
        for idx, item in enumerate(alerts):
            c_txt, c_del = st.columns([4, 1])
            c_txt.write(
                f"{item.get('currency')} | {item.get('time')} BD | {item.get('impact')} — {item.get('event')}"
            )
            if c_del.button("Delete", key=f"del_news_{idx}"):
                alerts.pop(idx)
                save_data(data)
                st.rerun()

        if st.button("Clear All News Alerts"):
            data["news_alerts"] = []
            save_data(data)
            st.rerun()
