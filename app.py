# app.py
import streamlit as st
import requests
import pandas as pd
import json

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


@st.cache_data(ttl=3600) 
def fetch_eurostat(dataset: str, **params) -> pd.DataFrame:
    """
    Καλεί το Eurostat API και επιστρέφει DataFrame.
    Αποκωδικοποιεί το JSON-stat 2.0 σε πίνακα με στήλες διαστάσεων + value.
    """
    url = f"{EUROSTAT_BASE}/{dataset}"
    # Ζητάμε ρητά JSON (default είναι JSON-stat)
    params.setdefault("format", "JSON")
    params.setdefault("lang", "EN")

    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    js = resp.json()

    # Αν δεν υπάρχουν values, επιστρέφουμε κενό DataFrame
    if "value" not in js or not js["value"]:
        return pd.DataFrame()

    # --- Αποκωδικοποίηση JSON-stat ---
    dims = js["id"]                # π.χ. ["freq", "unit", "tax", "geo", "time"]
    sizes = js["size"]             # π.χ. [1, 1, 1, 30, 10]
    categories = []                # λίστα με τις κατηγορίες κάθε διάστασης, σε σωστή σειρά

    for dim in dims:
        cat_index = js["dimension"][dim]["category"]["index"]
        if isinstance(cat_index, dict):
            # Το index είναι dict {code: position}, το ταξινομούμε κατά position
            ordered = sorted(cat_index.items(), key=lambda x: x[1])
            categories.append([code for code, _ in ordered])
        else:
            # Είναι λίστα (σπάνιο αλλά συμβαίνει)
            categories.append(cat_index)

    # Strides για row-major αποκωδικοποίηση
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    rows = []
    for flat_idx_str, value in js["value"].items():
        flat = int(flat_idx_str)
        row = {}
        for i, dim in enumerate(dims):
            pos = (flat // strides[i]) % sizes[i]
            row[dim] = categories[i][pos]
        row["value"] = value
        rows.append(row)

    return pd.DataFrame(rows)

tab1, tab2 = st.tabs(["Ενέργεια","Πληθωρισμός"])

with tab1: 
    st.set_page_config(page_title="Eurostat – Τιμές Ηλεκτρικής Ενέργειας", layout="wide")
    st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας στην Ελλάδα")
    st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")
    
    
    with st.spinner("Φόρτωση από Eurostat…"):
        df = fetch_eurostat(
            "nrg_pc_204",
            unit="KWH",
            geo="EL",                  # ← κεφαλαία
            currency="EUR",            # ← ΠΡΟΣΘΗΚΗ: φιλτράρει μόνο ευρώ
            sinceTimePeriod="2015-S1",
            nrg_cons="KWH2500-4999",
            tax="I_TAX"
        )
    if df.empty:
        st.warning("Δεν βρέθηκαν δεδομένα — δοκίμασε άλλη περίοδο.")
    else:
        df_display = df[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
        st.dataframe(df_display, use_container_width=True)
    
    if st.button("🔄 Ανανέωση δεδομένων"):
        fetch_eurostat.clear()
        st.rerun()

with tab2: 

    url = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/tec00127"
    resp = requests.get(url, params={"format": "JSON", "lang": "EN"}, timeout=30)
    js = resp.json()
    
    print("id:", js.get("id"))      # ονόματα διαστάσεων
    print("size:", js.get("size"))  # μέγεθος κάθε διάστασης
        
        st.set_page_config(page_title="Eurostat – Τιμές Ηλεκτρικής Ενέργειας", layout="wide")
        st.title("⚡ Τιμές Ηλεκτρικής Ενέργειας στην Ελλάδα")
        st.caption("Δεδομένα από το Eurostat API — nrg_pc_204 (νοικοκυριά)")
    
    
    with st.spinner("Φόρτωση από Eurostat…"):
        df = fetch_eurostat(
            "nrg_pc_204",
            unit="KWH",
            geo="EL",                  # ← κεφαλαία
            currency="EUR",            # ← ΠΡΟΣΘΗΚΗ: φιλτράρει μόνο ευρώ
            sinceTimePeriod="2015-S1",
            nrg_cons="KWH2500-4999",
            tax="I_TAX"
        )
    if df.empty:
        st.warning("Δεν βρέθηκαν δεδομένα — δοκίμασε άλλη περίοδο.")
    else:
        df_display = df[["time", "value"]].rename(columns={"value": "Τιμή EUR/kWh"})
        st.dataframe(df_display, use_container_width=True)
    
    if st.button("🔄 Ανανέωση δεδομένων"):
        fetch_eurostat.clear()
        st.rerun()


