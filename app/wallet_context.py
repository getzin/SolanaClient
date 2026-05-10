# app/wallet_context.py

"""
Shared wallet context helpers:
- Global wallet selector bar
- Cached unlocking of wallet keypairs
"""

from __future__ import annotations
import streamlit as st

from storage.wallet_helpers import load_wallet_index, sort_wallets
from core.keypair_manager import KeypairManager


# =====================================================================================
# GLOBAL WALLET BAR
# =====================================================================================
def global_wallet_bar() -> dict | None:
    """
    Global wallet selector displayed on every page.

    Fix A:
    - Includes explicit "No Wallet Selected" option.
    - Does NOT auto-select first wallet.
    - Respects user selection across navigation.
    - After deletion, selection stays on "No Wallet Selected".
    """

    wallets = sort_wallets(load_wallet_index())

    st.markdown("### 🔑 Wallet")

    NO_SELECTION = "__NONE__"

    if not wallets:
        st.info("No wallets available. Create one in the Wallet Manager.")
        st.session_state.pop("active_wallet", None)
        st.session_state["wallet_select_prev"] = NO_SELECTION
        return None

    # Build dropdown choices
    choices = {
        w["file_path"]: f"{w['name']} ({w['pubkey'][:4]}…{w['pubkey'][-4:]})"
        + (" ⚠️" if not w.get("backed_up") else "")
        for w in wallets
    }

    options = [NO_SELECTION] + list(choices.keys())

    prev_active = st.session_state.get("active_wallet")
    prev_fp = st.session_state.get("wallet_select_prev", NO_SELECTION)

    # Determine index
    if prev_fp in options:
        default_index = options.index(prev_fp)
    else:
        default_index = 0  # No wallet selected

    def fmt(x):
        return "— No wallet selected —" if x == NO_SELECTION else choices[x]

    selected = st.selectbox(
        "Active Wallet",
        options=options,
        index=default_index,
        format_func=fmt,
        key="wallet_selector",
    )

    # Handle selection
    if selected == NO_SELECTION:
        st.session_state.pop("active_wallet", None)
        st.session_state["wallet_select_prev"] = NO_SELECTION
        return None

    if not prev_active or prev_active["file_path"] != selected:
        new_active = next(w for w in wallets if w["file_path"] == selected)
        st.session_state["active_wallet"] = new_active
        st.session_state["wallet_select_prev"] = selected
        st.session_state.pop("unlocked_wallet_cache", None)

    active_wallet = st.session_state["active_wallet"]

    # Warning for unverified wallets
    if not active_wallet.get("backed_up", False):
        st.warning(
            "⚠️ This wallet is marked as **not backed up**.\n"
            "Go to Wallet Manager → Verify Recovery."
        )

    return active_wallet


# =====================================================================================
# WALLET UNLOCKING
# =====================================================================================
def unlock_wallet(active_wallet: dict):
    """
    Shared unlocking logic:
    - Uses cached keypair if available.
    - Prompts for passphrase if not unlocked yet.
    """

    if active_wallet is None:
        return None

    cache = st.session_state.get("unlocked_wallet_cache")

    if cache and cache.get("path") == active_wallet["file_path"]:
        return cache["kp"]

    pw = st.text_input(
        "Enter passphrase to unlock wallet",
        type="password",
        key=f"passphrase_{active_wallet['file_path']}",
    )

    if not pw:
        st.info("Enter passphrase to continue.")
        return None

    try:
        manager = KeypairManager(active_wallet["file_path"], pw)
        kp = manager.load()
    except Exception:
        st.error("❌ Incorrect passphrase or wallet file is corrupted.")
        return None

    st.session_state["unlocked_wallet_cache"] = {
        "path": active_wallet["file_path"],
        "kp": kp,
        "pw": pw,
    }

    return kp


# =====================================================================================
# OPTIONAL UTILITY
# =====================================================================================
def get_unlocked_keypair():
    """
    Returns unlocked keypair if available.
    """
    cache = st.session_state.get("unlocked_wallet_cache")
    return cache["kp"] if cache else None
