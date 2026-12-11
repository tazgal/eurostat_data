import streamlit as st
from utils import fetch_eurostat

st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας στην Ελλάδα")
st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")

with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "nrg_pc_204", unit="KWH", geo="EL", currency="EUR",
        sinceTimePeriod="2015-S1", nrg_cons="KWH2500-4999", tax="I_TAX"
    )

if df.empty:
    st.warning("Δεν βρέθηκαν δεδομένα — δοκίμασε άλλη περίοδο.")
else:
    df_display = df[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"}).sort_values("time")

    # Metrics
    latest = df_display.iloc[-1]["Τιμή EUR/kWh"]
    previous = df_display.iloc[-2]["Τιμή EUR/kWh"] if len(df_display) > 1 else latest
    c1, c2, c3 = st.columns(3)
    c1.metric("Τελευταία τιμή", f"{latest:.3f} €/kWh", f"{latest - previous:+.3f}")
    c2.metric("Μέσος όρος", f"{df_display['Τιμή EUR/kWh'].mean():.3f} €/kWh")
    c3.metric("Μέγιστη", f"{df_display['Τιμή EUR/kWh'].max():.3f} €/kWh")

    # Επιλογή τύπου γραφήματος
    chart_type = st.radio("Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"], horizontal=True)

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Εξέλιξη τιμής")
        if chart_type == "Γραμμή":
            st.line_chart(df_display, x="time", y="Τιμή EUR/kWh")
        elif chart_type == "Ράβδοι":
            st.bar_chart(df_display, x="time", y="Τιμή EUR/kWh")
        else:
            st.area_chart(df_display, x="time", y="Τιμή EUR/kWh")
    with col_right:
        st.subheader("Σύγκριση ανά περίοδο")
        st.bar_chart(df_display, x="time", y="Τιμή EUR/kWh")

    # Πίνακας και λήψη
    with st.expander("Πίνακας δεδομένων", expanded=False):
        st.dataframe(df_display, use_container_width=True)
        st.download_button(
            "⬇️ Λήψη CSV",
            df_display.to_csv(index=False).encode("utf-8"),
            file_name="energy_prices_el.csv",
            mime="text/csv",
        )

if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy"):
    fetch_eurostat.clear()
    st.rerun()
