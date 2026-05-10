"""Batch Transaction Builder"""

from __future__ import annotations
import streamlit as st

from storage.settings_store import SettingsStore
from core.rpc_client import RPCClient
from core.batch_builder import BatchBuilder
from core.utils import explorer_tx_url
from app.wallet_context import global_wallet_bar, unlock_wallet


def _get_state():
    return st.session_state.setdefault("batch_page", {})


def _parse_float(label: str, value: str) -> float | None:
    try:
        v = float(value.strip())
        if v <= 0:
            st.error(f"{label} must be > 0.")
            return None
        return v
    except Exception:
        st.error(f"{label} must be a number.")
        return None


def main():
    st.title("📦 Batch Transaction Builder")

    state = _get_state()
    settings = SettingsStore().load()

    active = global_wallet_bar()
    if not active:
        return

    kp = unlock_wallet(active)
    if kp is None:
        return

    rpc = RPCClient(settings.rpc_endpoint)

    batch = state.get("batch")
    if batch is None:
        batch = BatchBuilder(rpc, kp, cluster=settings.cluster)
        state["batch"] = batch

    if state.get("batch_wallet_pubkey") != str(kp.pubkey()):
        batch.clear()
        state["batch_wallet_pubkey"] = str(kp.pubkey())

    # ---------------------------------------------------------
    st.subheader("Add SOL Transfer to Batch")

    to_addr = st.text_input("Recipient", key="batch_to_addr")
    amount_str = st.text_input("Amount (SOL)", key="batch_amount_text")
    desc = st.text_input("Optional note", key="batch_note")

    if st.button("Add to Batch"):
        amount = _parse_float("Amount", amount_str)
        if not to_addr or amount is None:
            return
        try:
            batch.add_sol_transfer(to_addr, amount, note=desc)
            st.success("Added to batch.")
        except Exception as e:
            st.error(str(e))

    st.markdown("---")

    # ---------------------------------------------------------
    st.subheader("Current Instructions")

    if not batch.items:
        st.info("Batch is currently empty.")
    else:
        for i, item in enumerate(batch.items, start=1):
            st.write(f"**{i}.** {item.description}")

        if st.button("Clear Batch"):
            batch.clear()
            st.success("Batch cleared.")

    st.markdown("---")

    # ---------------------------------------------------------
    st.subheader("Send Batch")

    if st.button("Send Batch Transaction"):
        if not batch.items:
            st.error("Batch is empty.")
            return
        try:
            result = batch.send()
            st.success(f"Sent! Signature: {result.signature}")
            st.markdown(
                f"[View on Explorer]({explorer_tx_url(result.signature, settings.cluster)})",
                unsafe_allow_html=True,
            )
            batch.clear()
        except Exception as e:
            st.error(str(e))


if __name__ == "__main__":
    main()
