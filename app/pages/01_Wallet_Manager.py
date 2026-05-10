# app/pages/01_Wallet_Manager.py

from __future__ import annotations

import os
from datetime import datetime, timezone

import streamlit as st
from mnemonic import Mnemonic
from solders.keypair import Keypair

from storage.wallet_helpers import (
    load_wallet_index,
    save_wallet_index,
    sort_wallets,
    auto_wallet_name,
)
from storage.secure_store import SecureStore
from core.keypair_manager import KeypairManager


# ------------------------ Helpers ------------------------
def generate_mnemonic(n: int) -> str:
    strength = 128 if n == 12 else 256
    return Mnemonic("english").generate(strength=strength)


def keypair_from_mnemonic(phrase: str) -> Keypair:
    phrase_norm = " ".join(phrase.strip().split())
    seed = Mnemonic("english").to_seed(phrase_norm, passphrase="")
    return Keypair.from_seed(seed[:32])


def wallet_label(w: dict) -> str:
    short = f"{w['pubkey'][:4]}…{w['pubkey'][-4:]}"
    name = w.get("name") or short
    if not w.get("backed_up"):
        name += " ⚠️"
    return f"{name} — {short}"


def _verify_wallet_passphrase(file_path: str, pw: str) -> bool:
    """
    Verifies passphrase by attempting to decrypt/load the wallet.
    Returns True if passphrase is correct.
    """
    try:
        _ = KeypairManager(file_path, pw).load()
        return True
    except Exception:
        return False


# ------------------------ Page ------------------------
def main():
    st.title("🧰 Wallet Manager")

    NO_SELECTION = "__NONE__"

    # ------------------------------------------------------------
    # Top-of-page messages
    # ------------------------------------------------------------
    deletion_msg = st.session_state.pop("deletion_message", None)
    verification_msg = st.session_state.pop("verification_message", None)
    restore_msg = st.session_state.pop("restore_message", None)

    if deletion_msg:
        st.success(deletion_msg)
    if verification_msg:
        st.success(verification_msg)
    if restore_msg:
        st.success(restore_msg)

    wallets = sort_wallets(load_wallet_index())
    active_wallet = st.session_state.get("active_wallet") or None
    prev_fp = st.session_state.get("wallet_select_prev", NO_SELECTION)

    # ------------------------------------------------------------
    # ACTIVE WALLET SELECTION
    # ------------------------------------------------------------
    st.subheader("Active Wallet")

    if wallets:
        choices = {w["file_path"]: wallet_label(w) for w in wallets}
        options = [NO_SELECTION] + list(choices.keys())

        def fmt(x: str) -> str:
            return "— No wallet selected —" if x == NO_SELECTION else choices[x]

        default_index = options.index(prev_fp) if prev_fp in options else 0

        selected = st.selectbox(
            "Choose wallet",
            options=options,
            index=default_index,
            key="wallet_select",
            format_func=fmt,
        )

        if selected == NO_SELECTION:
            active_wallet = None
            st.session_state["active_wallet"] = None
            st.session_state["wallet_select_prev"] = NO_SELECTION
            st.info("No wallet selected.")
        else:
            if prev_fp != selected or not active_wallet or active_wallet.get("file_path") != selected:
                active_wallet = next(w for w in wallets if w["file_path"] == selected)
                st.session_state["active_wallet"] = active_wallet
                st.session_state["wallet_select_prev"] = selected
                st.session_state.pop("unlocked_wallet_cache", None)

                pending_path = st.session_state.get("pending_wallet_path")
                if pending_path and pending_path != selected:
                    st.session_state.pop("pending_wallet_phrase", None)
                    st.session_state.pop("pending_wallet_path", None)

            st.info(f"Active wallet: **{active_wallet['name']}** (`{active_wallet['pubkey']}`)")

            if not active_wallet.get("backed_up"):
                st.warning("⚠️ This wallet is not marked as backed up.")
    else:
        st.info("No wallets found. Create one below.")
        active_wallet = None

    st.markdown("---")

    # ------------------------------------------------------------
    # RENAME WALLET
    # ------------------------------------------------------------
    if active_wallet:
        st.subheader("✏️ Rename Wallet")

        new_name = st.text_input(
            "New label",
            value=active_wallet.get("name", ""),
            key="rename_new_label",
        )

        if st.button("Save New Name", key="rename_save_button"):
            trimmed = new_name.strip()
            if not trimmed:
                st.error("Name cannot be empty.")
            else:
                idx = load_wallet_index()
                for w in idx:
                    if w["file_path"] == active_wallet["file_path"]:
                        w["name"] = trimmed
                save_wallet_index(idx)
                st.success("Wallet name updated.")
                st.rerun()

        st.markdown("---")

    # ------------------------------------------------------------
    # DELETE WALLET (NOW REQUIRES PASSPHRASE CONFIRMATION)
    # ------------------------------------------------------------
    if active_wallet:
        st.subheader("🗑 Delete Wallet")

        st.warning(
            "Deleting removes the **local encrypted key file** only. "
            "It does **not** remove anything on-chain."
        )

        typed = ""
        if active_wallet.get("backed_up"):
            st.info("This wallet is marked as backed up.")
            typed = st.text_input("Type DELETE to confirm", key="delete_confirm_input")
        else:
            st.info("This wallet is NOT backed up.")
            st.caption("You still must confirm with your passphrase to avoid accidents.")

        st.markdown("**Confirm passphrase**")
        del_pw1 = st.text_input(
            "Wallet Passphrase",
            type="password",
            key=f"delete_pw_1_{active_wallet['file_path']}",
        )
        del_pw2 = st.text_input(
            "Repeat Passphrase",
            type="password",
            key=f"delete_pw_2_{active_wallet['file_path']}",
        )

        btn_label = "Delete Wallet (Dangerous)" if active_wallet.get("backed_up") else "Delete Wallet"
        if st.button(btn_label, key="delete_wallet_button"):
            if active_wallet.get("backed_up") and typed.strip().upper() != "DELETE":
                st.error("Incorrect confirmation. Type DELETE.")
            elif not del_pw1 or not del_pw2:
                st.error("Passphrase confirmation is required.")
            elif del_pw1 != del_pw2:
                st.error("Passphrases do not match.")
            else:
                if not _verify_wallet_passphrase(active_wallet["file_path"], del_pw1):
                    st.error("Incorrect passphrase.")
                else:
                    try:
                        os.remove(active_wallet["file_path"])
                    except Exception:
                        pass

                    new_index = [
                        w for w in wallets if w["file_path"] != active_wallet["file_path"]
                    ]
                    save_wallet_index(new_index)

                    st.session_state["active_wallet"] = None
                    st.session_state["wallet_select_prev"] = NO_SELECTION
                    st.session_state.pop("unlocked_wallet_cache", None)
                    st.session_state.pop("pending_wallet_phrase", None)
                    st.session_state.pop("pending_wallet_path", None)
                    st.session_state["deletion_message"] = f"Deleted wallet **{active_wallet['name']}**."
                    st.rerun()

        st.markdown("---")

    # ------------------------------------------------------------
    # CREATE WALLET
    # ------------------------------------------------------------
    st.subheader("🆕 Create New Wallet")

    col1, col2 = st.columns([1, 4])
    wc = col1.radio("Word Count", [12, 24], horizontal=True, key="create_wc")
    label = col2.text_input("Label (optional)", key="create_label_input")

    pw_new = st.text_input("Wallet Passphrase", type="password", key="create_wallet_pass_input")

    if st.button("Generate Wallet", key="generate_wallet_button"):
        if not pw_new:
            st.error("Passphrase required.")
        else:
            phrase = generate_mnemonic(wc)
            kp = keypair_from_mnemonic(phrase)

            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            fp = f"storage/wallets/wallet_{ts}.json"

            SecureStore(fp, pw_new).save_keypair(kp)

            entry = {
                "name": label.strip() or auto_wallet_name(str(kp.pubkey())),
                "pubkey": str(kp.pubkey()),
                "file_path": fp,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "word_count": wc,
                "backed_up": False,
            }

            idx = load_wallet_index()
            idx.append(entry)
            save_wallet_index(idx)

            st.session_state["active_wallet"] = entry
            st.session_state["wallet_select_prev"] = fp
            st.session_state["pending_wallet_phrase"] = phrase
            st.session_state["pending_wallet_path"] = fp
            st.session_state.pop("unlocked_wallet_cache", None)

            st.success("New wallet created.")
            st.rerun()

    # ------------------------------------------------------------
    # PENDING WALLET PHRASE (INLINE VERIFY)
    # ------------------------------------------------------------
    active_wallet = st.session_state.get("active_wallet") or None
    pending_phrase = st.session_state.get("pending_wallet_phrase")
    pending_path = st.session_state.get("pending_wallet_path")

    if active_wallet and pending_phrase and active_wallet.get("file_path") == pending_path:
        st.subheader("⚠️ Write Down Your Recovery Phrase NOW")
        st.code(pending_phrase)

        verify_now = st.text_area(
            "Re-enter phrase to mark this wallet as Backed Up",
            key="verify_after_create_phrase",
        )

        if st.button("Verify & Mark as Backed Up Now", key="verify_after_create_button"):
            expected = " ".join(pending_phrase.lower().split())
            entered = " ".join(verify_now.lower().split())

            if not entered:
                st.error("Enter the recovery phrase.")
            elif entered != expected:
                st.error("❌ Phrase does not match.")
            else:
                idx = load_wallet_index()
                for w in idx:
                    if w["file_path"] == pending_path:
                        w["backed_up"] = True
                save_wallet_index(idx)

                active_wallet["backed_up"] = True
                st.session_state["active_wallet"] = active_wallet

                st.session_state.pop("pending_wallet_phrase", None)
                st.session_state.pop("pending_wallet_path", None)

                st.session_state["verification_message"] = "Wallet successfully verified!"
                st.rerun()

    st.markdown("---")

    # ------------------------------------------------------------
    # RESTORE WALLET
    # ------------------------------------------------------------
    st.subheader("♻️ Restore Wallet From Recovery Phrase")

    phrase_in = st.text_area(
        "Enter 12 or 24-word recovery phrase",
        key="restore_phrase_input",
    )
    restore_label = st.text_input(
        "Label (optional)",
        value="",
        key="restore_label_input",
    )
    restore_pass = st.text_input(
        "Passphrase for this wallet",
        type="password",
        key="restore_pass_input",
    )

    if st.button("Restore Wallet", key="restore_wallet_button"):
        phrase_norm = " ".join(phrase_in.split())
        words = phrase_norm.split()

        if len(words) not in (12, 24):
            st.error("Phrase must be 12 or 24 words.")
        elif not restore_pass:
            st.error("Passphrase required.")
        else:
            mn = Mnemonic("english")
            if not mn.check(phrase_norm):
                st.error("Invalid recovery phrase.")
            else:
                kp_restored = keypair_from_mnemonic(phrase_norm)
                pub_str = str(kp_restored.pubkey())

                ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                fp = f"storage/wallets/wallet_restored_{ts}.json"

                SecureStore(fp, restore_pass).save_keypair(kp_restored)

                entry = {
                    "name": restore_label.strip() or auto_wallet_name(pub_str),
                    "pubkey": pub_str,
                    "file_path": fp,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "word_count": len(words),
                    "backed_up": True,
                }

                idx = load_wallet_index()
                idx.append(entry)
                save_wallet_index(idx)

                st.session_state.pop("pending_wallet_phrase", None)
                st.session_state.pop("pending_wallet_path", None)
                st.session_state.pop("unlocked_wallet_cache", None)

                # visual indication (top-of-page) + keep selection unchanged
                st.session_state["restore_message"] = (
                    f"Wallet restored successfully: **{entry['name']}** "
                    f"(`{pub_str[:4]}…{pub_str[-4:]}`)"
                )
                st.session_state["wallet_select_prev"] = st.session_state.get(
                    "wallet_select_prev", NO_SELECTION
                )
                st.session_state["active_wallet"] = st.session_state.get("active_wallet", None)

                st.rerun()

    st.markdown("---")

    # ------------------------------------------------------------
    # VERIFY EXISTING WALLET
    # ------------------------------------------------------------
    active_wallet = st.session_state.get("active_wallet") or None
    if active_wallet and not active_wallet.get("backed_up"):
        st.subheader("✅ Verify Recovery Phrase")

        verify_phrase = st.text_area(
            "Full recovery phrase for this wallet",
            key="verify_recovery_phrase_input",
        )

        if st.button("Verify & Mark as Backed Up", key="verify_recovery_button"):
            phrase_norm = " ".join(verify_phrase.split())
            words = phrase_norm.split()

            if len(words) not in (12, 24):
                st.error("Phrase must be 12 or 24 words.")
            else:
                try:
                    kp_verify = keypair_from_mnemonic(phrase_norm)

                    if str(kp_verify.pubkey()) != active_wallet["pubkey"]:
                        st.error("❌ Phrase does not match this wallet.")
                    else:
                        idx = load_wallet_index()
                        for w in idx:
                            if w["file_path"] == active_wallet["file_path"]:
                                w["backed_up"] = True
                        save_wallet_index(idx)

                        active_wallet["backed_up"] = True
                        st.session_state["active_wallet"] = active_wallet

                        st.session_state["verification_message"] = "Wallet successfully verified!"
                        st.rerun()
                except Exception:
                    st.error("Invalid recovery phrase.")


if __name__ == "__main__":
    main()
