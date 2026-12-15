# ==================== TAB 5: ΚΟΣΤΟΣ ΣΤΕΓΑΣΗΣ ====================
tab_housing = st.tabs(["🏠 Κόστος Στέγασης"])[0]  # Προσθήκη στο υπάρχον st.tabs

with tab_housing:
    st.subheader("Κόστος Στέγασης")
    st.caption("Δεδομένα από Eurostat — Επιβάρυνση στέγασης, τιμές κατοικιών, ενοίκια")

    housing_tab_overburden, housing_tab_hpi, housing_tab_rent, housing_tab_extra = st.tabs([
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

    # ---------- Tab 5.1: Επιβάρυνση κόστους στέγασης ----------
    with housing_tab_overburden:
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
                df_ob = fetch_eurostat(
                    "ilc_lvho07a", geo=sel_geo_ob_code,
                    sinceTimePeriod="2015",
                )
            elif ob_breakdown == "Κατά εισοδηματικό πεμπτημόριο":
                df_ob = fetch_eurostat(
                    "ilc_lvho07b", geo=sel_geo_ob_code,
                    sinceTimePeriod="2015",
                )
            else:
                df_ob = fetch_eurostat(
                    "ilc_lvho07c", geo=sel_geo_ob_code,
                    sinceTimePeriod="2015",
                )

        if df_ob.empty:
            st.warning(f"Δεν βρέθηκαν δεδομένα για {sel_geo_ob}.")
        else:
            df_ob_display = (
                df_ob[["time", "value"]].rename(columns={"value": "Ποσοστό (%)"})
                .sort_values("time").reset_index(drop=True)
            )
            years_ob = df_ob_display["time"].astype(int)

            latest_ob = df_ob_display.iloc[-1]["Ποσοστό (%)"]
            prev_ob = df_ob_display.iloc[-2]["Ποσοστό (%)"] if len(df_ob_display) > 1 else latest_ob
            c1, c2, c3 = st.columns(3)
            c1.metric("Τελευταίο ποσοστό", f"{latest_ob:.1f}%", f"{latest_ob - prev_ob:+.1f} π.μ.", delta_color="inverse")
            c2.metric("Μέσος όρος", f"{df_ob_display['Ποσοστό (%)'].mean():.1f}%")
            c3.metric("Μέγιστο", f"{df_ob_display['Ποσοστό (%)'].max():.1f}%")

            year_range_ob = st.slider("Εύρος ετών", int(years_ob.min()), int(years_ob.max()),
                                      (int(years_ob.min()), int(years_ob.max())), key="ob_years")
            df_ob_filtered = df_ob_display[years_ob.between(year_range_ob[0], year_range_ob[1])].reset_index(drop=True)

            fig_ob = px.line(
                df_ob_filtered, x="time", y="Ποσοστό (%)",
                title=f"Επιβάρυνση κόστους στέγασης — {sel_geo_ob} ({ob_breakdown})",
                markers=True,
            )
            fig_ob.update_layout(xaxis_title="Έτος", yaxis_title="Ποσοστό (%)", hovermode="x unified")
            st.plotly_chart(fig_ob, use_container_width=True)

            with st.expander("Πίνακας δεδομένων"):
                st.dataframe(df_ob_filtered, use_container_width=True)

        if st.button("🔄 Ανανέωση", key="refresh_ob"):
            fetch_eurostat.clear()
            st.rerun()

        st.divider()
        st.markdown("#### Σύγκριση χωρών — Επιβάρυνση κόστους στέγασης")

        compare_ob = st.multiselect(
            "Επιλέξτε χώρες",
            list(geo_housing.keys()),
            default=["Ελλάδα", "Μέσος όρος ΕΕ"],
            key="ob_compare",
        )
        if compare_ob:
            frames_ob = []
            for label in compare_ob:
                code = geo_housing[label]
                df_c = fetch_eurostat("ilc_lvho07a", geo=code, sinceTimePeriod="2015")
                if not df_c.empty:
                    df_c = df_c[["time", "value"]].rename(columns={"value": "Ποσοστό (%)"})
                    df_c["Χώρα"] = label
                    frames_ob.append(df_c)
            if frames_ob:
                df_ob_all = pd.concat(frames_ob, ignore_index=True).sort_values("time")
                fig_ob_cmp = px.line(
                    df_ob_all, x="time", y="Ποσοστό (%)", color="Χώρα", markers=True,
                    title="Σύγκριση επιβάρυνσης κόστους στέγασης",
                )
                fig_ob_cmp.update_layout(xaxis_title="Έτος", yaxis_title="Ποσοστό (%)", hovermode="x unified")
                st.plotly_chart(fig_ob_cmp, use_container_width=True)

    # ---------- Tab 5.2: Δείκτης τιμών κατοικιών ----------
    with housing_tab_hpi:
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
            df_hpi = fetch_eurostat(
                dataset_hpi, geo=sel_geo_hpi_code,
                sinceTimePeriod="2015-Q1",
            )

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

            fig_hpi = px.line(
                df_hpi_display, x="time", y="Δείκτης",
                title=f"Δείκτης τιμών κατοικιών — {sel_geo_hpi} ({hpi_type})",
                markers=True,
            )
            fig_hpi.update_layout(xaxis_title="Τρίμηνο", yaxis_title="Δείκτης (2015=100)", hovermode="x unified")
            st.plotly_chart(fig_hpi, use_container_width=True)

            with st.expander("Πίνακας δεδομένων"):
                st.dataframe(df_hpi_display, use_container_width=True)

        if st.button("🔄 Ανανέωση", key="refresh_hpi"):
            fetch_eurostat.clear()
            st.rerun()

        st.divider()
        st.markdown("#### Σύγκριση χωρών — Δείκτης τιμών κατοικιών")

        compare_hpi = st.multiselect(
            "Επιλέξτε χώρες",
            list(geo_housing.keys()),
            default=["Ελλάδα", "Μέσος όρος ΕΕ"],
            key="hpi_compare",
        )
        if compare_hpi:
            frames_hpi = []
            for label in compare_hpi:
                code = geo_housing[label]
                df_c = fetch_eurostat(dataset_hpi, geo=code, sinceTimePeriod="2015-Q1")
                if not df_c.empty:
                    df_c = df_c[["time", "value"]].rename(columns={"value": "Δείκτης"})
                    df_c["Χώρα"] = label
                    frames_hpi.append(df_c)
            if frames_hpi:
                df_hpi_all = pd.concat(frames_hpi, ignore_index=True).sort_values("time")
                fig_hpi_cmp = px.line(
                    df_hpi_all, x="time", y="Δείκτης", color="Χώρα", markers=True,
                    title="Σύγκριση δεικτών τιμών κατοικιών",
                )
                fig_hpi_cmp.update_layout(xaxis_title="Τρίμηνο", yaxis_title="Δείκτης", hovermode="x unified")
                st.plotly_chart(fig_hpi_cmp, use_container_width=True)

    # ---------- Tab 5.3: Δείκτης ενοικίων ----------
    with housing_tab_rent:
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
            df_rent = fetch_eurostat(
                "prc_hri", geo=sel_geo_rent_code,
                sinceTimePeriod="2020-01",
            )

        if df_rent.empty:
            st.warning(f"Δεν βρέθηκαν δεδομένα για {sel_geo_rent}.")
        else:
            df_rent_display = (
                df_rent[["time", "value"]].rename(columns={"value": "Δείκτης"})
                .sort_values("time").reset_index(drop=True)
            )
            fig_rent = px.line(
                df_rent_display, x="time", y="Δείκτης",
                title=f"Δείκτης ενοικίων — {sel_geo_rent}",
                markers=True,
            )
            fig_rent.update_layout(xaxis_title="Περίοδος", yaxis_title="Δείκτης (2025=100)", hovermode="x unified")
            st.plotly_chart(fig_rent, use_container_width=True)

            with st.expander("Πίνακας δεδομένων"):
                st.dataframe(df_rent_display, use_container_width=True)

        if st.button("🔄 Ανανέωση", key="refresh_rent"):
            fetch_eurostat.clear()
            st.rerun()

    # ---------- Tab 5.4: Συμπληρωματικά ----------
    with housing_tab_extra:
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

        **Σημείωση:** Ο δείκτης ενοικίων (HRI) βασίζεται σε εθελοντική υποβολή στοιχείων από τα κράτη μέλη και δεν καλύπτει όλες τις χώρες της ΕΕ[citation:3].
        """)

        st.markdown("#### HICP — Κατηγορία στέγασης (έμμεση αναφορά)")
        st.caption("Το HICP περιλαμβάνει την κατηγορία «Στέγαση, ύδρευση, ηλεκτρισμός, φυσικό αέριο» και «Πραγματικά ενοίκια»")

        st.link_button(
            "🔗 HICP — Μηνιαία δεδομένα (prc_hicp_minr)",
            "https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table",
        )
