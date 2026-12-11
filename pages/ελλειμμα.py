import streamlit as st
from utils import fetch_eurostat

st.title("📊 Έλλειμμα Γενικής Κυβέρνησης")
st.caption("Δεδομένα από το Eurostat API — tec00127 (ετήσια, % ΑΕΠ)")

with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "tec00127",
        lang="EN",
        geo="EL",
        unit="PC_GDP",
        na_item="B9"
    )

if df.empty:
    st.warning("Δεν βρέθηκαν δεδομένα.")
else:
    if "time" in df.columns and "value" in df.columns:
        df_display = df[["time", "value"]].rename(columns={"value": "Έλλειμμα (% ΑΕΠ)"})
        df_display = df_display.sort_values("time")
        st.dataframe(df_display, use_container_width=True)
        st.line_chart(df_display, x="time", y="Έλλειμμα (% ΑΕΠ)")
    else:
        st.write("Επιστράφηκαν στήλες:", df.columns.tolist())
        st.dataframe(df, use_container_width=True)

if st.button("🔄 Ανανέωση δεδομένων", key="refresh_deficit"):
    fetch_eurostat.clear()
    st.rerun()
