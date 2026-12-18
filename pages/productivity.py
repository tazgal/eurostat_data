import streamlit as st

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

# Περιφέρειες NUTS2 Ελλάδας
NUTS2_GR = {
    "Αττική": "EL30",
    "Κεντρική Μακεδονία": "EL52",
    "Θεσσαλία": "EL61",
    "Κρήτη": "EL43",
    "Ανατολική Μακεδονία-Θράκη": "EL51",
    "Δυτική Ελλάδα": "EL63",
    "Στερεά Ελλάδα": "EL64",
    "Πελοπόννησος": "EL65",
    "Ήπειρος": "EL54",
    "Δυτική Μακεδονία": "EL53",
    "Ιόνια Νησιά": "EL62",
    "Βόρειο Αιγαίο": "EL41",
    "Νότιο Αιγαίο": "EL42",
}

# Κλάδοι NACE για παραγωγικότητα
NACE_PROD = {
    "Σύνολο οικονομίας": "TOTAL",
    "Γεωργία, δασοκομία, αλιεία (A)": "A",
    "Βιομηχανία (B-E)": "B-E",
    "Κατασκευές (F)": "F",
    "Εμπόριο, μεταφορές, φιλοξενία (G-I)": "G-I",
    "Πληροφόρηση & επικοινωνία (J)": "J",
    "Χρηματοοικονομικά & ασφάλειες (K)": "K",
    "Δημόσια διοίκηση, εκπαίδευση, υγεία (O-Q)": "O-Q",
}


@st.cache_data(ttl=86400, show_spinner=False)
def load_prod(dataset: str, **filters) -> pd.DataFrame:
    """Cached φόρτωση δεδομένων παραγωγικότητας."""
    return fetch_eurostat(dataset, **filters)


def get_prod_series(dataset: str, **filters):
    """Επιστρέφει DataFrame (time, value) με μία τιμή ανά έτος."""
    df = load_prod(dataset, sinceTimePeriod=SINCE, **filters)
    if df is None or df.empty:
        return None
    df = df.loc[:, ("time", "value")].dropna().sort_values("time")
    if df["time"].duplicated().any():
        return None
    return df.reset_index(drop=True)


tab_prod = st.tabs(("📈 Παραγωγικότητα Εργασίας",))[0]

with tab_prod:
    st.subheader("Παραγωγικότητα Εργασίας")
    st.caption(
        "Η παραγωγικότητα εργασίας μετρά την παραγόμενη αξία ανά μονάδα εργασίας. "
        "Η μέτρηση ανά ώρα εργασίας είναι ακριβέστερη από την ανά άτομο, "
        "καθώς εξουδετερώνει τις διαφορές μερικής απασχόλησης και υπερωριών."
    )

    # ---------- Επιλογή διάστασης ----------
    prod_dim = st.radio(
        "Επίπεδο ανάλυσης",
        ("Σύγκριση χωρών (PPS)", "Σύνολο οικονομίας", "Ανά κλάδο", "Ανά περιφέρεια (NUTS2)"),
        horizontal=True,
        key="prod_dim",
    )

    # ========== 1. ΣΥΓΚΡΙΣΗ ΧΩΡΩΝ (tesem160) ==========
    if prod_dim == "Σύγκριση χωρών (PPS)":
        st.markdown("### 🌍 Σύγκριση χωρών — Παραγωγικότητα ανά ώρα (ΕΕ27 = 100, PPS)")
        st.caption(
            "Δεδομένα σε Μονάδες Αγοραστικής Δύναμης (PPS). Τιμή > 100 σημαίνει "
            "ότι η χώρα έχει υψηλότερη παραγωγικότητα από τον μέσο όρο της ΕΕ. "
            "Το PPS εξαλείφει τις διαφορές τιμών μεταξύ χωρών."
        )

        st.link_button(
            "🔗 Dataset: tesem160",
            "https://ec.europa.eu/eurostat/databrowser/view/tesem160/default/table",
        )

        # Επιλογή δείκτη
        prod_indicator = st.selectbox(
            "Δείκτης",
            ("Ανά ώρα εργασίας", "Ανά απασχολούμενο"),
            key="tesem_ind",
        )
        ind_code = "RLPR_HW" if "ώρα" in prod_indicator else "RLPR_PER"

        # Επιλογή χωρών
        chosen_countries = st.multiselect(
            "Χώρες",
            list(GEO_OPTIONS.keys()),
            default=("Ελλάδα", "Γερμανία", "Γαλλία", "Ιταλία", "Μέσος όρος ΕΕ"),
            key="tesem_countries",
        )

        if chosen_countries:
            frames = []
            for label in chosen_countries:
                d = load_prod(
                    "tesem160",
                    geo=GEO_OPTIONS[label],
                    na_item=ind_code,
                    unit="PC_EU27_2020_PS",
                )
                if d is None or d.empty:
                    continue
                d = d.loc[:, ("time", "value")].dropna().copy()
                if d["time"].duplicated().any():
                    continue
                d["Χώρα"] = label
                frames.append(d)

            if frames:
                df_cmp = pd.concat(frames, ignore_index=True).sort_values("time")
                fig = px.line(
                    df_cmp, x="time", y="value", color="Χώρα",
                    markers=True,
                    title=f"Παραγωγικότητα {prod_indicator} — ΕΕ27 = 100 (PPS)",
                    labels={"value": "Δείκτης (ΕΕ27=100)", "time": "Έτος"},
                )
                fig.add_hline(y=100, line_dash="dash", line_color="gray", opacity=0.5)
                fig.update_layout(hovermode="x unified")
                st.plotly_chart(fig, use_container_width=True)

                with st.expander("Πίνακας δεδομένων", expanded=False):
                    st.dataframe(df_cmp, use_container_width=True)
            else:
                st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")

    # ========== 2. ΣΥΝΟΛΟ ΟΙΚΟΝΟΜΙΑΣ (nama_10_lp_ulc) ==========
    elif prod_dim == "Σύνολο οικονομίας":
        st.markdown("### 📊 Σύνολο οικονομίας — Πραγματική παραγωγικότητα")
        st.caption(
            "Πραγματική παραγωγικότητα ανά άτομο (RLPR_PER) και ανά ώρα (RLPR_HW). "
            "Οι τιμές είναι δείκτες ή ποσοστιαίες μεταβολές."
        )

        st.link_button(
            "🔗 Dataset: nama_10_lp_ulc",
            "https://ec.europa.eu/eurostat/databrowser/view/nama_10_lp_ulc/default/table",
        )

        col1, col2 = st.columns(2)
        with col1:
            geo_sel = st.selectbox("Χώρα", list(GEO_OPTIONS), key="lp_geo")
        with col2:
            lp_ind = st.selectbox(
                "Δείκτης",
                ("Πραγματική ανά ώρα (RLPR_HW)", "Πραγματική ανά άτομο (RLPR_PER)"),
                key="lp_ind",
            )
        ind_code = "RLPR_HW" if "ώρα" in lp_ind else "RLPR_PER"

        df_lp = get_prod_series(
            "nama_10_lp_ulc",
            geo=GEO_OPTIONS[geo_sel],
            na_item=ind_code,
            unit="I20",
        )
        if df_lp is not None:
            fig = px.line(
                df_lp, x="time", y="value", markers=True,
                title=f"{lp_ind} — {geo_sel} (2020 = 100)",
                labels={"value": "Δείκτης (2020=100)", "time": "Έτος"},
            )
            fig.update_layout(hovermode="x unified")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Δεν βρέθηκαν δεδομένα.")

        # Σύγκριση χωρών
        st.divider()
        st.markdown("### 🔍 Σύγκριση χωρών (ίδιος δείκτης)")
        chosen_cmp = st.multiselect(
            "Χώρες",
            list(GEO_OPTIONS),
            default=("Ελλάδα", "Μέσος όρος ΕΕ"),
            key="lp_cmp",
        )
        if chosen_cmp:
            frames = []
            for label in chosen_cmp:
                d = load_prod(
                    "nama_10_lp_ulc",
                    sinceTimePeriod=SINCE,
                    geo=GEO_OPTIONS[label],
                    na_item=ind_code,
                    unit="I20",
                )
                if d is None or d.empty:
                    continue
                d = d.loc[:, ("time", "value")].dropna().copy()
                if d["time"].duplicated().any():
                    continue
                d["Χώρα"] = label
                frames.append(d)
            if frames:
                df_c = pd.concat(frames, ignore_index=True).sort_values("time")
                fig = px.line(
                    df_c, x="time", y="value", color="Χώρα", markers=True,
                    title=f"{lp_ind} — Σύγκριση χωρών (2020 = 100)",
                    labels={"value": "Δείκτης", "time": "Έτος"},
                )
                fig.update_layout(hovermode="x unified")
                st.plotly_chart(fig, use_container_width=True)

    # ========== 3. ΑΝΑ ΚΛΑΔΟ (nama_10_lp_a21) ==========
    elif prod_dim == "Ανά κλάδο":
        st.markdown("### 🏭 Παραγωγικότητα ανά κλάδο οικονομικής δραστηριότητας")
        st.caption(
            "Πραγματική παραγωγικότητα ανά ώρα εργασίας ανά κλάδο (NACE Rev.2). "
            "Χρησιμοποιεί Ακαθάριστη Προστιθέμενη Αξία (GVA) αντί για ΑΕΠ."
        )

        st.link_button(
            "🔗 Dataset: nama_10_lp_a21",
            "https://ec.europa.eu/eurostat/databrowser/view/nama_10_lp_a21/default/table",
        )

        col1, col2 = st.columns(2)
        with col1:
            geo_nace = st.selectbox("Χώρα", list(GEO_OPTIONS), key="nace_geo")
        with col2:
            nace_sel = st.selectbox("Κλάδος", list(NACE_PROD), key="nace_sel")
        nace_code = NACE_PROD[nace_sel]

        df_nace = get_prod_series(
            "nama_10_lp_a21",
            geo=GEO_OPTIONS[geo_nace],
            nace_r2=nace_code,
            na_item="RLPR_HW",
            unit="I20",
        )
        if df_nace is not None:
            fig = px.line(
                df_nace, x="time", y="value", markers=True,
                title=f"Παραγωγικότητα ανά ώρα — {nace_sel} — {geo_nace} (2020 = 100)",
                labels={"value": "Δείκτης (2020=100)", "time": "Έτος"},
            )
            fig.update_layout(hovermode="x unified")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")

        # Σύγκριση κλάδων εντός χώρας
        st.divider()
        st.markdown("### 🔍 Σύγκριση κλάδων (ίδια χώρα)")
        chosen_nace = st.multiselect(
            "Κλάδοι",
            list(NACE_PROD),
            default=("Σύνολο οικονομίας", "Βιομηχανία (B-E)", "Κατασκευές (F)"),
            key="nace_cmp",
        )
        if chosen_nace:
            frames = []
            for label in chosen_nace:
                d = load_prod(
                    "nama_10_lp_a21",
                    sinceTimePeriod=SINCE,
                    geo=GEO_OPTIONS[geo_nace],
                    nace_r2=NACE_PROD[label],
                    na_item="RLPR_HW",
                    unit="I20",
                )
                if d is None or d.empty:
                    continue
                d = d.loc[:, ("time", "value")].dropna().copy()
                if d["time"].duplicated().any():
                    continue
                d["Κλάδος"] = label
                frames.append(d)
            if frames:
                df_nc = pd.concat(frames, ignore_index=True).sort_values("time")
                fig = px.line(
                    df_nc, x="time", y="value", color="Κλάδος", markers=True,
                    title=f"Σύγκριση κλάδων — {geo_nace} (2020 = 100)",
                    labels={"value": "Δείκτης", "time": "Έτος"},
                )
                fig.update_layout(hovermode="x unified")
                st.plotly_chart(fig, use_container_width=True)

    # ========== 4. ΑΝΑ ΠΕΡΙΦΕΡΕΙΑ (nama_10r_2rlp) ==========
    elif prod_dim == "Ανά περιφέρεια (NUTS2)":
        st.markdown("### 🗺️ Περιφερειακή παραγωγικότητα — Ελλάδα (NUTS2)")
        st.caption(
            "Πραγματική παραγωγικότητα εργασίας ανά περιφέρεια NUTS2. "
            "Οι τιμές είναι δείκτες σε σχέση με τον μέσο όρο της ΕΕ."
        )

        st.link_button(
            "🔗 Dataset: nama_10r_2rlp",
            "https://ec.europa.eu/eurostat/databrowser/view/nama_10r_2rlp/default/table",
        )

        # Επιλογή περιφερειών
        chosen_regions = st.multiselect(
            "Περιφέρειες",
            list(NUTS2_GR.keys()),
            default=("Αττική", "Κεντρική Μακεδονία", "Θεσσαλία", "Κρήτη"),
            key="nuts_regions",
        )

        if chosen_regions:
            frames = []
            for label in chosen_regions:
                d = load_prod(
                    "nama_10r_2rlp",
                    sinceTimePeriod=SINCE,
                    geo=NUTS2_GR[label],
                )
                if d is None or d.empty:
                    continue
                d = d.loc[:, ("time", "value")].dropna().copy()
                if d["time"].duplicated().any():
                    continue
                d["Περιφέρεια"] = label
                frames.append(d)

            if frames:
                df_reg = pd.concat(frames, ignore_index=True).sort_values("time")
                fig = px.line(
                    df_reg, x="time", y="value", color="Περιφέρεια",
                    markers=True,
                    title="Πραγματική παραγωγικότητα εργασίας ανά περιφέρεια",
                    labels={"value": "Δείκτης", "time": "Έτος"},
                )
                fig.update_layout(hovermode="x unified")
                st.plotly_chart(fig, use_container_width=True)

                with st.expander("Πίνακας δεδομένων", expanded=False):
                    st.dataframe(df_reg, use_container_width=True)
            else:
                st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες περιφέρειες.")

        # Σύγκριση Ελλάδα vs ΕΕ
        st.divider()
        st.markdown("### 🇬🇷 Ελλάδα vs Μέσος όρος ΕΕ")
        df_gr = load_prod("nama_10r_2rlp", sinceTimePeriod=SINCE, geo="EL")
        df_eu = load_prod("nama_10r_2rlp", sinceTimePeriod=SINCE, geo="EU27_2020")
        if df_gr is not None and not df_gr.empty:
            df_gr = df_gr.loc[:, ("time", "value")].dropna().copy()
            df_gr["Οντότητα"] = "Ελλάδα"
            frames2 = [df_gr]
            if df_eu is not None and not df_eu.empty:
                df_eu = df_eu.loc[:, ("time", "value")].dropna().copy()
                df_eu["Οντότητα"] = "ΕΕ27"
                frames2.append(df_eu)
            df_cmp2 = pd.concat(frames2, ignore_index=True).sort_values("time")
            fig2 = px.line(
                df_cmp2, x="time", y="value", color="Οντότητα", markers=True,
                title="Πραγματική παραγωγικότητα — Ελλάδα vs ΕΕ27",
                labels={"value": "Δείκτης", "time": "Έτος"},
            )
            fig2.update_layout(hovermode="x unified")
            st.plotly_chart(fig2, use_container_width=True)
