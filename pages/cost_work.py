import streamlit as st
import eurostat

st.title("📊 Κόστος εργασίας")
st.caption("Δεδομένα από το Eurostat API — teilm130 - %μεταβολή σε σχέση με το αντίστοιιχο περσινό τρίμηνο")

eurostat.get_data_df("nama_10_fte")
