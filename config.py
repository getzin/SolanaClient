# config.py

"""
Global configuration for the Solana Dev Toolkit (full app).
"""

import os

# ===========================
# Wallet storage architecture
# ===========================

# Directory where ALL wallets are stored
WALLET_DIR = "storage/wallets"
os.makedirs(WALLET_DIR, exist_ok=True)

# Registry containing list of wallet metadata
WALLET_REGISTRY_PATH = os.path.join(WALLET_DIR, "registry.json")

# ===========================
# App settings
# ===========================

SETTINGS_FILE_PATH = "storage/settings.json"

DEFAULT_RPC_ENDPOINT = "https://api.devnet.solana.com"

LAMPORTS_PER_SOL = 1_000_000_000

EXPLORER_BASE_URL = "https://explorer.solana.com"

# Faucet providers
AIRDROP_PROVIDERS = {
    "Solana Devnet (API)": "https://api.devnet.solana.com",
    "GenesysGo Devnet": "https://devnet.genesysgo.net",
    "Triton RPC Devnet": "https://devnet.rpcpool.com",
    "Official Test Devnet RPC": "https://api.devnet.solana.com/?airdrop",
}
