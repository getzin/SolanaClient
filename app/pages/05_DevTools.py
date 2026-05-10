# app/pages/05_DevTools.py

"""Developer Tools: Raw RPC explorer, account inspector, rent calculator."""

from __future__ import annotations

import json
import streamlit as st
from solders.pubkey import Pubkey

from core.rpc_client import RPCClient
from core.utils import explorer_address_url
from storage.settings_store import SettingsStore
from storage.wallet_helpers import load_wallet_index, sort_wallets
from spl.token.constants import TOKEN_PROGRAM_ID


def _safe_json(obj):
    try:
        json.dumps(obj)
        return obj
    except Exception:
        return str(obj)


def _detect_account_type(value: dict | None) -> str:
    if value is None:
        return "Uninitialized / System Wallet (no data)"

    owner = value.get("owner")
    executable = value.get("executable", False)
    data = value.get("data", ["", "base64"])[0]

    if executable:
        return "Executable Program"

    if owner == str(TOKEN_PROGRAM_ID):
        if data and len(data) > 0:
            return "SPL Token Mint or Token Account"
        return "SPL Token Account (empty?)"

    if owner == "11111111111111111111111111111111":
        return "Wallet (System Account)"

    return "Program Derived Account (PDA) or Unknown"


def main():
    st.title("🛠 DevTools")

    settings = SettingsStore().load()
    rpc = RPCClient(settings.rpc_endpoint)

    st.caption(
        "Low-level Solana developer utilities. "
        "These tools operate directly on raw RPC responses."
    )

    # ---------------------------------------------------------------------
    # ACCOUNT INFO LOOKUP
    # ---------------------------------------------------------------------
    st.header("Account Info Lookup")

    wallets = sort_wallets(load_wallet_index())
    wallet_options = ["— manual input —"] + [
        f"{w['name']} ({w['pubkey'][:4]}…{w['pubkey'][-4:]})" for w in wallets
    ]

    selected_wallet = st.selectbox(
        "Quick-fill from wallets (optional)",
        wallet_options,
        index=0,
    )

    if selected_wallet != "— manual input —":
        idx = wallet_options.index(selected_wallet) - 1
        addr = wallets[idx]["pubkey"]
    else:
        addr = st.text_input(
            "Public Key",
            placeholder="Paste any Solana account address here",
            key="devtools_account_lookup",
        )

    if addr:
        try:
            pub = Pubkey.from_string(addr)
            resp = rpc.get_account_info(pub)

            value = resp.get("value") if isinstance(resp, dict) else None
            account_type = _detect_account_type(value)

            st.subheader("Detected Account Type")
            st.info(account_type)

            if value is None:
                bal = rpc.get_balance(pub)
                st.subheader("Summary")
                st.metric("SOL Balance", bal / 1_000_000_000)
                st.caption("System accounts may not return data via getAccountInfo.")
            else:
                st.subheader("Summary")
                c1, c2, c3 = st.columns(3)
                c1.metric("Lamports", value.get("lamports"))
                c2.metric("Executable", value.get("executable"))
                c3.metric("Owner", value.get("owner", "")[:8] + "…")

                st.subheader("Raw Account Data")
                st.json(
                    _safe_json(
                        {
                            "lamports": value.get("lamports"),
                            "owner": value.get("owner"),
                            "executable": value.get("executable"),
                            "rentEpoch": value.get("rentEpoch"),
                            "data": value.get("data"),
                        }
                    )
                )

            st.markdown(
                f"[View on Explorer]({explorer_address_url(addr, settings.cluster)})",
                unsafe_allow_html=True,
            )

        except Exception as e:
            st.error(f"Invalid address or RPC error: {e}")

    st.markdown("---")

    # ---------------------------------------------------------------------
    # RENT EXEMPTION CALCULATOR
    # ---------------------------------------------------------------------
    st.header("Rent Exemption Calculator")

    size = st.number_input(
        "Account Data Size (bytes)",
        min_value=0,
        step=1,
    )

    if st.button("Calculate Rent"):
        try:
            rent = rpc.get_minimum_balance_for_rent_exemption(int(size))
            st.success(f"Minimum Rent-Exempt Lamports: {rent}")
        except Exception as e:
            st.error(f"Error: {e}")

    st.markdown("---")

    # ---------------------------------------------------------------------
    # RAW RPC CALL
    # ---------------------------------------------------------------------
    st.header("Raw RPC Call")

    method = st.text_input("Method", placeholder="e.g. getClusterNodes")
    params = st.text_input("Params (JSON array)", value="[]")

    if st.button("Send RPC"):
        try:
            ps = json.loads(params)
            if not isinstance(ps, list):
                raise ValueError("Params must be a JSON array.")

            result = rpc.raw._provider.make_request(method, params=ps)
            st.subheader("RPC Response")
            st.json(_safe_json(result))

        except Exception as e:
            st.error(f"RPC Error: {e}")


if __name__ == "__main__":
    main()
