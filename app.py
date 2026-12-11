
import streamlit as st

st.set_page_config(page_title="Eurostat – Δείκτες", layout="wide")

pg = st.navigation([
    st.Page("pages/energy.py", title="⚡ Ενέργεια"),
    st.Page("pages/deficit.py", title="📊 Έλλειμμα"),
    st.Page("pages/inflation.py", title="📈 Πληθωρισμός"),
])
pg.run()


    
