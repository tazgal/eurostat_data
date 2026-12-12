
import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("⚡ Δεδομένα Ηλεκτρικής Ενέργειας - Καυσίμων")
st.caption("Δεδομένα από το Eurostat API")

tab_home, tab_industry, tab_balance, tab_flows, tab_map = st.tabs([
    "🏠 Οικιακοί",
    "🏭 Βιομηχανικοί",
    "⚖️ Σύνθεση Ενέργειας & ΑΠΕ",
    "🔄 Ροές Ισοζυγίου",
    "🗺️ Χάρτης"
])

# ==================== TAB 1: ΟΙΚΙΑΚΟΙ ====================
with tab_home:
    st.subheader("Τιμές για Οικιακούς Καταναλωτές")
    st.caption("Dataset: nrg_pc_204 — Electricity prices for household consumers")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table",
    )

    geo_options_home = {
        "Ελλάδα": "EL",
        "Γερμανία": "DE",
        "Γαλλία": "FR",
        "Ιταλία": "IT",
        "Ισπανία": "ES",
        "Μέσος όρος ΕΕ": "EU27_2020",
        "Ηνωμένο Βασίλειο": "UK",
    }

    nrg_cons_options = {
        "1000 – 2499 kWh": "KWH1000-2499",
        "2500 – 4999 kWh": "KWH2500-4999",
        "5000 – 14999 kWh": "KWH5000-14999",
        "15000+ kWh": "KWH15000+",
    }

    # --- Ενότητα 1: Μεμονωμένη χώρα ---
    st.markdown("### Ανάλυση μεμονωμένης χώρας")

    col_a, col_b = st.columns(2)
    with col_a:
        selected_label = st.selectbox("Χώρα", list(geo_options_home.keys()), key="home_geo")
        selected_geo = geo_options_home[selected_label]
    with col_b:
        selected_cons_label = st.selectbox(
            "Ζώνη κατανάλωσης", list(nrg_cons_options.keys()), index=1, key="home_cons"
        )
        selected_cons = nrg_cons_options[selected_cons_label]

    with st.spinner("Φόρτωση από Eurostat…"):
        df = fetch_eurostat(
            "nrg_pc_204", unit="KWH", geo=selected_geo, currency="EUR",
            sinceTimePeriod="2015-S1", nrg_cons=selected_cons, tax="I_TAX",
        )

    if df.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_label} στη ζώνη {selected_cons_label}.")
    else:
        df_display = (
            df[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
            .sort_values("time").reset_index(drop=True)
        )
        years = df_display["time"].str[:4].astype(int)

        latest = df_display.iloc[-1]["Τιμή EUR/kWh"]
        previous = df_display.iloc[-2]["Τιμή EUR/kWh"] if len(df_display) > 1 else latest
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταία τιμή", f"{latest:.3f} €/kWh", f"{latest - previous:+.3f}", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_display['Τιμή EUR/kWh'].mean():.3f} €/kWh")
        c3.metric("Μέγιστη", f"{df_display['Τιμή EUR/kWh'].max():.3f} €/kWh")

        st.divider()

        year_range = st.slider("Εύρος ετών", int(years.min()), int(years.max()),
                               (int(years.min()), int(years.max())), key="home_years")
        semester = st.selectbox("Εξάμηνο", ["Και τα δύο", "S1", "S2"], key="home_sem")

        mask = years.between(year_range[0], year_range[1])
        if semester != "Και τα δύο":
            mask &= df_display["time"].str.endswith(semester)
        df_filtered = df_display[mask].reset_index(drop=True)

        if df_filtered.empty:
            st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα.")
        else:
            chart_style = st.radio("Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                   horizontal=True, key="home_chart_style")
            if chart_style == "Γραμμή":
                fig = px.line(df_filtered, x="time", y="Τιμή EUR/kWh",
                              title=f"Οικιακές τιμές — {selected_label}", markers=True)
            elif chart_style == "Ράβδοι":
                fig = px.bar(df_filtered, x="time", y="Τιμή EUR/kWh",
                             title=f"Οικιακές τιμές — {selected_label}")
            else:
                fig = px.area(df_filtered, x="time", y="Τιμή EUR/kWh",
                              title=f"Οικιακές τιμές — {selected_label}")
            fig.update_layout(xaxis_title="Περίοδος", yaxis_title="Τιμή (EUR/kWh)", hovermode="x unified")
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("Πίνακας δεδομένων", expanded=False):
                st.dataframe(df_filtered, use_container_width=True)
                st.download_button(
                    "⬇️ Λήψη CSV",
                    df_filtered.to_csv(index=False).encode("utf-8"),
                    file_name=f"energy_home_{selected_geo}.csv", mime="text/csv",
                )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy_home"):
        fetch_eurostat.clear()
        st.rerun()

    # --- Ενότητα 2: Συγκρίσεις ---
    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών")

    compare_labels = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_options_home.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="home_compare_geos",
    )

    if not compare_labels:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames = []
        for label in compare_labels:
            code = geo_options_home[label]
            df_c = fetch_eurostat(
                "nrg_pc_204", unit="KWH", geo=code, currency="EUR",
                sinceTimePeriod="2015-S1", nrg_cons=selected_cons, tax="I_TAX",
            )
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
                df_c["Χώρα"] = label
                frames.append(df_c)

        if not frames:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_all = pd.concat(frames, ignore_index=True).sort_values("time")

            years_cmp = df_all["time"].str[:4].astype(int)
            cmp_range = st.slider("Εύρος ετών (σύγκριση)", int(years_cmp.min()), int(years_cmp.max()),
                                  (int(years_cmp.min()), int(years_cmp.max())), key="home_cmp_years")
            cmp_sem = st.selectbox("Εξάμηνο (σύγκριση)", ["Και τα δύο", "S1", "S2"], key="home_cmp_sem")

            mask_cmp = years_cmp.between(cmp_range[0], cmp_range[1])
            if cmp_sem != "Και τα δύο":
                mask_cmp &= df_all["time"].str.endswith(cmp_sem)
            df_cmp = df_all[mask_cmp]

            if df_cmp.empty:
                st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα σύγκρισης.")
            else:
                cmp_chart = st.radio("Τύπος γραφήματος (σύγκριση)", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                     horizontal=True, key="home_cmp_chart")
                if cmp_chart == "Γραμμή":
                    fig_cmp = px.line(df_cmp, x="time", y="Τιμή EUR/kWh", color="Χώρα", markers=True)
                elif cmp_chart == "Ράβδοι":
                    fig_cmp = px.bar(df_cmp, x="time", y="Τιμή EUR/kWh", color="Χώρα", barmode="group")
                else:
                    fig_cmp = px.area(df_cmp, x="time", y="Τιμή EUR/kWh", color="Χώρα")

                fig_cmp.update_layout(xaxis_title="Περίοδος", yaxis_title="Τιμή (EUR/kWh)", hovermode="x unified")
                st.plotly_chart(fig_cmp, use_container_width=True)

                summary = (
                    df_cmp.sort_values("time")
                    .groupby("Χώρα")
                    .agg(Τελευταία=("Τιμή EUR/kWh", "last"),
                         Μέση=("Τιμή EUR/kWh", "mean"),
                         Μέγιστη=("Τιμή EUR/kWh", "max"))
                    .round(3)
                )
                st.dataframe(summary, use_container_width=True)

# ==================== TAB 2: ΒΙΟΜΗΧΑΝΙΚΟΙ ====================
with tab_industry:
    st.subheader("Τιμές για Βιομηχανικούς Καταναλωτές")
    st.caption("Dataset: nrg_pc_205 — Electricity prices for non-household consumers")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_205/default/table",
    )

    geo_options_ind = {
        "Ελλάδα": "EL",
        "Γερμανία": "DE",
        "Γαλλία": "FR",
        "Ιταλία": "IT",
        "Ισπανία": "ES",
        "Μέσος όρος ΕΕ": "EU27_2020",
    }

    nrg_cons_options_ind = {
        "< 20 MWh": "MWH0-19",
        "20 – 499 MWh": "MWH20-499",
        "500 – 1999 MWh": "MWH500-1999",
        "2000 – 19999 MWh": "MWH2000-19999",
        "20000 – 69999 MWh": "MWH20000-69999",
        "70000 – 149999 MWh": "MWH70000-149999",
        "≥ 150000 MWh": "MWH150000+",
    }

    st.markdown("### Ανάλυση μεμονωμένης χώρας")

    col_a2, col_b2 = st.columns(2)
    with col_a2:
        selected_label_ind = st.selectbox("Χώρα", list(geo_options_ind.keys()), key="ind_geo")
        selected_geo_ind = geo_options_ind[selected_label_ind]
    with col_b2:
        selected_cons_label_ind = st.selectbox(
            "Ζώνη κατανάλωσης", list(nrg_cons_options_ind.keys()), index=2, key="ind_cons"
        )
        selected_cons_ind = nrg_cons_options_ind[selected_cons_label_ind]

    with st.spinner("Φόρτωση από Eurostat…"):
        df_ind = fetch_eurostat(
            "nrg_pc_205", unit="KWH", geo=selected_geo_ind, currency="EUR",
            sinceTimePeriod="2015-S1", nrg_cons=selected_cons_ind, tax="I_TAX",
        )

    if df_ind.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_label_ind} στη ζώνη {selected_cons_label_ind}.")
    else:
        df_display_ind = (
            df_ind[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
            .sort_values("time").reset_index(drop=True)
        )
        years_ind = df_display_ind["time"].str[:4].astype(int)

        latest_ind = df_display_ind.iloc[-1]["Τιμή EUR/kWh"]
        prev_ind = df_display_ind.iloc[-2]["Τιμή EUR/kWh"] if len(df_display_ind) > 1 else latest_ind
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταία τιμή", f"{latest_ind:.3f} €/kWh", f"{latest_ind - prev_ind:+.3f}", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_display_ind['Τιμή EUR/kWh'].mean():.3f} €/kWh")
        c3.metric("Μέγιστη", f"{df_display_ind['Τιμή EUR/kWh'].max():.3f} €/kWh")

        st.divider()

        year_range_ind = st.slider("Εύρος ετών", int(years_ind.min()), int(years_ind.max()),
                                   (int(years_ind.min()), int(years_ind.max())), key="ind_years")
        semester_ind = st.selectbox("Εξάμηνο", ["Και τα δύο", "S1", "S2"], key="ind_sem")

        mask_ind = years_ind.between(year_range_ind[0], year_range_ind[1])
        if semester_ind != "Και τα δύο":
            mask_ind &= df_display_ind["time"].str.endswith(semester_ind)
        df_filtered_ind = df_display_ind[mask_ind].reset_index(drop=True)

        if df_filtered_ind.empty:
            st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα.")
        else:
            chart_style_ind = st.radio("Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                       horizontal=True, key="ind_chart_style")
            if chart_style_ind == "Γραμμή":
                fig_ind = px.line(df_filtered_ind, x="time", y="Τιμή EUR/kWh",
                                  title=f"Βιομηχανικές τιμές — {selected_label_ind}", markers=True)
            elif chart_style_ind == "Ράβδοι":
                fig_ind = px.bar(df_filtered_ind, x="time", y="Τιμή EUR/kWh",
                                 title=f"Βιομηχανικές τιμές — {selected_label_ind}")
            else:
                fig_ind = px.area(df_filtered_ind, x="time", y="Τιμή EUR/kWh",
                                  title=f"Βιομηχανικές τιμές — {selected_label_ind}")
            fig_ind.update_layout(xaxis_title="Περίοδος", yaxis_title="Τιμή (EUR/kWh)", hovermode="x unified")
            st.plotly_chart(fig_ind, use_container_width=True)

            with st.expander("Πίνακας δεδομένων", expanded=False):
                st.dataframe(df_filtered_ind, use_container_width=True)
                st.download_button(
                    "⬇️ Λήψη CSV",
                    df_filtered_ind.to_csv(index=False).encode("utf-8"),
                    file_name=f"energy_industry_{selected_geo_ind}.csv", mime="text/csv",
                )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy_ind"):
        fetch_eurostat.clear()
        st.rerun()

    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών")

    compare_labels_ind = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_options_ind.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="ind_compare_geos",
    )

    if not compare_labels_ind:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames_ind = []
        for label in compare_labels_ind:
            code = geo_options_ind[label]
            df_c = fetch_eurostat(
                "nrg_pc_205", unit="KWH", geo=code, currency="EUR",
                sinceTimePeriod="2015-S1", nrg_cons=selected_cons_ind, tax="I_TAX",
            )
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
                df_c["Χώρα"] = label
                frames_ind.append(df_c)

        if not frames_ind:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_all_ind = pd.concat(frames_ind, ignore_index=True).sort_values("time")

            years_cmp_ind = df_all_ind["time"].str[:4].astype(int)
            cmp_range_ind = st.slider("Εύρος ετών (σύγκριση)", int(years_cmp_ind.min()), int(years_cmp_ind.max()),
                                      (int(years_cmp_ind.min()), int(years_cmp_ind.max())), key="ind_cmp_years")
            cmp_sem_ind = st.selectbox("Εξάμηνο (σύγκριση)", ["Και τα δύο", "S1", "S2"], key="ind_cmp_sem")

            mask_cmp_ind = years_cmp_ind.between(cmp_range_ind[0], cmp_range_ind[1])
            if cmp_sem_ind != "Και τα δύο":
                mask_cmp_ind &= df_all_ind["time"].str.endswith(cmp_sem_ind)
            df_cmp_ind = df_all_ind[mask_cmp_ind]

            if df_cmp_ind.empty:
                st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα σύγκρισης.")
            else:
                cmp_chart_ind = st.radio("Τύπος γραφήματος (σύγκριση)", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                         horizontal=True, key="ind_cmp_chart")
                if cmp_chart_ind == "Γραμμή":
                    fig_cmp_ind = px.line(df_cmp_ind, x="time", y="Τιμή EUR/kWh", color="Χώρα", markers=True)
                elif cmp_chart_ind == "Ράβδοι":
                    fig_cmp_ind = px.bar(df_cmp_ind, x="time", y="Τιμή EUR/kWh", color="Χώρα", barmode="group")
                else:
                    fig_cmp_ind = px.area(df_cmp_ind, x="time", y="Τιμή EUR/kWh", color="Χώρα")

                fig_cmp_ind.update_layout(xaxis_title="Περίοδος", yaxis_title="Τιμή (EUR/kWh)", hovermode="x unified")
                st.plotly_chart(fig_cmp_ind, use_container_width=True)

                summary_ind = (
                    df_cmp_ind.sort_values("time")
                    .groupby("Χώρα")
                    .agg(Τελευταία=("Τιμή EUR/kWh", "last"),
                         Μέση=("Τιμή EUR/kWh", "mean"),
                         Μέγιστη=("Τιμή EUR/kWh", "max"))
                    .round(3)
                )
                st.dataframe(summary_ind, use_container_width=True)

# ==================== TAB 3: ΣΥΝΘΕΣΗ ΕΝΕΡΓΕΙΑΣ & ΑΠΕ ====================
with tab_balance:
    st.subheader("Σύνθεση Διαθέσιμης Ενέργειας & ΑΠΕ")
    st.caption("Dataset: nrg_bal_s — Gross Available Energy (GAE)")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/nrg_bal_s/default/table",
    )

    geo_options_bal = {
        "Ελλάδα": "EL",
        "Γερμανία": "DE",
        "Γαλλία": "FR",
        "Ιταλία": "IT",
        "Ισπανία": "ES",
        "Μέσος όρος ΕΕ": "EU27_2020",
    }

    col_a_bal, col_b_bal = st.columns(2)
    with col_a_bal:
        selected_label_bal = st.selectbox("Χώρα", list(geo_options_bal.keys()), key="bal_geo")
        selected_geo_bal = geo_options_bal[selected_label_bal]
    with col_b_bal:
        selected_year_bal = st.selectbox("Έτος", list(range(2024, 2014, -1)), key="bal_year")

    # --- 1. Σύνθεση ενέργειας ανά καύσιμο ---
    st.markdown("#### Σύνθεση διαθέσιμης ενέργειας (Gross Available Energy)")

    fuels = {
        "Πετρέλαιο & παράγωγα": "O4000XBIO",
        "Φυσικό αέριο": "G3000",
        "Στερεά ορυκτά καύσιμα": "C0000X0350-0370",
        "Πυρηνική ενέργεια": "N900H",
        "Ανανεώσιμες πηγές": "RA000",
    }

    frames_bal = []
    for fuel_label, siec_code in fuels.items():
        df_fuel = fetch_eurostat(
            "nrg_bal_s", unit="GWH", geo=selected_geo_bal,
            nrg_bal="GAE", siec=siec_code,
            sinceTimePeriod=str(selected_year_bal),
            untilTimePeriod=str(selected_year_bal),
        )
        if not df_fuel.empty:
            frames_bal.append({"Καύσιμο": fuel_label, "Τιμή (GWh)": df_fuel["value"].iloc[0]})

    if frames_bal:
        df_bal = pd.DataFrame(frames_bal)
        df_total = fetch_eurostat(
            "nrg_bal_s", unit="GWH", geo=selected_geo_bal,
            nrg_bal="GAE", siec="TOTAL",
            sinceTimePeriod=str(selected_year_bal),
            untilTimePeriod=str(selected_year_bal),
        )
        if not df_total.empty:
            other_val = df_total["value"].iloc[0] - df_bal["Τιμή (GWh)"].sum()
            if other_val > 0:
                df_bal = pd.concat(
                    [df_bal, pd.DataFrame([{"Καύσιμο": "Άλλα", "Τιμή (GWh)": other_val}])],
                    ignore_index=True,
                )

        fig_pie = px.pie(
            df_bal, values="Τιμή (GWh)", names="Καύσιμο",
            title=f"Σύνθεση ενέργειας — {selected_label_bal} ({selected_year_bal})",
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        st.dataframe(df_bal, use_container_width=True)
    else:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_label_bal} το {selected_year_bal}.")

    # --- 2. Σύγκριση με ΕΕ: Μερίδιο ανανεώσιμων ---
    st.divider()
    st.markdown("#### Μερίδιο ανανεώσιμων πηγών στη διαθέσιμη ενέργεια")

    compare_geos_bal = {"Ελλάδα": "EL", "Μέσος όρος ΕΕ": "EU27_2020"}
    renewable_data = []

    for label, code in compare_geos_bal.items():
        df_ren = fetch_eurostat(
            "nrg_bal_s", unit="GWH", geo=code, nrg_bal="GAE", siec="RA000",
            sinceTimePeriod="2015", untilTimePeriod=str(selected_year_bal),
        )
        df_total = fetch_eurostat(
            "nrg_bal_s", unit="GWH", geo=code, nrg_bal="GAE", siec="TOTAL",
            sinceTimePeriod="2015", untilTimePeriod=str(selected_year_bal),
        )
        if not df_ren.empty and not df_total.empty:
            merged = df_ren[["time", "value"]].merge(
                df_total[["time", "value"]], on="time", suffixes=("_ren", "_total")
            )
            merged["Μερίδιο (%)"] = merged["value_ren"] / merged["value_total"] * 100
            merged["Χώρα"] = label
            renewable_data.append(merged[["time", "Χώρα", "Μερίδιο (%)"]])

    if renewable_data:
        df_ren_all = pd.concat(renewable_data, ignore_index=True)
        fig_ren = px.line(
            df_ren_all, x="time", y="Μερίδιο (%)", color="Χώρα", markers=True,
            title="Μερίδιο ανανεώσιμων πηγών στη διαθέσιμη ενέργεια",
        )
        fig_ren.update_layout(xaxis_title="Έτος", yaxis_title="Μερίδιο (%)", hovermode="x unified")
        st.plotly_chart(fig_ren, use_container_width=True)
    else:
        st.warning("Δεν βρέθηκαν δεδομένα για τη σύγκριση ανανεώσιμων πηγών.")

# ==================== TAB 4: ΡΟΕΣ ΕΝΕΡΓΕΙΑΚΟΥ ΙΣΟΖΥΓΙΟΥ ====================
with tab_flows:
    st.subheader("Ροές Ενεργειακού Ισοζυγίου")
    st.caption("Dataset: nrg_bal_s — Primary production, Imports/Exports, Transformation, Final consumption")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/nrg_bal_s/default/table",
    )

    geo_options_flows = {
        "Ελλάδα": "EL",
        "Γερμανία": "DE",
        "Γαλλία": "FR",
        "Ιταλία": "IT",
        "Ισπανία": "ES",
        "Μέσος όρος ΕΕ": "EU27_2020",
    }

    flow_options = {
        "Πρωτογενής παραγωγή": "PPRD",
        "Εισαγωγές": "IMP",
        "Εξαγωγές": "EXP",
        "Είσοδος μετασχηματισμού": "TI_E",
        "Έξοδος μετασχηματισμού": "TO",
        "Τελική κατανάλωση ενέργειας": "FC_E",
    }

    siec_options_flows = {
        "Σύνολο (όλα τα προϊόντα)": "TOTAL",
        "Πετρέλαιο & παράγωγα": "O4000XBIO",
        "Φυσικό αέριο": "G3000",
        "Στερεά ορυκτά καύσιμα": "C0000X0350-0370",
        "Ανανεώσιμες πηγές": "RA000",
    }

    # --- Ενότητα 1: Μεμονωμένη χώρα ---
    st.markdown("### Ανάλυση μεμονωμένης χώρας")

    col_a_f, col_b_f, col_c_f = st.columns(3)
    with col_a_f:
        selected_label_f = st.selectbox("Χώρα", list(geo_options_flows.keys()), key="flows_geo")
        selected_geo_f = geo_options_flows[selected_label_f]
    with col_b_f:
        selected_flow_label = st.selectbox("Ροή ενέργειας", list(flow_options.keys()), key="flows_flow")
        selected_flow = flow_options[selected_flow_label]
    with col_c_f:
        selected_siec_label = st.selectbox("Ενεργειακό προϊόν", list(siec_options_flows.keys()), key="flows_siec")
        selected_siec = siec_options_flows[selected_siec_label]

    with st.spinner("Φόρτωση από Eurostat…"):
        df_flow = fetch_eurostat(
            "nrg_bal_s", unit="GWH", geo=selected_geo_f,
            nrg_bal=selected_flow, siec=selected_siec,
            sinceTimePeriod="2015", untilTimePeriod="2024",
        )

    if df_flow.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {selected_flow_label} — {selected_siec_label} ({selected_label_f}).")
    else:
        df_flow_display = (
            df_flow[["time", "value"]].rename(columns={"value": "Τιμή (GWh)"})
            .sort_values("time").reset_index(drop=True)
        )
        years_f = df_flow_display["time"].astype(int)

        latest_f = df_flow_display.iloc[-1]["Τιμή (GWh)"]
        prev_f = df_flow_display.iloc[-2]["Τιμή (GWh)"] if len(df_flow_display) > 1 else latest_f
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταία τιμή", f"{latest_f:,.0f} GWh", f"{latest_f - prev_f:+,.0f}", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_flow_display['Τιμή (GWh)'].mean():,.0f} GWh")
        c3.metric("Μέγιστη", f"{df_flow_display['Τιμή (GWh)'].max():,.0f} GWh")

        st.divider()

        year_range_f = st.slider("Εύρος ετών", int(years_f.min()), int(years_f.max()),
                                 (int(years_f.min()), int(years_f.max())), key="flows_years")
        df_filtered_f = df_flow_display[years_f.between(year_range_f[0], year_range_f[1])].reset_index(drop=True)

        if df_filtered_f.empty:
            st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα.")
        else:
            chart_style_f = st.radio("Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                     horizontal=True, key="flows_chart_style")
            title_f = f"{selected_flow_label} — {selected_siec_label} ({selected_label_f})"
            if chart_style_f == "Γραμμή":
                fig_f = px.line(df_filtered_f, x="time", y="Τιμή (GWh)", title=title_f, markers=True)
            elif chart_style_f == "Ράβδοι":
                fig_f = px.bar(df_filtered_f, x="time", y="Τιμή (GWh)", title=title_f)
            else:
                fig_f = px.area(df_filtered_f, x="time", y="Τιμή (GWh)", title=title_f)
            fig_f.update_layout(xaxis_title="Έτος", yaxis_title="Τιμή (GWh)", hovermode="x unified")
            st.plotly_chart(fig_f, use_container_width=True)

            with st.expander("Πίνακας δεδομένων", expanded=False):
                st.dataframe(df_filtered_f, use_container_width=True)
                st.download_button(
                    "⬇️ Λήψη CSV",
                    df_filtered_f.to_csv(index=False).encode("utf-8"),
                    file_name=f"energy_flows_{selected_geo_f}_{selected_flow}.csv", mime="text/csv",
                )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_energy_flows"):
        fetch_eurostat.clear()
        st.rerun()

    # --- Ενότητα 2: Συγκρίσεις χωρών ---
    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών")

    compare_labels_f = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_options_flows.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="flows_compare_geos",
    )

    if not compare_labels_f:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames_f = []
        for label in compare_labels_f:
            code = geo_options_flows[label]
            df_c = fetch_eurostat(
                "nrg_bal_s", unit="GWH", geo=code,
                nrg_bal=selected_flow, siec=selected_siec,
                sinceTimePeriod="2015", untilTimePeriod="2024",
            )
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Τιμή (GWh)"})
                df_c["Χώρα"] = label
                frames_f.append(df_c)

        if not frames_f:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_all_f = pd.concat(frames_f, ignore_index=True).sort_values("time")
            years_cmp_f = df_all_f["time"].astype(int)

            cmp_range_f = st.slider("Εύρος ετών (σύγκριση)", int(years_cmp_f.min()), int(years_cmp_f.max()),
                                    (int(years_cmp_f.min()), int(years_cmp_f.max())), key="flows_cmp_years")
            df_cmp_f = df_all_f[years_cmp_f.between(cmp_range_f[0], cmp_range_f[1])]

            if df_cmp_f.empty:
                st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα σύγκρισης.")
            else:
                cmp_chart_f = st.radio("Τύπος γραφήματος (σύγκριση)", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                                       horizontal=True, key="flows_cmp_chart")
                cmp_title_f = f"Σύγκριση: {selected_flow_label} — {selected_siec_label}"
                if cmp_chart_f == "Γραμμή":
                    fig_cmp_f = px.line(df_cmp_f, x="time", y="Τιμή (GWh)", color="Χώρα", markers=True, title=cmp_title_f)
                elif cmp_chart_f == "Ράβδοι":
                    fig_cmp_f = px.bar(df_cmp_f, x="time", y="Τιμή (GWh)", color="Χώρα", barmode="group", title=cmp_title_f)
                else:
                    fig_cmp_f = px.area(df_cmp_f, x="time", y="Τιμή (GWh)", color="Χώρα", title=cmp_title_f)

                fig_cmp_f.update_layout(xaxis_title="Έτος", yaxis_title="Τιμή (GWh)", hovermode="x unified")
                st.plotly_chart(fig_cmp_f, use_container_width=True)

                summary_f = (
                    df_cmp_f.sort_values("time")
                    .groupby("Χώρα")
                    .agg(
                        Τελευταία=("Τιμή (GWh)", "last"),
                        Μέση=("Τιμή (GWh)", "mean"),
                        Μέγιστη=("Τιμή (GWh)", "max"),
                    )
                    .round(0)
                )
                st.dataframe(summary_f, use_container_width=True)

# ==================== TAB 5: ΧΑΡΤΗΣ ====================
with tab_map:
    st.subheader("🗺️ Γεωγραφική Κατανομή Τιμών Ενέργειας")
    st.caption("Επιλέξτε δείκτη και έτος για να δείτε την κατάσταση ανά χώρα")

    # Φόρτωση GeoJSON (με cache)
    @st.cache_data
    def load_nuts_geojson():
        import json
        with open("nuts0.geojson", "r", encoding="utf-8") as f:
            return json.load(f)

    try:
        nuts_geojson = load_nuts_geojson()
    except FileNotFoundError:
        st.error("Δεν βρέθηκε το αρχείο nuts0.geojson. Κατεβάστε το από τη σελίδα NUTS 2024 του GISCO και τοποθετήστε το στον φάκελο του έργου.")
        st.stop()

    # Επιλογή δείκτη και έτους
    col_map1, col_map2 = st.columns(2)
    with col_map1:
        map_indicator = st.selectbox(
            "Δείκτης",
            ["Τιμή οικιακής ηλεκτρικής ενέργειας (€/kWh)", "Μερίδιο ανανεώσιμων πηγών (%)"],
            key="map_indicator",
        )
    with col_map2:
        map_year = st.selectbox("Έτος", list(range(2024, 2014, -1)), key="map_year")

    # Λήψη δεδομένων για όλες τις χώρες της ΕΕ
    eu_countries = {
        "AT": "Αυστρία", "BE": "Βέλγιο", "BG": "Βουλγαρία", "HR": "Κροατία",
        "CY": "Κύπρος", "CZ": "Τσεχία", "DK": "Δανία", "EE": "Εσθονία",
        "FI": "Φινλανδία", "FR": "Γαλλία", "DE": "Γερμανία", "EL": "Ελλάδα",
        "HU": "Ουγγαρία", "IE": "Ιρλανδία", "IT": "Ιταλία", "LV": "Λετονία",
        "LT": "Λιθουανία", "LU": "Λουξεμβούργο", "MT": "Μάλτα", "NL": "Ολλανδία",
        "PL": "Πολωνία", "PT": "Πορτογαλία", "RO": "Ρουμανία", "SK": "Σλοβακία",
        "SI": "Σλοβενία", "ES": "Ισπανία", "SE": "Σουηδία",
    }

    map_data = []
    with st.spinner("Φόρτωση δεδομένων χάρτη…"):
        for code, name in eu_countries.items():
            try:
                if map_indicator.startswith("Τιμή"):
                    # Χρήση nrg_pc_204 (οικιακές τιμές), ζώνη 2500-4999 kWh, με φόρους
                    df_c = fetch_eurostat(
                        "nrg_pc_204", unit="KWH", geo=code, currency="EUR",
                        sinceTimePeriod=f"{map_year}-S1", untilTimePeriod=f"{map_year}-S2",
                        nrg_cons="KWH2500-4999", tax="I_TAX",
                    )
                    if not df_c.empty:
                        # Λήψη της πιο πρόσφατης διαθέσιμης τιμής του έτους
                        val = df_c.sort_values("time")["value"].iloc[-1]
                        map_data.append({"geo": code, "value": val, "name": name})
                else:
                    # Χρήση nrg_bal_s για μερίδιο ανανεώσιμων πηγών
                    df_ren = fetch_eurostat(
                        "nrg_bal_s", unit="GWH", geo=code, nrg_bal="GAE", siec="RA000",
                        sinceTimePeriod=str(map_year), untilTimePeriod=str(map_year),
                    )
                    df_total = fetch_eurostat(
                        "nrg_bal_s", unit="GWH", geo=code, nrg_bal="GAE", siec="TOTAL",
                        sinceTimePeriod=str(map_year), untilTimePeriod=str(map_year),
                    )
                    if not df_ren.empty and not df_total.empty:
                        share = (df_ren["value"].iloc[0] / df_total["value"].iloc[0]) * 100
                        map_data.append({"geo": code, "value": share, "name": name})
            except Exception:
                continue

    if not map_data:
        st.warning(f"Δεν βρέθηκαν δεδομένα για το έτος {map_year}.")
    else:
        df_map = pd.DataFrame(map_data)

        # Δημιουργία χάρτη
        if map_indicator.startswith("Τιμή"):
            color_scale = "Viridis"
            color_label = "Τιμή (€/kWh)"
        else:
            color_scale = "Greens"
            color_label = "Μερίδιο (%)"

        fig_map = px.choropleth(
            df_map,
            geojson=nuts_geojson,
            locations="geo",
            featureidkey="properties.NUTS_ID",  # Πεδίο κωδικού χώρας στο GeoJSON
            color="value",
            color_continuous_scale=color_scale,
            scope="europe",
            labels={"value": color_label, "name": "Χώρα"},
            hover_name="name",
            title=f"{map_indicator} — {map_year}",
        )
        fig_map.update_geos(fitbounds="locations", visible=False)
        fig_map.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
        st.plotly_chart(fig_map, use_container_width=True)

        # Πίνακας δεδομένων
        with st.expander("Πίνακας δεδομένων χάρτη", expanded=False):
            df_table = df_map[["name", "value"]].rename(columns={"name": "Χώρα", "value": color_label})
            st.dataframe(df_table.sort_values(color_label, ascending=False), use_container_width=True)
