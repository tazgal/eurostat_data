
import streamlit as st

st.set_page_config(page_title="Eurostat – Δείκτες", layout="wide")

pg = st.navigation([
    st.Page("pages/general_economy.py", title="📈 Οικονομία"),
    st.Page("pages/energy.py", title="⚡ Ενέργεια"),
    st.Page("pages/salaries.py", title="📊 Απασχόληση - Μισθοί κα"),
    st.Page("pages/productivity.py", title="⏱️ Παραγωγικότητα εργασίας"),
    st.Page("pages/defence.py", title= "🛡️ Στρατιωτικές Δαπάνες"),
    st.Page("pages/home_cost.py", title= "🏠 Κόστος κατοικίας"),
    st.Page("pages/migration.py", title= "⛺ Μετανάστευση"),
])
pg.run()


    
