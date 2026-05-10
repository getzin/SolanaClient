# app/pages/02_Wallet_Actions.py

from __future__ import annotations

import streamlit as st

from core.rpc_client import RPCClient
from core.solana_service import SolanaService
from core.utils import explorer_address_url, explorer_tx_url
from storage.settings_store import SettingsStore
from config import AIRDROP_PROVIDERS

from app.wallet_context import global_wallet_bar, unlock_wallet


def _parse_float(label: str, value: str) -> float | None:
    try:
        v = float(value.strip())
        if v <= 0:
            st.error(f"{label} must be greater than zero.")
            return None
        return v
    except Exception:
        st.error(f"{label} must be a valid number.")
        return None


def main():
    st.title("💳 Wallet Actions")

    settings = SettingsStore().load()

    # ------------------------------------------------------------
    # Wallet selection + unlock
    # ------------------------------------------------------------
    active = global_wallet_bar()
    if not active:
        st.stop()

    kp = unlock_wallet(active)
    if kp is None:
        st.stop()

    addr = str(kp.pubkey())
    rpc = RPCClient(settings.rpc_endpoint)
    service = SolanaService(rpc, kp, cluster=settings.cluster)

    # ------------------------------------------------------------
    # Wallet info
    # ------------------------------------------------------------
    st.subheader("Wallet Info")

    st.code(addr)
    st.markdown(
        f"[🔗 View on Explorer]({explorer_address_url(addr, settings.cluster)})",
        unsafe_allow_html=True,
    )

    try:
        bal = service.get_balance_sol()
        st.metric("Balance", f"{bal:.4f} SOL")
    except Exception as e:
        st.error(f"Error fetching balance: {e}")

    st.markdown("---")

    # ------------------------------------------------------------
    # Devnet Airdrop
    # ------------------------------------------------------------
    st.subheader("Devnet Airdrop")

    if settings.cluster != "devnet":
        st.info("Airdrops are only available on **devnet**.")
    else:
        faucet = st.selectbox(
            "Faucet Provider",
            list(AIRDROP_PROVIDERS.keys()),
            key="airdrop_provider_select",
        )

        amount_str = st.text_input(
            "Amount (SOL)",
            value=str(settings.default_airdrop_amount_sol),
            key="airdrop_amount_text",
        )

        if st.button("Request Airdrop"):
            amount = _parse_float("Amount", amount_str)
            if amount is None:
                return
            try:
                result = service.request_airdrop_sol(
                    amount,
                    AIRDROP_PROVIDERS[faucet],
                )
                st.success(
                    f"Requested {amount} SOL airdrop\n\n"
                    f"Signature: `{result.signature}`\n"
                    f"[View on Explorer]({explorer_tx_url(result.signature, settings.cluster)})"
                )
            except Exception as e:
                st.error(f"Airdrop failed: {e}")

    st.markdown("---")

    # ------------------------------------------------------------
    # Send SOL (WITH MEMO)
    # ------------------------------------------------------------
    st.subheader("Send SOL")

    to_addr = st.text_input("Recipient Address", key="send_to_addr")
    amount_str = st.text_input("Amount (SOL)", key="send_amount_text")
    memo = st.text_input(
        "Optional note (on-chain memo)",
        placeholder="Shown publicly on the blockchain",
        key="send_memo",
    )

    if st.button("Send"):
        amount = _parse_float("Amount", amount_str)
        if not to_addr:
            st.error("Recipient address required.")
            return
        if amount is None:
            return

        try:
            result = service.send_sol(
                to_address=to_addr,
                amount_sol=amount,
                memo=memo,
            )
            st.success(
                f"Sent {amount} SOL\n\n"
                f"From `{addr}` to `{to_addr}`\n\n"
                f"Signature: `{result.signature}`\n"
                f"[View on Explorer]({explorer_tx_url(result.signature, settings.cluster)})"
            )
        except Exception as e:
            st.error(f"Send failed: {e}")


if __name__ == "__main__":
    main()
