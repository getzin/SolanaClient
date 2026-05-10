# core/utils.py

from __future__ import annotations

from urllib.parse import urlencode
from solders.pubkey import Pubkey

from config import LAMPORTS_PER_SOL, EXPLORER_BASE_URL


# -------------------------------------------------------------------------
# Amount helpers
# -------------------------------------------------------------------------
def sol_to_lamports(amount_sol: float) -> int:
    return int(amount_sol * LAMPORTS_PER_SOL)


def lamports_to_sol(lamports: int | float) -> float:
    return float(lamports) / LAMPORTS_PER_SOL


# -------------------------------------------------------------------------
# Pubkey helpers
# -------------------------------------------------------------------------
def parse_pubkey(raw: str) -> Pubkey:
    """Parse a base58 pubkey string into a Pubkey."""
    try:
        return Pubkey.from_string(raw.strip())
    except Exception as e:
        raise ValueError(f"Invalid public key: {raw}") from e


# -------------------------------------------------------------------------
# Explorer URLs
# -------------------------------------------------------------------------
def explorer_tx_url(signature: str, cluster: str | None = "devnet") -> str:
    params = {}
    if cluster and cluster != "mainnet-beta":
        params["cluster"] = cluster
    query = f"?{urlencode(params)}" if params else ""
    return f"{EXPLORER_BASE_URL}/tx/{signature}{query}"


def explorer_address_url(address: str, cluster: str | None = "devnet") -> str:
    params = {}
    if cluster and cluster != "mainnet-beta":
        params["cluster"] = cluster
    query = f"?{urlencode(params)}" if params else ""
    return f"{EXPLORER_BASE_URL}/address/{address}{query}"
