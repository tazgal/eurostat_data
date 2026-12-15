import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("🏠 Κόστος Στέγασης")
st.caption("Δεδομένα από Eurostat — Επιβάρυνση στέγασης, τιμές κατοικιών, ενοίκια")

# Δημιουργία 4 tabs — σωστή αποδόμηση πλειάδας
tab_ob, tab_hpi, tab_rent, tab_extra = st.tabs([
    "📊 Επιβάρυνση Κόστους Στέγασης",
    "🏡 Δείκτης Τιμών Κατοικιών",
    "🔑 Δείκτης Ενοικίων",
    "📎 Συμπληρωματικά",
])

geo_housing = {
    "Ελλάδα": "EL",
    "Γερμανία": "DE",
    "Γαλλία": "FR",
    "Ιταλία": "IT",
    "Ισπανία": "ES",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

# ==================== TAB 1: ΕΠΙΒΑΡΥΝΣΗ ΚΟΣΤΟΥΣ ΣΤΕΓΑΣΗΣ ====================
with tab_ob:
    st.markdown("### Ποσοστό υπερβολικής επιβάρυνσης κόστους στέγασης")
    st.caption("Dataset: ilc_lvho07a — Ποσοστό πληθυσμού με κόστος στέγασης >40% του διαθέσιμου εισοδήματος")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table",
    )

    col_ob1, col_ob2 = st.columns(2)
    with col_ob1:
        sel_geo_ob = st.selectbox("Χώρα", list(geo_housing.keys()), key="ob_geo")
        sel_geo_ob_code = geo_housing[sel_geo_ob]
    with col_ob2:
        ob_breakdown = st.selectbox(
            "Ομαδοποίηση",
            ["Σύνολο", "Κατά εισοδηματικό πεμπτημόριο", "Κατά καθεστώς ιδιοκτησίας"],
            key="ob_breakdown",
        )

    with st.spinner("Φόρτωση από Eurostat…"):
        if ob_breakdown == "Σύνολο":
            df_ob = fetch_eurostat("ilc_lvho07a", geo=sel_geo_ob_code, sinceTimePeriod="2015")
        elif ob_breakdown == "Κατά εισοδηματικό πεμπτημόριο":
            df_ob = fetch_eurostat("ilc_lvho07b", geo=sel_geo_ob_code, sinceTimePeriod="2015")
        else:
            df_ob = fetch_eurostat("ilc_lvho07c", geo=sel_geo_ob_code, sinceTimePeriod="2015")

    if df_ob.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {sel_geo_ob}.")
    else:
        df_ob_display = (
            df_ob[["time", "value"]].rename(columns={"value": "Ποσοστό (%)"})
            .sort_values("time").reset_index(drop=True)
        )
        years_ob = df_ob_display["time"].str[:4].astype(int)

        latest_ob = df_ob_display.iloc[-1]["Ποσοστό (%)"]
        prev_ob = df_ob_display.iloc[-2]["Ποσοστό (%)"] if len(df_ob_display) > 1 else latest_ob
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταίο ποσοστό", f"{latest_ob:.1f}%", f"{latest_ob - prev_ob:+.1f} π.μ.", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_ob_display['Ποσοστό (%)'].mean():.1f}%")
        c3.metric("Μέγιστο", f"{df_ob_display['Ποσοστό (%)'].max():.1f}%")

        st.divider()

        year_range_ob = st.slider(
            "Εύρος ετών", int(years_ob.min()), int(years_ob.max()),
            (int(years_ob.min()), int(years_ob.max())), key="ob_years"
        )
        df_ob_filtered = df_ob_display[years_ob.between(year_range_ob[0], year_range_ob[1])].reset_index(drop=True)

        if df_ob_filtered.empty:
            st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα.")
        else:
            chart_style_ob = st.radio(
                "Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                horizontal=True, key="ob_chart_style"
            )
            title_ob = f"Επιβάρυνση κόστους στέγασης — {sel_geo_ob} ({ob_breakdown})"
            if chart_style_ob == "Γραμμή":
                fig_ob = px.line(df_ob_filtered, x="time", y="Ποσοστό (%)", title=title_ob, markers=True)
            elif chart_style_ob == "Ράβδοι":
                fig_ob = px.bar(df_ob_filtered, x="time", y="Ποσοστό (%)", title=title_ob)
            else:
                fig_ob = px.area(df_ob_filtered, x="time", y="Ποσοστό (%)", title=title_ob)

            fig_ob.update_layout(xaxis_title="Έτος", yaxis_title="Ποσοστό (%)", hovermode="x unified")
            st.plotly_chart(fig_ob, use_container_width=True)

            with st.expander("Πίνακας δεδομένων", expanded=False):
                st.dataframe(df_ob_filtered, use_container_width=True)
                st.download_button(
                    "⬇️ Λήψη CSV",
                    df_ob_filtered.to_csv(index=False).encode("utf-8"),
                    file_name=f"housing_overburden_{sel_geo_ob_code}.csv", mime="text/csv",
                )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_ob"):
        fetch_eurostat.clear()
        st.rerun()

    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών — Επιβάρυνση κόστους στέγασης")

    compare_ob = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_housing.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="ob_compare",
    )

    if not compare_ob:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames_ob = []
        for label in compare_ob:
            code = geo_housing[label]
            df_c = fetch_eurostat("ilc_lvho07a", geo=code, sinceTimePeriod="2015")
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Ποσοστό (%)"})
                df_c["Χώρα"] = label
                frames_ob.append(df_c)

        if not frames_ob:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_ob_all = pd.concat(frames_ob, ignore_index=True).sort_values("time")
            years_cmp_ob = df_ob_all["time"].str[:4].astype(int)
            cmp_range_ob = st.slider(
                "Εύρος ετών (σύγκριση)", int(years_cmp_ob.min()), int(years_cmp_ob.max()),
                (int(years_cmp_ob.min()), int(years_cmp_ob.max())), key="ob_cmp_years"
            )
            df_ob_cmp = df_ob_all[years_cmp_ob.between(cmp_range_ob[0], cmp_range_ob[1])]

            if df_ob_cmp.empty:
                st.warning("Δεν υπάρχουν δεδομένα για τα επιλεγμένα φίλτρα σύγκρισης.")
            else:
                cmp_chart_ob = st.radio(
                    "Τύπος γραφήματος (σύγκριση)", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                    horizontal=True, key="ob_cmp_chart"
                )
                if cmp_chart_ob == "Γραμμή":
                    fig_ob_cmp = px.line(df_ob_cmp, x="time", y="Ποσοστό (%)", color="Χώρα", markers=True)
                elif cmp_chart_ob == "Ράβδοι":
                    fig_ob_cmp = px.bar(df_ob_cmp, x="time", y="Ποσοστό (%)", color="Χώρα", barmode="group")
                else:
                    fig_ob_cmp = px.area(df_ob_cmp, x="time", y="Ποσοστό (%)", color="Χώρα")

                fig_ob_cmp.update_layout(
                    xaxis_title="Έτος", yaxis_title="Ποσοστό (%)",
                    hovermode="x unified", title="Σύγκριση επιβάρυνσης κόστους στέγασης"
                )
                st.plotly_chart(fig_ob_cmp, use_container_width=True)

                summary_ob = (
                    df_ob_cmp.sort_values("time")
                    .groupby("Χώρα")
                    .agg(Τελευταία=("Ποσοστό (%)", "last"),
                         Μέση=("Ποσοστό (%)", "mean"),
                         Μέγιστη=("Ποσοστό (%)", "max"))
                    .round(1)
                )
                st.dataframe(summary_ob, use_container_width=True)

# ==================== TAB 2: ΔΕΙΚΤΗΣ ΤΙΜΩΝ ΚΑΤΟΙΚΙΩΝ ====================
with tab_hpi:
    st.markdown("### Δείκτης Τιμών Κατοικιών (HPI)")
    st.caption("Dataset: prc_hpi_q — Τριμηνιαίος δείκτης τιμών κατοικιών (2015=100)")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/prc_hpi_q/default/table",
    )

    col_hpi1, col_hpi2 = st.columns(2)
    with col_hpi1:
        sel_geo_hpi = st.selectbox("Χώρα", list(geo_housing.keys()), key="hpi_geo")
        sel_geo_hpi_code = geo_housing[sel_geo_hpi]
    with col_hpi2:
        hpi_type = st.selectbox(
            "Τύπος δείκτη",
            ["Γενικός δείκτης (prc_hpi_q)", "Ιδιοκτητών-χρηστών (prc_hpi_ooq)"],
            key="hpi_type",
        )

    dataset_hpi = "prc_hpi_q" if "Γενικός" in hpi_type else "prc_hpi_ooq"

    with st.spinner("Φόρτωση από Eurostat…"):
        df_hpi = fetch_eurostat(dataset_hpi, geo=sel_geo_hpi_code, sinceTimePeriod="2015-Q1")

    if df_hpi.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {sel_geo_hpi}.")
    else:
        df_hpi_display = (
            df_hpi[["time", "value"]].rename(columns={"value": "Δείκτης"})
            .sort_values("time").reset_index(drop=True)
        )

        latest_hpi = df_hpi_display.iloc[-1]["Δείκτης"]
        prev_hpi = df_hpi_display.iloc[-2]["Δείκτης"] if len(df_hpi_display) > 1 else latest_hpi
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταίος δείκτης", f"{latest_hpi:.1f}", f"{latest_hpi - prev_hpi:+.1f}", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_hpi_display['Δείκτης'].mean():.1f}")
        c3.metric("Μέγιστος", f"{df_hpi_display['Δείκτης'].max():.1f}")

        st.divider()

        chart_style_hpi = st.radio(
            "Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
            horizontal=True, key="hpi_chart_style"
        )
        title_hpi = f"Δείκτης τιμών κατοικιών — {sel_geo_hpi} ({hpi_type})"
        if chart_style_hpi == "Γραμμή":
            fig_hpi = px.line(df_hpi_display, x="time", y="Δείκτης", title=title_hpi, markers=True)
        elif chart_style_hpi == "Ράβδοι":
            fig_hpi = px.bar(df_hpi_display, x="time", y="Δείκτης", title=title_hpi)
        else:
            fig_hpi = px.area(df_hpi_display, x="time", y="Δείκτης", title=title_hpi)

        fig_hpi.update_layout(xaxis_title="Τρίμηνο", yaxis_title="Δείκτης (2015=100)", hovermode="x unified")
        st.plotly_chart(fig_hpi, use_container_width=True)

        with st.expander("Πίνακας δεδομένων", expanded=False):
            st.dataframe(df_hpi_display, use_container_width=True)
            st.download_button(
                "⬇️ Λήψη CSV",
                df_hpi_display.to_csv(index=False).encode("utf-8"),
                file_name=f"housing_hpi_{sel_geo_hpi_code}.csv", mime="text/csv",
            )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_hpi"):
        fetch_eurostat.clear()
        st.rerun()

    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών — Δείκτης τιμών κατοικιών")

    compare_hpi = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_housing.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="hpi_compare",
    )

    if not compare_hpi:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames_hpi = []
        for label in compare_hpi:
            code = geo_housing[label]
            df_c = fetch_eurostat(dataset_hpi, geo=code, sinceTimePeriod="2015-Q1")
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Δείκτης"})
                df_c["Χώρα"] = label
                frames_hpi.append(df_c)

        if not frames_hpi:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_hpi_all = pd.concat(frames_hpi, ignore_index=True).sort_values("time")

            cmp_chart_hpi = st.radio(
                "Τύπος γραφήματος (σύγκριση)", ["Γραμμή", "Ράβδοι", "Περιοχή"],
                horizontal=True, key="hpi_cmp_chart"
            )
            if cmp_chart_hpi == "Γραμμή":
                fig_hpi_cmp = px.line(df_hpi_all, x="time", y="Δείκτης", color="Χώρα", markers=True)
            elif cmp_chart_hpi == "Ράβδοι":
                fig_hpi_cmp = px.bar(df_hpi_all, x="time", y="Δείκτης", color="Χώρα", barmode="group")
            else:
                fig_hpi_cmp = px.area(df_hpi_all, x="time", y="Δείκτης", color="Χώρα")

            fig_hpi_cmp.update_layout(
                xaxis_title="Τρίμηνο", yaxis_title="Δείκτης",
                hovermode="x unified", title="Σύγκριση δεικτών τιμών κατοικιών"
            )
            st.plotly_chart(fig_hpi_cmp, use_container_width=True)

            summary_hpi = (
                df_hpi_all.sort_values("time")
                .groupby("Χώρα")
                .agg(Τελευταίος=("Δείκτης", "last"),
                     Μέσος=("Δείκτης", "mean"),
                     Μέγιστος=("Δείκτης", "max"))
                .round(1)
            )
            st.dataframe(summary_hpi, use_container_width=True)

# ==================== TAB 3: ΔΕΙΚΤΗΣ ΕΝΟΙΚΙΩΝ ====================
with tab_rent:
    st.markdown("### Δείκτης Ενοικίων (HRI)")
    st.caption("Dataset: prc_hri — Μεταβολές ενοικίων (2025=100)")

    st.link_button(
        "🔗 Άνοιγμα dataset στη Eurostat",
        "https://ec.europa.eu/eurostat/databrowser/view/prc_hri/default/table",
    )

    st.info("Ο δείκτης ενοικίων μετρά **μεταβολές τιμών** και δεν αντιπροσωπεύει το απόλυτο ποσό των ενοικίων.")

    col_rent1, col_rent2 = st.columns(2)
    with col_rent1:
        sel_geo_rent = st.selectbox("Χώρα", list(geo_housing.keys()), key="rent_geo")
        sel_geo_rent_code = geo_housing[sel_geo_rent]
    with col_rent2:
        rent_freq = st.selectbox("Συχνότητα", ["Μηνιαία", "Τριμηνιαία"], key="rent_freq")

    with st.spinner("Φόρτωση από Eurostat…"):
        df_rent = fetch_eurostat("prc_hri", geo=sel_geo_rent_code, sinceTimePeriod="2020-01")

    if df_rent.empty:
        st.warning(f"Δεν βρέθηκαν δεδομένα για {sel_geo_rent}.")
    else:
        df_rent_display = (
            df_rent[["time", "value"]].rename(columns={"value": "Δείκτης"})
            .sort_values("time").reset_index(drop=True)
        )

        latest_rent = df_rent_display.iloc[-1]["Δείκτης"]
        prev_rent = df_rent_display.iloc[-2]["Δείκτης"] if len(df_rent_display) > 1 else latest_rent
        c1, c2, c3 = st.columns(3)
        c1.metric("Τελευταίος δείκτης", f"{latest_rent:.1f}", f"{latest_rent - prev_rent:+.1f}", delta_color="inverse")
        c2.metric("Μέσος όρος", f"{df_rent_display['Δείκτης'].mean():.1f}")
        c3.metric("Μέγιστος", f"{df_rent_display['Δείκτης'].max():.1f}")

        st.divider()

        chart_style_rent = st.radio(
            "Τύπος γραφήματος", ["Γραμμή", "Ράβδοι", "Περιοχή"],
            horizontal=True, key="rent_chart_style"
        )
        title_rent = f"Δείκτης ενοικίων — {sel_geo_rent}"
        if chart_style_rent == "Γραμμή":
            fig_rent = px.line(df_rent_display, x="time", y="Δείκτης", title=title_rent, markers=True)
        elif chart_style_rent == "Ράβδοι":
            fig_rent = px.bar(df_rent_display, x="time", y="Δείκτης", title=title_rent)
        else:
            fig_rent = px.area(df_rent_display, x="time", y="Δείκτης", title=title_rent)

        fig_rent.update_layout(xaxis_title="Περίοδος", yaxis_title="Δείκτης (2025=100)", hovermode="x unified")
        st.plotly_chart(fig_rent, use_container_width=True)

        with st.expander("Πίνακας δεδομένων", expanded=False):
            st.dataframe(df_rent_display, use_container_width=True)
            st.download_button(
                "⬇️ Λήψη CSV",
                df_rent_display.to_csv(index=False).encode("utf-8"),
                file_name=f"housing_rent_{sel_geo_rent_code}.csv", mime="text/csv",
            )

    if st.button("🔄 Ανανέωση δεδομένων", key="refresh_rent"):
        fetch_eurostat.clear()
        st.rerun()

    st.divider()
    st.markdown("### 🔍 Συγκρίσεις χωρών — Δείκτης ενοικίων")

    compare_rent = st.multiselect(
        "Επιλέξτε χώρες για σύγκριση",
        list(geo_housing.keys()),
        default=["Ελλάδα", "Μέσος όρος ΕΕ"],
        key="rent_compare",
    )

    if not compare_rent:
        st.info("Επιλέξτε τουλάχιστον μία χώρα για σύγκριση.")
    else:
        frames_rent = []
        for label in compare_rent:
            code = geo_housing[label]
            df_c = fetch_eurostat("prc_hri", geo=code, sinceTimePeriod="2020-01")
            if not df_c.empty:
                df_c = df_c[["time", "value"]].rename(columns={"value": "Δείκτης"})
                df_c["Χώρα"] = label
                frames_rent.append(df_c)

        if not frames_rent:
            st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        else:
            df_rent_all = pd.concat(frames_rent, ignore_index=True).sort_values("time")
            fig_rent_cmp = px.line(
                df_rent_all, x="time", y="Δείκτης", color="Χώρα", markers=True,
                title="Σύγκριση δεικτών ενοικίων"
            )
            fig_rent_cmp.update_layout(xaxis_title="Περίοδος", yaxis_title="Δείκτης", hovermode="x unified")
            st.plotly_chart(fig_rent_cmp, use_container_width=True)

# ==================== TAB 4: ΣΥΜΠΛΗΡΩΜΑΤΙΚΑ ====================
with tab_extra:
    st.markdown("### Συμπληρωματικές πηγές")
    st.caption("HICP κατηγορία στέγασης & σχετικοί δείκτες")

    st.markdown("""
    **Διαθέσιμα σύνολα δεδομένων Eurostat για κόστος στέγασης:**

    | Κωδικός | Περιγραφή |
    |---|---|
    | `ilc_lvho07a` | Ποσοστό υπερβολικής επιβάρυνσης κόστους στέγασης |
    | `ilc_lvho07b` | Επιβάρυνση κατά εισοδηματικό πεμπτημόριο |
    | `ilc_lvho07c` | Επιβάρυνση κατά καθεστώς ιδιοκτησίας |
    | `prc_hpi_q` | Δείκτης τιμών κατοικιών (τριμηνιαίος) |
    | `prc_hpi_ooq` | Δείκτης τιμών κατοικιών ιδιοκτητών-χρηστών |
    | `prc_hri` | Δείκτης ενοικίων |

    **Σημείωση:** Ο δείκτης ενοικίων (HRI) βασίζεται σε εθελοντική υποβολή στοιχείων από τα κράτη μέλη και δεν καλύπτει όλες τις χώρες της ΕΕ.
    """)

    st.markdown("#### HICP — Κατηγορία στέγασης (έμμεση αναφορά)")
    st.caption("Το HICP περιλαμβάνει την κατηγορία «Στέγαση, ύδρευση, ηλεκτρισμός, φυσικό αέριο» και «Πραγματικά ενοίκια»")

    st.link_button(
        "🔗 HICP — Μηνιαία δεδομένα (prc_hicp_minr)",
        "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table",
    )

    st.link_button(
        "🔗 Eurostat — Θεματική ενότητα Στέγαση",
        "https://ec.europa.eu/eurostat/web/housing",
    )
