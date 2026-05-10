# core/keypair_manager.py

from __future__ import annotations
from dataclasses import dataclass
from solders.keypair import Keypair
from storage.secure_store import SecureStore


@dataclass
class WalletInfo:
    pubkey: str
    created_at: str | None = None
    path: str | None = None


class KeypairManager:
    """
    Loads, creates, exports encrypted keypairs.
    """

    def __init__(self, wallet_file_path: str, passphrase: str):
        self._store = SecureStore(wallet_file_path, passphrase)
        self._keypair: Keypair | None = None

    # ------------------------------------------------------------------
    def create_new(self) -> Keypair:
        kp = Keypair()
        self._store.save_keypair(kp)
        self._keypair = kp
        return kp

    # ------------------------------------------------------------------
    def load(self) -> Keypair:
        kp = self._store.load_keypair()
        self._keypair = kp
        return kp

    # ------------------------------------------------------------------
    def get_wallet_info(self) -> WalletInfo | None:
        meta = self._store.get_metadata()
        if not meta:
            return None
        return WalletInfo(
            pubkey=meta["pubkey"],
            created_at=meta["created_at"],
            path=self._store._file_path,
        )

    # ------------------------------------------------------------------
    @property
    def keypair(self) -> Keypair:
        if self._keypair is None:
            raise RuntimeError("Keypair not loaded.")
        return self._keypair

    @property
    def pubkey(self):
        return self.keypair.pubkey()

    # ------------------------------------------------------------------
    def export_secret_bytes(self) -> bytes:
        return bytes(self.keypair)

    def export_secret_hex(self) -> str:
        return self.export_secret_bytes().hex()
