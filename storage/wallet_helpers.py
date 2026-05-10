# storage/wallet_helpers.py

from __future__ import annotations
import json
from pathlib import Path

WALLET_DIR = Path("storage/wallets")
WALLET_INDEX_PATH = WALLET_DIR / "index.json"
WALLET_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------
# Load / Save
# --------------------------------------------------------------------
def load_wallet_index() -> list[dict]:
    if not WALLET_INDEX_PATH.exists():
        return []
    try:
        return json.loads(WALLET_INDEX_PATH.read_text("utf-8"))
    except Exception:
        return []


def save_wallet_index(index: list[dict]) -> None:
    WALLET_DIR.mkdir(parents=True, exist_ok=True)
    WALLET_INDEX_PATH.write_text(json.dumps(index, indent=2), encoding="utf-8")


# --------------------------------------------------------------------
# Naming
# --------------------------------------------------------------------
def auto_wallet_name(pubkey: str) -> str:
    """Default name based on public key."""
    return f"{pubkey[:4]}…{pubkey[-3:]}"


# --------------------------------------------------------------------
# Sorting + grouping
# --------------------------------------------------------------------
def sort_wallets(wallets: list[dict]) -> list[dict]:
    """
    Sort behavior:
        - Labeled wallets alphabetically by name
        - Unlabeled wallets alphabetically by pubkey
        - Labeled first, then unlabeled
    """
    labeled = [w for w in wallets if w.get("name")]
    unlabeled = [w for w in wallets if not w.get("name")]

    labeled_sorted = sorted(labeled, key=lambda w: w["name"].lower())
    unlabeled_sorted = sorted(unlabeled, key=lambda w: w["pubkey"])

    return labeled_sorted + unlabeled_sorted


def group_wallets_for_display(wallets: list[dict]) -> list[str]:
    """Creates a grouped label list with a separator for UI use."""
    if not wallets:
        return []

    labeled = [w for w in wallets if w.get("name")]
    unlabeled = [w for w in wallets if not w.get("name")]

    display = []

    # Labeled
    for w in labeled:
        short = f"{w['pubkey'][:4]}…{w['pubkey'][-3:]}"
        base = w["name"]
        if not w.get("backed_up", False):
            base += " ⚠️"
        display.append(f"{base} - {short}")

    # Separator
    if labeled and unlabeled:
        display.append("────────── Unlabeled ──────────")

    # Unlabeled
    for w in unlabeled:
        short = f"{w['pubkey'][:4]}…{w['pubkey'][-3:]}"
        base = auto_wallet_name(w["pubkey"])
        if not w.get("backed_up", False):
            base += " ⚠️"
        display.append(f"{base} - {short}")

    return display
