import streamlit as st
import pandas as pd
import plotly.express as px
from utils import fetch_eurostat

st.title("👷 Απασχόληση & Μισθοί στην Ελλάδα")
st.caption("Δεδομένα από τη Eurostat: απασχόληση ανά κλάδο, μέσος μισθός, κόστος εργασίας")

SINCE = "2010"

GEO_OPTIONS = {
    "Ελλάδα": "EL", "Γερμανία": "DE", "Γαλλία": "FR",
    "Ιταλία": "IT", "Ισπανία": "ES", "Πορτογαλία": "PT",
    "Μέσος όρος ΕΕ": "EU27_2020",
}

# Ξεχωριστό mapping κλάδων ανά dataset (οι κωδικοί διαφέρουν).
# ΕΛΕΓΞΕ τους στο Eurostat databrowser: αν ένας κωδικός δεν υπάρχει, θα βγει προειδοποίηση.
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
    """Επιστρέφει DataFrame [time, value] με ΜΙΑ τιμή ανά έτος, ή None."""
    df = load(dataset, sinceTimePeriod=SINCE, **filters)
    if df is None or df.empty:
        st.warning("Δεν βρέθηκαν δεδομένα για αυτόν τον συνδυασμό.")
        return None
    df = df[["time", "value"]].dropna().sort_values("time")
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


def to_index(df_all: pd.DataFrame) -> pd.DataFrame:
    """Δείκτης = 100 στο πρώτο έτος που έχουν όλες οι επιλεγμένες χώρες."""
    base_year = df_all.groupby("Χώρα")["time"].min().max()
    out = []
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
        kind = st.radio("Γράφημα", ["Γραμμή", "Ράβδοι"], horizontal=True, key=f"{prefix}_chart")

    suffix = f" / {nace_label}" if nace_label else ""
    with st.spinner("Φόρτωση…"):
        df = get_series(dataset, geo=GEO_OPTIONS[geo_label], **fixed, **extra)
    if df is not None:
        draw(df, kind, f"{y_label} — {geo_label}{suffix}", y_label, fmt)

    # ---------- Σύγκριση χωρών ----------
    st.divider()
    st.markdown("### 🔍 Σύγκριση χωρών" + (" (ίδιος κλάδος)" if nace_map else ""))
    chosen = st.multiselect("Χώρες", list(GEO_OPTIONS),
                            default=["Ελλάδα", "Μέσος όρος ΕΕ"], key=f"{prefix}_cmp")
    mode = "Απόλυτες τιμές"
    if allow_index:
        mode = st.radio("Εμφάνιση", ["Απόλυτες τιμές", "Δείκτης (έτος βάσης = 100)"],
                        horizontal=True, key=f"{prefix}_mode")
    if not chosen:
        return

    frames = []
    for label in chosen:
        d = load(dataset, sinceTimePeriod=SINCE, geo=GEO_OPTIONS[label], **fixed, **extra)
        if d is None or d.empty:
            continue
        d = d[["time", "value"]].dropna().copy()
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


tab_emp, tab_salary, tab_cost = st.tabs(
    [
    "💰 Μέσος μισθός (nama_10_fte)",
    "📈 Κόστος εργασίας (lc_lci_r2_a)",
    "📊 Απασχόληση ανά κλάδο (lfsa_eisn2)",
])

# ==================== TAB 1: ΑΠΑΣΧΟΛΗΣΗ ====================
with tab_emp:
    st.subheader("Απασχολούμενοι ανά Οικονομικό Κλάδο")
    st.caption("Πόσα άτομα (σε χιλιάδες) εργάζονται σε κάθε τομέα. "
               "Στη σύγκριση χωρών προτίμησε τον δείκτη, γιατί οι απόλυτοι αριθμοί "
               "διαφέρουν κατά τάξεις μεγέθους.")

    st.link_button("Dataset_apasxoloumenoi","https://ec.europa.eu/eurostat/databrowser/product/page/lfsa_eisn2")
    render_tab(
        "emp", "lfsa_eisn2",
        fixed=dict(unit="THS_PER", age="Y15-74", sex="T"),
        y_label="Χιλιάδες άτομα", fmt="%{y:.0f}",
        nace_map=NACE_EMP, allow_index=True,
    )

# ==================== TAB 2: ΜΕΣΟΣ ΜΙΣΘΟΣ ====================
with tab_salary:
    st.subheader("Μέσος Ετήσιος Μισθός (Πλήρους Απασχόλησης)")
    st.caption("Μέσο ετήσιο εισόδημα ανά εργαζόμενο σε ονομαστικά ευρώ. "
               "Τα ονομαστικά ευρώ δεν αντανακλούν διαφορές τιμών μεταξύ χωρών· "
               "για συγκρίσεις αγοραστικής δύναμης χρειάζονται PPS ή πραγματικοί μισθοί.")
    render_tab(
        "sal", "nama_10_fte",
        fixed=dict(unit="EUR"),   # πιθανώς χρειάζεται και na_item, έλεγξε στο databrowser
        y_label="Ευρώ", fmt="€%{y:,.0f}",
        allow_index=True,
    )

# ==================== TAB 3: ΚΟΣΤΟΣ ΕΡΓΑΣΙΑΣ ====================
with tab_cost:
    st.subheader("Ετήσια Μεταβολή Κόστους Εργασίας")
    st.caption("Ποσοστιαία μεταβολή του ωριαίου κόστους εργασίας σε σχέση με την "
               "προηγούμενη χρονιά. Θετικό = ακριβότερη εργασία.")
    render_tab(
        "cost", "lc_lci_r2_a",
        fixed=dict(unit="PCH_PRE", lcstruct="D1_D4_MD5"),  # συνολικό κόστος εργασίας
        y_label="% μεταβολή", fmt="%{y:.1f}%",
        nace_map=NACE_COST,
    )
