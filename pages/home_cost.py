import streamlit as st
from utils import fetch_up()



df = fetch_eurostat(
    "prc_hpi_ooq",
    lang="EN",
    geo="EL",
    unit="RCH_A"
)
