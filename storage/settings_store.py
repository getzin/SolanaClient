# storage/settings_store.py

import json
import os
from dataclasses import dataclass, asdict

from config import SETTINGS_FILE_PATH, DEFAULT_RPC_ENDPOINT


@dataclass
class AppSettings:
    """
    App-level settings persisted locally.
    """
    rpc_endpoint: str = DEFAULT_RPC_ENDPOINT
    cluster: str = "devnet"
    explorer_base_url: str | None = None
    default_airdrop_amount_sol: float = 1.0


class SettingsStore:
    """
    Loads and saves AppSettings to JSON.
    """

    def __init__(self, file_path: str = SETTINGS_FILE_PATH):
        self._file_path = file_path

    # -------------------------------------------------------------------------
    def load(self) -> AppSettings:
        if not os.path.exists(self._file_path):
            return AppSettings()

        with open(self._file_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        return AppSettings(
            rpc_endpoint=raw.get("rpc_endpoint", DEFAULT_RPC_ENDPOINT),
            cluster=raw.get("cluster", "devnet"),
            explorer_base_url=raw.get("explorer_base_url"),
            default_airdrop_amount_sol=float(raw.get("default_airdrop_amount_sol", 1.0)),
        )

    # -------------------------------------------------------------------------
    def save(self, settings: AppSettings) -> None:
        directory = os.path.dirname(self._file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(asdict(settings), f, indent=2)
