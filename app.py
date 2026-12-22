from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st

import db
import ai

st.set_page_config(page_title="AI Expense Tracker", page_icon="💸", layout="wide")
st.title("💸 AI Expense Tracker")
st.caption("Engine: Claude AI" if ai.ai_enabled() else "Engine: Free local smart parser (API key optional)")

tab_add, tab_dash, tab_ai, tab_hist = st.tabs(
    ["➕ Add Expense", "📊 Dashboard", "🤖 AI Insights", "🧾 History"])

# ---------- Add ----------
with tab_add:
    st.subheader("Bol ke likho (AI samajh lega)")
    sentence = st.text_input("Jaise: 'kal chai aur samosa 60 rupay' ya 'Uber 250 aaj'")
    if st.button("AI se add karo", type="primary") and sentence:
        with st.spinner("AI soch raha hai..."):
            try:
                r = ai.parse_expense(sentence, date.today().isoformat())
            except Exception as e:
                r, _ = None, st.error(f"AI error: {e}")
        if r:
            db.add_expense(date.fromisoformat(r["date"]), float(r["amount"]),
                           r["category"], r["description"])
            st.success(f"Added: ₹{r['amount']} · {r['category']} · {r['description']} ({r['date']})")
        elif r is None:
            st.warning("Amount samajh nahi aaya, manually add karo.")

    st.divider()
    st.subheader("Manual entry")
    with st.form("manual", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Date", date.today())
        amt = c2.number_input("Amount (₹)", min_value=0.0, step=10.0)
        cat = c3.selectbox("Category", ai.CATEGORIES)
        desc = st.text_input("Description")
        if st.form_submit_button("Save") and amt > 0:
            db.add_expense(d, amt, cat, desc)
            st.success("Saved!")

# ---------- Dashboard ----------
today = date.today()
m_start = today.replace(day=1)
m_end = (m_start + timedelta(days=32)).replace(day=1)

with tab_dash:
    cats = db.category_summary(m_start, m_end)
    daily = db.daily_summary(m_start, m_end)
    total = cats["total"].sum() if not cats.empty else 0
    st.metric(f"Is mahine ka kharcha ({m_start:%b %Y})", f"₹{total:,.0f}")
    if cats.empty:
        st.info("Abhi koi expense nahi hai.")
    else:
        a, b = st.columns(2)
        a.plotly_chart(px.pie(cats, names="category", values="total",
                              title="Category-wise"), use_container_width=True)
        b.plotly_chart(px.bar(daily, x="date", y="total",
                              title="Daily spending"), use_container_width=True)

# ---------- AI Insights ----------
with tab_ai:
    if st.button("Mere kharche ka analysis karo"):
        cats = db.category_summary(m_start, m_end)
        if cats.empty:
            st.info("Pehle kuch expenses add karo.")
        else:
            summary = f"Month: {m_start:%B %Y}\n" + cats.to_string(index=False)
            with st.spinner("Analysis ho raha hai..."):
                try:
                    st.markdown(ai.get_insights(summary))
                except Exception as e:
                    st.error(f"AI error: {e}")

# ---------- History ----------
with tab_hist:
    df = db.get_all()
    st.dataframe(df, use_container_width=True, hide_index=True)
    if not df.empty:
        c1, c2 = st.columns([1, 3])
        del_id = c1.number_input("Delete ID", min_value=1, step=1)
        if c1.button("Delete"):
            db.delete_expense(int(del_id))
            st.rerun()
        c2.download_button("⬇️ CSV download", df.to_csv(index=False), "expenses.csv")
