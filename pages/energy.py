import streamlit as st
from utils import fetch_eurostat

st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας")
st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")

# --- Επιλογή χώρας ---
geo_options = {"Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR", "Ιταλία": "IT"}
selected_label = st.selectbox("Χώρα", list(geo_options.keys()))
selected_geo = geo_options[selected_label]

# --- Ανάκτηση δεδομένων ---
with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "nrg_pc_204",
        unit="KWH",
        geo=selected_geo,
        currency="EUR",
        sinceTimePeriod="2015-S1",
        nrg_cons="KWH2500-4999",
        tax="I_TAX",
    )

if df.empty:
    st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_label}.")
else:
    # --- Προετοιμασία δεδομένων ---
    df_display = (
        df[["time", "value"]]
        .rename(columns={"value": "Τιμή EUR/kWh"})
        .sort_values("time")
        .reset_index(drop=True)
    )
    years = df_display["time"].str[:4].astype(int)

    # --- Φίλτρα ---
    year_range = st.slider(
        "Εύρος ετών",
        min_value=int(years.min()),
        max_value=int(years.max()),
        value=(int(years.min()), int(years.max())),
    )
    semester = st.selectbox("Εξάμηνο", ["Και τα δύο", "S1", "S2"])

    mask = years.between(year_range[0], year_range[1])
    if semester != "Και τα δύο":
        mask &= df_display["time"].str.endswith(semester)

    df_filtered = df_display[mask].reset_index(drop=True)

    if df_filtered.empty:
        st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα.")
    else:
        # --- Metrics ---
        latest = df_filtered.iloc[-1]["Τιμή EUR/kWh"]
        previous = (
            df_filtered.iloc[-2]["Τιμή EUR/kWh"]
            if len(df_filtered) > 1
            else latest
        )
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταία τιμή", f"{latest:.3f} €/kWh", f"{latest - previous:+.3f}")
        c2.metric("Μέσος όρος", f"{df_filtered['Τιμή EUR/kWh'].mean():.3f} €/kWh")
        c3.metric("Μέγιστη", f"{df_filtered['Τιμή EUR/kWh'].max():.3f} €/kWh")

        # --- Επιλογή τύπου γραφήματος ---
        chart_type = st.radio(
            "Τύπος γραφήματος",
            ["Γραμμή", "Ράβδοι", "Περιοχή"],
            horizontal=True,
        )

        # --- Δύο γραφήματα δίπλα-δίπλα ---
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Εξέλιξη τιμής")
            if chart_type == "Γραμμή":
                st.line_chart(df_filtered, x="time", y="Τιμή EUR/kWh")
            elif chart_type == "Ράβδοι":
                st.bar_chart(df_filtered, x="time", y="Τιμή EUR/kWh")
            else:
                st.area_chart(df_filtered, x="time", y="Τιμή EUR/kWh")

        with col_right:
            st.subheader("Σύγκριση ανά περίοδο")
            st.bar_chart(df_filtered, x="time", y="Τιμή EUR/kWh")

        # --- Πίνακας και λήψη CSV ---
        with st.expander("Πίνακας δεδομένων", expanded=False):
            st.dataframe(df_filtered, use_container_width=True)
            st.download_button(
                "⬇️ Λήψη CSV",
                df_filtered.to_csv(index=False).encode("utf-8"),
                file_name=f"energy_prices_{selected_geo}.csv",
                mime="text/csv",
            )

# --- Κουμπί ανανέωσης ---
if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy"):
    fetch_eurostat.clear()
    st.rerun()
