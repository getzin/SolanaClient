# app/pages/06_Settings.py

"""App Settings"""

from __future__ import annotations

import streamlit as st
from storage.settings_store import SettingsStore



def main():
    st.title("⚙️ Settings")

    settings = SettingsStore().load()

    st.subheader("Cluster & RPC Endpoint")

    cluster = st.selectbox(
        "Cluster",
        ["devnet", "testnet", "mainnet-beta"],
        index=["devnet", "testnet", "mainnet-beta"].index(settings.cluster),
    )

    rpc_url = st.text_input("RPC URL", value=settings.rpc_endpoint)

    if st.button("Save Settings"):
        settings.cluster = cluster
        settings.rpc_endpoint = rpc_url
        SettingsStore().save(settings)
        st.success("Settings saved.")


if __name__ == "__main__":
    main()
