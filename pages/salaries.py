import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("👷 Απασχόληση & Μισθοί στην Ελλάδα")
st.caption("Δεδομένα από τη Eurostat: απασχόληση ανά κλάδο, μέσος μισθός, κόστος εργασίας, πραγματικοί μισθοί")

SINCE = "2010"

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

NACE_EMP = {
    "Σύνολο οικονομίας": "TOTAL",
    "Γεωργία, δασοκομία, αλιεία (A)": "A",
    "Βιομηχανία (B-E)": "B-E",
    "Κατασκευές (F)": "F",
    "Εμπόριο, μεταφορές, φιλοξενία (G-I)": "G-I",
    "Πληροφόρηση & επικοινωνία (J)": "J",
    "Χρηματοοικονομικά & ασφάλειες (K)": "K",
    "Δημόσια διοίκηση, εκπαίδευση, υγεία (O-Q)": "O-Q",
}
NACE_COST = {
    "Σύνολο οικονομίας (εκτός O)": "B-S_X_O",
    "Βιομηχανία (B-E)": "B-E",
    "Κατασκευές (F)": "F",
    "Εμπόριο, μεταφορές, φιλοξενία (G-N)": "G-N",
    "Πληροφόρηση & επικοινωνία (J)": "J",
    "Χρηματοοικονομικά & ασφάλειες (K)": "K",
}


# ==================== ΒΟΗΘΗΤΙΚΕΣ ΣΥΝΑΡΤΗΣΕΙΣ ====================
@st.cache_data(ttl=86400, show_spinner=False)
def load(dataset: str, **filters) -> pd.DataFrame:
    """Cached κλήση στη Eurostat (24 ώρες)."""
    return fetch_eurostat(dataset, **filters)


def get_series(dataset: str, **filters):
    """Επιστρέφει DataFrame (time, value) με ΜΙΑ τιμή ανά έτος, ή None."""
    df = load(dataset, sinceTimePeriod=SINCE, **filters)
    if df is None or df.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")
        return None
    df = df.loc[:, ("time", "value")].dropna().sort_values("time")
    if df["time"].duplicated().any():
        st.error(
            "Το φίλτρο επέστρεψε περισσότερες από μία τιμές ανά έτος· "
            "λείπει κάποια διάσταση του dataset (π.χ. na_item, lcstruct). "
            "Έλεγξε τα φίλτρα στο Eurostat databrowser."
        )
        return None
    return df.reset_index(drop=True)


def draw(df, kind, title, y_label, fmt, color=None, show_text=True):
    """Κοινή συνάρτηση σχεδίασης για γραμμή/ράβδους."""
    if kind == "Γραμμή":
        fig = px.line(df, x="time", y="value", color=color, markers=True, title=title)
        if show_text:
            fig.update_traces(mode="lines+markers+text", texttemplate=fmt,
                              textposition="top center")
    else:
        fig = px.bar(df, x="time", y="value", color=color, title=title,
                     barmode="group" if color else "relative")
        if show_text:
            fig.update_traces(texttemplate=fmt, textposition="outside")
    fig.update_layout(xaxis_title="Έτος", yaxis_title=y_label, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)


def to_index(df_all: pd.DataFrame):
    """Δείκτης = 100 στο πρώτο έτος που έχουν όλες οι επιλεγμένες χώρες."""
    base_year = df_all.groupby("Χώρα")["time"].min().max()
    out = list()
    for _, g in df_all.groupby("Χώρα"):
        base = g.loc[g["time"] == base_year, "value"]
        if base.empty or base.iloc[0] == 0:
            continue
        g = g[g["time"] >= base_year].copy()
        g["value"] = g["value"] / base.iloc[0] * 100
        out.append(g)
    result = pd.concat(out, ignore_index=True) if out else df_all.iloc[0:0]
    return result, base_year


def render_tab(prefix, dataset, fixed, y_label, fmt, nace_map=None, allow_index=False):
    """Μία πλήρης καρτέλα: μεμονωμένο γράφημα + σύγκριση χωρών."""
    st.link_button(
        f"🔗 Dataset: {dataset}",
        f"https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table",
    )

    cols = st.columns(3 if nace_map else 2)
    with cols[0]:
        geo_label = st.selectbox("Χώρα", list(GEO_OPTIONS), key=f"{prefix}_geo")
    extra = {}
    nace_label = None
    if nace_map:
        with cols[1]:
            nace_label = st.selectbox("Κλάδος", list(nace_map), key=f"{prefix}_nace")
            extra["nace_r2"] = nace_map[nace_label]
    with cols[-1]:
        kind = st.radio("Γράφημα", ("Γραμμή", "Ράβδοι"), horizontal=True, key=f"{prefix}_chart")

    suffix = f" / {nace_label}" if nace_label else ""
    with st.spinner("Φόρτωση…"):
        df = get_series(dataset, geo=GEO_OPTIONS[geo_label], **fixed, **extra)
    if df is not None:
        draw(df, kind, f"{y_label} — {geo_label}{suffix}", y_label, fmt)

    # ---------- Σύγκριση χωρών ----------
    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών" + (" (ίδιος κλάδος)" if nace_map else ""))
    chosen = st.multiselect("Χώρες", list(GEO_OPTIONS),
                            default=("Ελλάδα", "Μέσος όρος ΕΕ"), key=f"{prefix}_cmp")
    mode = "Απόλυτες τιμές"
    if allow_index:
        mode = st.radio("Εμφάνιση", ("Απόλυτες τιμές", "Δείκτης (έτος βάσης = 100)"),
                        horizontal=True, key=f"{prefix}_mode")
    if not chosen:
        return

    frames = list()
    for label in chosen:
        d = load(dataset, sinceTimePeriod=SINCE, geo=GEO_OPTIONS[label], **fixed, **extra)
        if d is None or d.empty:
            continue
        d = d.loc[:, ("time", "value")].dropna().copy()
        if d["time"].duplicated().any():
            st.error(f"{label}: πολλαπλές τιμές ανά έτος — έλεγξε τα φίλτρα.")
            continue
        d["Χώρα"] = label
        frames.append(d)
    if not frames:
        st.warning("Δεν βρέθηκαν δεδομένα για τις επιλεγμένες χώρες.")
        return

    df_all = pd.concat(frames, ignore_index=True).sort_values("time")
    if mode.startswith("Δείκτης"):
        df_all, base_year = to_index(df_all)
        draw(df_all, "Γραμμή", f"{y_label} — δείκτης ({base_year} = 100){suffix}",
             f"Δείκτης ({base_year} = 100)", "%{y:.0f}", color="Χώρα", show_text=False)
    else:
        draw(df_all, "Γραμμή", f"{y_label} — Σύγκριση{suffix}", y_label, fmt,
             color="Χώρα", show_text=False)


# ==================== ΚΑΡΤΕΛΕΣ (TABS) ====================
tab_salary, tab_real, tab_cost, tab_emp = st.tabs(
    (
        "💰 Μέσος μισθός (nama_10_fte)",
        "💶 Πραγματικοί Μισθοί",
        "📈 Κόστος εργασίας (lc_lci_r2_a)",
        "📊 Απασχόληση ανά κλάδο (lfsa_eisn2)",
    )
)

with tab_salary:
    st.subheader("Μέσος Ετήσιος Μισθός (Πλήρους Απασχόλησης)")
    st.caption("Μέσο ετήσιο εισόδημα ανά εργαζόμενο σε ονομαστικά ευρώ. "
               "Τα ονομαστικά ευρώ δεν αντανακλούν διαφορές τιμών μεταξύ χωρών· "
               "για συγκρίσεις αγοραστικής δύναμης χρειάζονται PPS ή πραγματικοί μισθοί.")
    render_tab(
        "sal", "nama_10_fte",
        fixed=dict(unit="EUR"),
        y_label="Ευρώ", fmt="€%{y:,.0f}",
        allow_index=True,
    )

with tab_real:
    st.subheader("Πραγματικοί Μισθοί (Προσαρμοσμένοι στον Πληθωρισμό)")
    st.caption(
        "Ο πραγματικός μισθός δείχνει την αγοραστική δύναμη του μισθού. "
        "Υπολογίζεται διαιρώντας τον ονομαστικό μισθό με τον δείκτη τιμών καταναλωτή (ΕνΔΤΚ). "
        "Αν ο πραγματικός μισθός αυξάνεται, ο εργαζόμενος μπορεί να αγοράσει περισσότερα αγαθά/υπηρεσίες."
    )

    sel_geo_real = st.selectbox("Χώρα", list(GEO_OPTIONS.keys()), key="real_geo")
    code_geo_real = GEO_OPTIONS[sel_geo_real]

    base_year_real = st.selectbox(
        "Έτος βάσης (για δείκτη = 100)",
        list(range(2015, 2025)),
        index=5,
        key="real_base",
    )

    with st.spinner("Φόρτωση δεδομένων μισθών & πληθωρισμού…"):
        # 1. Ονομαστικός μισθός (σε EUR) — χωρίς sinceTimePeriod για σιγουριά
        df_nom = load("nama_10_fte", geo=code_geo_real, unit="EUR")
        # 2. ΕνΔΤΚ (ετήσιος ρυθμός μεταβολής) — RCH_A_AVG είναι ο ρυθμός πληθωρισμού
        df_hicp = load(
            "prc_hicp_ainr", geo=code_geo_real,
            coicop18="TOTAL", unit="RCH_A_AVG",
        )

    if df_nom is None or df_nom.empty or df_hicp is None or df_hicp.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για μισθούς ή πληθωρισμό. Ελέγξτε τα datasets ή τις παραμέτρους.")
        st.stop()

    # Καθαρισμός & συγχώνευση
    nom = df_nom[["time", "value"]].rename(columns={"value": "Ονομαστικός Μισθός"}).copy()
    hicp = df_hicp[["time", "value"]].rename(columns={"value": "Πληθωρισμός (%)"}).copy()
    
    # Μετατροπή του ποσοστού πληθωρισμού σε «δείκτη» για αναγωγή
    # Αν ο πληθωρισμός είναι π.χ. 2.5%, ο δείκτης γίνεται 102.5 (αν το έτος βάσης είναι 100)
    # Απλούστερη προσέγγιση: Υπολογισμός σωρευτικού δείκτη τιμών από τα ποσοστά
    hicp = hicp.sort_values("time")
    hicp["Δείκτης Τιμών"] = (1 + hicp["Πληθωρισμός (%)"] / 100).cumprod() * 100
    
    df_real = nom.merge(hicp[["time", "Δείκτης Τιμών"]], on="time", how="inner").sort_values("time")

    if df_real.empty:
        st.warning("Δεν υπάρχουν κοινά έτη με δεδομένα και για τους δύο δείκτες.")
    else:
        # Υπολογισμός πραγματικού μισθού: (Ονομαστικός / Δείκτης Τιμών) * 100
        df_real["Πραγματικός Μισθός"] = (df_real["Ονομαστικός Μισθός"] / df_real["Δείκτης Τιμών"]) * 100

        # --- Γράφημα με δύο γραμμές: Ονομαστικός vs Πραγματικός ---
        fig_real = px.line(
            df_real, x="time", y=["Ονομαστικός Μισθός", "Πραγματικός Μισθός"],
            markers=True, title=f"Ονομαστικός vs Πραγματικός Μισθός — {sel_geo_real}",
            labels={"value": "Ευρώ", "variable": "Τύπος"},
        )
        fig_real.update_layout(xaxis_title="Έτος", yaxis_title="Ευρώ", hovermode="x unified")
        st.plotly_chart(fig_real, use_container_width=True)

        # --- Γράφημα δείκτη (βάση = 100 στο επιλεγμένο έτος) ---
        base_row = df_real[df_real["time"] == str(base_year_real)]
        if not base_row.empty:
            base_nom = base_row["Ονομαστικός Μισθός"].iloc[0]
            base_real = base_row["Πραγματικός Μισθός"].iloc[0]

            df_idx = df_real.copy()
            df_idx["Δείκτης Ονομαστικού"] = (df_idx["Ονομαστικός Μισθός"] / base_nom) * 100
            df_idx["Δείκτης Πραγματικού"] = (df_idx["Πραγματικός Μισθός"] / base_real) * 100

            fig_idx = px.line(
                df_idx, x="time", y=["Δείκτης Ονομαστικού", "Δείκτης Πραγματικού"],
                markers=True,
                title=f"Εξέλιξη Μισθών (Δείκτης, {base_year_real} = 100) — {sel_geo_real}",
                labels={"value": "Δείκτης", "variable": "Τύπος"},
            )
            fig_idx.add_hline(y=100, line_dash="dash", line_color="gray", opacity=0.5)
            fig_idx.update_layout(xaxis_title="Έτος", yaxis_title=f"Δείκτης ({base_year_real} = 100)", hovermode="x unified")
            st.plotly_chart(fig_idx, use_container_width=True)
        else:
            st.info(f"Το έτος βάσης {base_year_real} δεν υπάρχει στα διαθέσιμα δεδομένα.")

        # --- Expander με πίνακα και CSV ---
        with st.expander("Πίνακας δεδομένων & λήψη CSV", expanded=False):
            st.dataframe(df_real, use_container_width=True)
            st.download_button(
                "⬇️ Λήψη CSV (πραγματικοί μισθοί)",
                df_real.to_csv(index=False).encode("utf-8"),
                file_name=f"real_wages_{code_geo_real}.csv",
                mime="text/csv",
                key="dl_real_wages",
            )

with tab_cost:
    st.subheader("Δείκτης Κόστους Εργασίας ανά Κλάδο")
    st.caption("Ετήσιος δείκτης κόστους εργασίας (2020 = 100).")
    render_tab(
        "cost", "lc_lci_r2_a",
        fixed=dict(unit="I20", lcstruct="D1_D4_MD5"),
        y_label="Δείκτης (2020 = 100)", fmt="%{y:.1f}",
        nace_map=NACE_COST, allow_index=True,
    )

with tab_emp:
    st.subheader("Απασχόληση ανά Κλάδο Οικονομικής Δραστηριότητας")
    st.caption("Απασχολούμενοι (15–64 ετών) σε χιλιάδες άτομα.")
    render_tab(
        "emp", "lfsa_eisn2",
        fixed=dict(unit="THS_PER", sex="T", age="Y15-64"),
        y_label="Χιλιάδες άτομα", fmt="%{y:,.0f}",
        nace_map=NACE_EMP, allow_index=True,
    )
