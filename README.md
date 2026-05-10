# 📘 Solana Dev Toolkit — Full App

A multi-page **Solana developer wallet & toolbox**, built with:

- **Python 3.11+**
- **Streamlit** (UI)
- **solders** (keypairs, pubkeys, transaction signing)
- **solana-py 0.30.2** (RPC client)
- **SPL Token client**
- **cryptography** (AES-256 + Scrypt encryption)

⚠️ **DEVNET / TESTING ONLY**
This application is **not intended for mainnet funds or production use**.

---

## 🚀 Features Overview

### 1️⃣ Wallet Manager (`01_Wallet_Manager.py`)
Create and manage encrypted wallets:

- Create new wallets (12 / 24 word mnemonics)
- Restore wallets from mnemonic
- Rename wallets
- Delete wallets (explicit confirmation required)
- Backup verification (full phrase check)
- Mnemonic shown only during creation (with safety stop)

---

### 2️⃣ Wallet Actions (`02_Wallet_Actions.py`)
Interact with an unlocked wallet:

- Unlock encrypted wallet files
- Display SOL balance
- View wallet on Solana Explorer
- Request Devnet airdrops
- Send SOL transfers (supports optional on-chain memo)

---

### 🪙 Tokens Page (`03_Tokens.py`)
SPL token tooling:

- Create new SPL token mints
- Create / get Associated Token Accounts (ATA)
- Mint tokens
- Transfer tokens
- Burn tokens
- View token balances for the active wallet

---

### 📦 Batch Transactions (`04_Batch.py`)
Batch SOL transfers into a single transaction:

- Build multiple SOL transfer instructions
- Optional per-transfer memo support
- Send as **one combined transaction**
- View transaction signature and Explorer link

---

### 🛠 DevTools (`05_DevTools.py`)
Low-level developer utilities:

- Account info lookup
- Rent-exemption calculator
- Raw RPC request interface

---

### ⚙️ Settings (`06_Settings.py`)
Configure global app behavior:

- Cluster selection:
  - devnet
  - testnet
  - mainnet-beta
- Custom RPC endpoint override
- Settings automatically persisted

---

## 📁 Project Structure

core/
  __init__.py          — Core package marker
  batch_builder.py     — Batched transaction builder
  encryption.py        — AES-256 + Scrypt encryption helpers
  keypair_manager.py   — Wallet loading / saving / decryption
  rpc_client.py        — Safe RPC wrapper around solana-py
  solana_service.py    — SOL balance, transfers, airdrops, rent
  spl_service.py       — SPL token minting & token operations
  utils.py             — Lamports ↔ SOL helpers, explorer URLs

storage/
  __init__.py          — Storage package marker
  secure_store.py      — Encrypted keypair storage
  settings_store.py    — Persisted app settings
  wallet_helpers.py    — Wallet index, naming, sorting
  wallets/             — Runtime wallet files (generated at runtime)
    index.json         — Wallet index (generated)

app/
  __init__.py          — App package marker
  main.py              — Streamlit entrypoint
  wallet_context.py    — Global wallet selection & unlock logic
  components/
    layout.py          — Shared UI helpers
  pages/
    01_Wallet_Manager.py
    02_Wallet_Actions.py
    03_Tokens.py
    04_Batch.py
    05_DevTools.py
    06_Settings.py

config.py              — App constants (incl. airdrop providers, explorer helpers)
requirements.txt       — Python dependencies
run.py                 — App launcher (starts Streamlit)

tests/
  __init__.py          — Tests package marker
  test_env.py          — Environment & import sanity checks

---

## ▶️ Running the App

Create and activate a virtual environment, then install dependencies:

  pip install -r requirements.txt

Start the Streamlit application:

  python run.py

This launches the full multi-page Solana developer toolkit.

---

## 🧪 Tests

Run the environment sanity test:

  python -m tests.test_env

This verifies:

- Python version compatibility
- Core module imports
- RPC / Streamlit dependencies
- Environment correctness

---

## 🔐 Security Notes

- Wallets are encrypted using **AES-256 + Scrypt**
- Recovery phrases are **never stored on disk**
- Only encrypted private keys are persisted
- Wallet deletion requires explicit confirmation
- Always back up your mnemonic securely
- Recommended usage is **devnet / testnet only**

---

## 📜 License / Disclaimer

This project is provided for **educational and development use only**.

- No warranty is provided
- Use at your own risk
- Not intended for production or mainnet financial usage
