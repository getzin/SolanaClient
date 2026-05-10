# storage/secure_store.py

import json
import os
from datetime import datetime, timezone

from solders.keypair import Keypair
from core.encryption import EncryptionHelper


class SecureStore:
    """
    Handles encrypted persistence of a Keypair to disk.
    """

    def __init__(self, file_path: str, passphrase: str):
        self._file_path = file_path
        self._enc = EncryptionHelper(passphrase)

    # ----------------------------------------------------------------------
    def save_keypair(self, keypair: Keypair) -> None:
        raw_bytes = bytes(keypair)
        encrypted = self._enc.encrypt(raw_bytes)

        record = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "pubkey": str(keypair.pubkey()),
            "encrypted": encrypted,
        }

        os.makedirs(os.path.dirname(self._file_path), exist_ok=True)

        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2)

    # ----------------------------------------------------------------------
    def load_keypair(self) -> Keypair:
        if not os.path.exists(self._file_path):
            raise FileNotFoundError(f"No keypair file found at {self._file_path}")

        with open(self._file_path, "r", encoding="utf-8") as f:
            record = json.load(f)

        raw = self._enc.decrypt(record["encrypted"])
        return Keypair.from_bytes(raw)

    # ----------------------------------------------------------------------
    def get_metadata(self) -> dict | None:
        if not os.path.exists(self._file_path):
            return None

        with open(self._file_path, "r", encoding="utf-8") as f:
            record = json.load(f)

        return {
            "pubkey": record.get("pubkey"),
            "created_at": record.get("created_at"),
        }
