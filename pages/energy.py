# pages/energy.py
import streamlit as st
from utils import fetch_eurostat

st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας στην Ελλάδα")
st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")

with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "nrg_pc_204",
        unit="KWH",
        geo="EL",
        currency="EUR",
        sinceTimePeriod="2015-S1",
        nrg_cons="KWH2500-4999",
        tax="I_TAX"
    )

if df.empty:
    st.warning("Δεν βρέθηκαν δεδομένα — δοκίμασε άλλη περίοδο.")
else:
    df_display = df[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
    df_display = df_display.sort_values("time")
    st.dataframe(df_display, use_container_width=True)
    st.line_chart(df_display, x="time", y="Τιμή EUR/kWh")

if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy"):
    fetch_eurostat.clear()
    st.rerun()
