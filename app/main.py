# app/main.py

"""
Entry point for the multi-page Streamlit app.

Run with:
    streamlit run app/main.py
"""

import sys
import os

# Ensure project root is importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st

from storage.settings_store import SettingsStore
from config import EXPLORER_BASE_URL


def main():
    st.set_page_config(page_title="Solana Dev Toolkit", page_icon="🪙")
    st.title("🪙 Solana Dev Toolkit")

    st.write(
        "Welcome! This is your local Solana dev toolbox built with Python, "
        "Streamlit, Solders, and solana-py."
    )

    st.markdown("### Navigation")
    st.write(
        "Use the sidebar to switch between pages:\n"
        "- **Wallet Manager** – create/restore wallets, manage labels & backup verification\n"
        "- **Wallet Actions** – balance, airdrop, send SOL\n"
        "- **Tokens** – create SPL mints, ATAs, mint/burn/transfer\n"
        "- **Batch Transactions** – build/send multi-instruction TXs\n"
        "- **DevTools** – account info, rent calculator, raw RPC calls\n"
        "- **Settings** – cluster & RPC configuration\n"
    )

    st.markdown("---")

    st.markdown("### Current Settings")

    settings = SettingsStore().load()
    st.write(f"- **Cluster:** `{settings.cluster}`")
    st.write(f"- **RPC Endpoint:** `{settings.rpc_endpoint}`")

    st.markdown("---")

    st.markdown("### Explorer")
    st.write(
        f"Default base URL: `{EXPLORER_BASE_URL}`  "
        "(links on other pages include the correct cluster parameter)."
    )

    st.markdown("---")

    st.markdown("### Tips")
    st.write(
        "- This app is **for dev/test use only** (Devnet/Testnet).\n"
        "- Wallets are encrypted locally — **do not lose your passphrase**.\n"
        "- Start on the **Wallet** page.\n"
    )


if __name__ == "__main__":
    main()
