import streamlit as st
from storage import save_data


def render_settings(data: dict) -> None:
    st.markdown('<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>⚙️ সেটিংস ও ডেটা ব্যবস্থাপনা</b></div>', unsafe_allow_html=True)

    with st.form("general_settings_form"):
        st.markdown("**অ্যাকাউন্ট ও ডিফল্ট রিস্ক**")
        c1, c2 = st.columns(2)
        balance = c1.number_input(
            "**বর্তমান ব্যালেন্স ($)**",
            min_value=1.0,
            value=float(data.get("balance", 1000.0)),
            step=50.0,
        )
        risk_pct = c2.number_input(
            "**ডিফল্ট রিস্ক (%)**",
            min_value=0.1,
            max_value=50.0,
            value=float(data.get("risk_pct", 1.0)),
            step=0.1,
        )

        st.divider()
        st.markdown("**ওয়াচলিস্ট পেয়ার ও প্রাইস আপডেট**")
        updated_pairs = {}
        for pair, cfg in data["pairs"].items():
            st.markdown(f"**{pair} — {cfg.get('name', '')}**")
            p1, p2, p3, p4 = st.columns([1, 1.5, 1.5, 1.5])
            active = p1.checkbox("**চালু**", value=bool(cfg.get("active", True)), key=f"act_{pair}")
            pdh = p2.number_input("**PDH**", value=float(cfg["pdh"]), format="%.5f", key=f"pdh_{pair}")
            pdl = p3.number_input("**PDL**", value=float(cfg["pdl"]), format="%.5f", key=f"pdl_{pair}")
            curr = p4.number_input("**বর্তমান**", value=float(cfg["current"]), format="%.5f", key=f"cur_{pair}")
            updated_pairs[pair] = {
                **cfg,
                "active": active,
                "pdh": pdh,
                "pdl": pdl,
                "current": curr,
            }

        if st.form_submit_button("💾 সেটিংস সংরক্ষণ করুন"):
            data["balance"] = balance
            data["risk_pct"] = risk_pct
            data["pairs"] = updated_pairs
            save_data(data)
            st.success("**সেটিংস সফলভাবে সংরক্ষিত হয়েছে!**")
            st.rerun()

    st.divider()
    st.markdown("**🔔 নিউজ অ্যালার্ট যোগ ও পরিচালনা**")
    with st.form("add_news_form", clear_on_submit=True):
        n1, n2, n3 = st.columns(3)
        currency = n1.text_input("**কারেন্সি (যেমন: USD)**")
        bd_time = n2.text_input("**বিডি সময় (যেমন: ১৯:৩০)**")
        impact = n3.selectbox("**ইমপ্যাক্ট**", ["High", "Medium", "Low"])
        event = st.text_input("**ইভেন্টের নাম (যেমন: Core CPI m/m)**")
        if st.form_submit_button("➕ নিউজ অ্যালার্ট যোগ করুন"):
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
                st.success("**নতুন নিউজ অ্যালার্ট যুক্ত হয়েছে!**")
                st.rerun()
            else:
                st.warning("**কারেন্সি এবং ইভেন্টের নাম অবশ্যই দিন।**")

    alerts = data.get("news_alerts", [])
    if alerts:
        for idx, item in enumerate(alerts):
            c_txt, c_del = st.columns([4, 1])
            c_txt.markdown(
                f"**{item.get('currency')}** | **{item.get('time')} BD** | "
                f"**{item.get('impact')}** — **{item.get('event')}**"
            )
            if c_del.button("মুছুন", key=f"del_news_{idx}"):
                alerts.pop(idx)
                save_data(data)
                st.rerun()

        if st.button("🗑️ সব নিউজ অ্যালার্ট মুছুন"):
            data["news_alerts"] = []
            save_data(data)
            st.rerun()
