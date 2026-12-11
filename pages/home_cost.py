import streamlit as st
from utils import fetch_up()



df = fetch_eurostat(
    "prc_hpi_ooq",
    lang="EN",
    geo="EL",
    unit="RCH_A"
)

with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "teilm130",
        lang="EN",
        geo="EL",
        unit="PCH_SM",
        nace_r2=nace_options[selected_label],
    )


if df.empty:
    st.warning("Δεν βρέθηκαν δεδομένα.")
else:
    if "time" in df.columns and "value" in df.columns:
        df_display = df[["time", "value"]].rename(columns={"Τρίμηνο": "Κόστος εργασίας %μεταβολή σε σχέση με το αντίστοιιχο περσινό τρίμηνο"})
        df_display = df_display.sort_values("time")
        st.dataframe(df_display, use_container_width=True)
        st.line_chart(df_display, x="time", y="value")
    else:
        st.write("Επιστράφηκαν στήλες:", df.columns.tolist())
        st.dataframe(df, use_container_width=True)

if st.button("🔄 Ανανέωση δεδομένων", key="refresh_cost"):
    fetch_eurostat.clear()
    st.rerun()
