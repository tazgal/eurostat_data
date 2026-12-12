import streamlit as st
from utils import fetch_eurostat
import plotly.express as px

st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας (Οικιακοί Καταναλωτές)")
st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")

# --- 1. Επιλογή χώρας (χρειάζεται πρώτα για το fetch) ---
geo_options = {
    "Ελλάδα": "EL",
    "Γερμανία": "DE",
    "Γαλλία": "FR",
    "Ιταλία": "IT",
    "Ισπανία": "ES",
    "Μέσος όρος ΕΕ": "EU27_2020",
    "Ηνωμένο Βασίλειο": "UK",
}
selected_label = st.selectbox("Χώρα", list(geo_options.keys()))
selected_geo = geo_options[selected_label]

nrg_cons_options = {
    "1000 – 2499 kWh": "KWH1000-2499",
    "2500 – 4999 kWh": "KWH2500-4999",
    "5000 – 14999 kWh": "KWH5000-14999",
    "15000+ kWh": "KWH15000+",
}
selected_cons_label = st.selectbox(
    "Ζώνη κατανάλωσης",
    list(nrg_cons_options.keys()),
    index=1,  # Προεπιλογή: 2500-4999
)
selected_cons = nrg_cons_options[selected_cons_label]


# --- 2. Ανάκτηση δεδομένων ---
with st.spinner("Φόρτωση από Eurostat…"):
    df = fetch_eurostat(
        "nrg_pc_204",
        unit="KWH",
        geo=selected_geo,
        currency="EUR",
        sinceTimePeriod="2015-S1",
        nrg_cons=selected_cons,
        tax="I_TAX",
    )

if df.empty:
    st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_label}.")
else:
    df_display = (
        df[["time", "value"]]
        .rename(columns={"value": "Τιμή EUR/kWh"})
        .sort_values("time")
        .reset_index(drop=True)
    )
    years = df_display["time"].str[:4].astype(int)

    # --- 3. Metrics ΠΑΝΩ, από τα πλήρη δεδομένα της χώρας ---
    latest = df_display.iloc[-1]["Τιμή EUR/kWh"]
    previous = df_display.iloc[-2]["Τιμή EUR/kWh"] if len(df_display) > 1 else latest
    c1, c2, c3 = st.columns(3)
    c1.metric(":blue[Τελευταία τιμή]", f"{latest:.3f} €/kWh", f"{latest - previous:+.3f}",delta_color="inverse")
    c2.metric(":blue[Μέσος όρος]", f"{df_display['Τιμή EUR/kWh'].mean():.3f} €/kWh")
    c3.metric(":blue[Μέγιστη]", f"{df_display['Τιμή EUR/kWh'].max():.3f} €/kWh",delta_color="inverse")

    st.divider()

    # --- 4. Φίλτρα εύρους και εξαμήνου (κάτω από τα metrics) ---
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
        # --- 5. Γραφήματα και πίνακας ---
        chart_type = st.radio(
            "Τύπος γραφήματος",
            ["Γραμμή", "Ράβδοι", "Περιοχή"],
            horizontal=True,
        )

        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader(":blue[Εξέλιξη τιμής]")
            if chart_type == "Γραμμή":
                st.line_chart(df_filtered, x="time", y="Τιμή EUR/kWh")
            elif chart_type == "Ράβδοι":
                st.bar_chart(df_filtered, x="time", y="Τιμή EUR/kWh")
            else:
                st.area_chart(df_filtered, x="time", y="Τιμή EUR/kWh")

        with col_right:
            st.subheader(":blue[Σύγκριση ανά περίοδο]")
            st.bar_chart(df_filtered, x="time", y="Τιμή EUR/kWh")

st.subheader(":blue[Διαδραστικό γράφημα]")
if not df_filtered.empty:
    chart_style = st.radio(
        "Τύπος γραφήματος",
        ["Γραμμή", "Ράβδοι", "Περιοχή"],
        horizontal=True,
        key="energy_chart_style",  # μοναδικό key για να μην έχουμε DuplicateElementId
    )

    if chart_style == "Γραμμή":
        fig = px.line(
            df_filtered,
            x="time",
            y="Τιμή EUR/kWh",
            title="Εξέλιξη Τιμής Ηλεκτρικής Ενέργειας",
            markers=True,
        )
    elif chart_style == "Ράβδοι":
        fig = px.bar(
            df_filtered,
            x="time",
            y="Τιμή EUR/kWh",
            title="Τιμές Ηλεκτρικής Ενέργειας",
        )
    else:  # Περιοχή
        fig = px.area(
            df_filtered,
            x="time",
            y="Τιμή EUR/kWh",
            title="Εξέλιξη Τιμής Ηλεκτρικής Ενέργειας",
        )

    fig.update_layout(
        xaxis_title="Περίοδος",
        yaxis_title="Τιμή (EUR/kWh)",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("Πίνακας δεδομένων", expanded=False):
        st.dataframe(df_filtered, use_container_width=True)
        st.download_button(
            "⬇️ Λήψη CSV",
            df_filtered.to_csv(index=False).encode("utf-8"),
            file_name=f"energy_prices_{selected_geo}.csv",
            mime="text/csv",
        )

if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy"):
    fetch_eurostat.clear()
    st.rerun()
