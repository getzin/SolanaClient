# app/pages/03_Tokens.py

"""SPL Token Management Page"""

from __future__ import annotations
import streamlit as st

from storage.settings_store import SettingsStore
from core.rpc_client import RPCClient
from core.spl_service import SPLService
from core.utils import explorer_tx_url, explorer_address_url, parse_pubkey
from app.components.layout import divider
from app.wallet_context import global_wallet_bar, unlock_wallet


def _get_state():
    return st.session_state.setdefault("tokens_page", {})


def _parse_int(label: str, value: str) -> int | None:
    try:
        v = int(value.strip())
        if v <= 0:
            st.error(f"{label} must be > 0.")
            return None
        return v
    except Exception:
        st.error(f"{label} must be an integer.")
        return None


def main():
    st.title("🪙 SPL Token Tools")

    active = global_wallet_bar()
    if not active:
        st.stop()

    kp = unlock_wallet(active)
    if kp is None:
        st.stop()

    settings = SettingsStore().load()
    rpc = RPCClient(settings.rpc_endpoint)
    spl = SPLService(rpc, kp)
    state = _get_state()

    owner_str = str(kp.pubkey())

    # ---------------------------------------------------------
    st.subheader("Your Wallet Address")
    st.code(owner_str)
    st.markdown(
        f"[View on Explorer]({explorer_address_url(owner_str, settings.cluster)})",
        unsafe_allow_html=True,
    )

    divider()

    # ---------------------------------------------------------
    st.header("Your Token Balances")
    try:
        accounts = spl.get_token_accounts_for_owner(kp.pubkey())
        if not accounts:
            st.info("No SPL token accounts found for this wallet.")
        else:
            for a in accounts:
                ui_amount = a.amount / (10 ** a.decimals)
                st.markdown(
                    f"""
**Mint:** `{a.mint}`
**ATA:** `{a.address}`
**Balance:** `{ui_amount}`
[View ATA]({explorer_address_url(a.address, settings.cluster)})
"""
                )
                divider()
    except Exception as e:
        st.error(str(e))

    divider()

    # ---------------------------------------------------------
    st.header("Create New Token Mint")

    decimals_str = st.text_input(
        "Decimals (0–9)",
        value="9",
        key="mint_decimals_text",
    )

    if st.button("Create Mint"):
        try:
            decimals = int(decimals_str)
            if decimals < 0 or decimals > 9:
                raise ValueError
            mint = spl.create_mint(decimals)
            mint_str = str(mint)

            st.success(f"Mint created: {mint_str}")
            st.warning("⚠️ Save this mint address. It is not stored automatically.")
            st.code(mint_str)
            st.markdown(
                f"[View Mint]({explorer_address_url(mint_str, settings.cluster)})",
                unsafe_allow_html=True,
            )

            state["last_created_mint"] = mint_str
        except Exception:
            st.error("Decimals must be an integer between 0 and 9.")

    divider()

    # ---------------------------------------------------------
    st.header("Create / Get Associated Token Account (ATA)")

    mint_input = st.text_input(
        "Mint Address",
        value=state.get("last_created_mint", ""),
        key="ata_mint_input",
    )

    if st.button("Create / Get ATA for My Wallet"):
        try:
            ata = spl.get_or_create_ata(parse_pubkey(mint_input))
            ata_str = str(ata)

            st.success(f"ATA ready: {ata_str}")
            st.markdown(
                f"[View ATA]({explorer_address_url(ata_str, settings.cluster)})",
                unsafe_allow_html=True,
            )
            state["last_created_ata"] = ata_str
        except Exception as e:
            st.error(str(e))

    divider()

    # ---------------------------------------------------------
    st.header("Mint Tokens")

    mint_addr = st.text_input(
        "Mint Address",
        value=state.get("last_created_mint", ""),
        key="mint_addr_input",
    )
    ata_addr = st.text_input(
        "Destination ATA",
        value=state.get("last_created_ata", ""),
        key="mint_ata_input",
    )
    amount_str = st.text_input(
        "Amount (raw integer)",
        value="",
        key="mint_amt_text",
    )

    if st.button("Mint Tokens"):
        amount = _parse_int("Amount", amount_str)
        if amount is None:
            return
        try:
            sig = spl.mint_to(
                parse_pubkey(mint_addr),
                parse_pubkey(ata_addr),
                amount,
            )
            st.success(f"Minted! Signature: {sig}")
            st.markdown(
                f"[View TX]({explorer_tx_url(sig, settings.cluster)})",
                unsafe_allow_html=True,
            )
        except Exception as e:
            st.error(str(e))


if __name__ == "__main__":
    main()