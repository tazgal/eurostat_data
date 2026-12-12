
import streamlit as st

st.set_page_config(page_title="Eurostat – Δείκτες", layout="wide")

pg = st.navigation([
    st.Page("pages/energy.py", title="⚡ Ενέργεια"),
    st.Page("pages/general_economy.py", title="📈 Οικονομία"),
    st.Page("pages/salaries.py", title="📊 Απασχόληση - Μισθοί κα"),
    st.Page("pages/cost_work.py", title="Κόστος Εργασίας"),
    st.Page("pages/home_cost.py", title="Κόστος κατοικίας"),
])
pg.run()


    
