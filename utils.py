# utils.py
import streamlit as st
import requests
import pandas as pd

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


@st.cache_data(ttl=3600)
def fetch_eurostat(dataset: str, **params) -> pd.DataFrame:
    """
    Καλεί το Eurostat API και επιστρέφει DataFrame.
    Αποκωδικοποιεί το JSON-stat 2.0 σε πίνακα με στήλες διαστάσεων + value.
    """
    url = f"{EUROSTAT_BASE}/{dataset}"
    params.setdefault("format", "JSON")
    params.setdefault("lang", "EN")

    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    js = resp.json()

    if "value" not in js or not js["value"]:
        return pd.DataFrame()

    dims = js["id"]
    sizes = js["size"]
    categories = []

    for dim in dims:
        cat_index = js["dimension"][dim]["category"]["index"]
        if isinstance(cat_index, dict):
            ordered = sorted(cat_index.items(), key=lambda x: x[1])
            categories.append([code for code, _ in ordered])
        else:
            categories.append(cat_index)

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
