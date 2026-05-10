# core/spl_service.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from solders.keypair import Keypair
from solders.pubkey import Pubkey

from solana.transaction import Transaction

from core.rpc_client import RPCClient

from spl.token.constants import TOKEN_PROGRAM_ID
from spl.token.client import Token
from spl.token.instructions import (
    get_associated_token_address,
    create_associated_token_account,
)


@dataclass
class TokenInfo:
    mint: str
    decimals: int
    supply: int


@dataclass
class TokenAccountInfo:
    address: str
    mint: str
    owner: str
    amount: int
    decimals: int


class SPLService:
    """
    SPL helpers that avoid solana-py version traps.

    Key rules:
    - DO NOT call rpc.raw._provider.make_request (unstable between versions)
    - DO NOT rely on jsonParsed being returned
    - Use only public Client methods and normalize responses defensively
    """

    def __init__(self, rpc: RPCClient, payer: Keypair):
        self._rpc = rpc
        self._payer = payer

    # ---------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------
    def _as_token_client(self, mint: Pubkey) -> Token:
        return Token(
            conn=self._rpc.raw,
            pubkey=mint,
            program_id=TOKEN_PROGRAM_ID,
            payer=self._payer,
        )

    @staticmethod
    def _get_attr(obj: Any, name: str, default: Any = None) -> Any:
        try:
            return getattr(obj, name)
        except Exception:
            return default

    @staticmethod
    def _as_dict(obj: Any) -> dict:
        if isinstance(obj, dict):
            return obj
        if obj is None:
            return {}
        # common solana-py responses expose __dict__ with useful fields
        d = getattr(obj, "__dict__", None)
        return d if isinstance(d, dict) else {}

    @staticmethod
    def _safe_int(x: Any, default: int = 0) -> int:
        try:
            return int(x)
        except Exception:
            return default

    # ---------------------------------------------------------
    # Mint creation
    # ---------------------------------------------------------
    def create_mint(
        self,
        decimals: int = 9,
        mint_authority: Pubkey | None = None,
        freeze_authority: Pubkey | None = None,
    ) -> Pubkey:
        mint_authority = mint_authority or self._payer.pubkey()
        freeze_auth = freeze_authority or mint_authority

        token = Token.create_mint(
            conn=self._rpc.raw,
            payer=self._payer,
            mint_authority=mint_authority,
            decimals=decimals,
            program_id=TOKEN_PROGRAM_ID,
            freeze_authority=freeze_auth,
        )
        return token.pubkey

    # ---------------------------------------------------------
    # Associated Token Accounts (ATA)
    # ---------------------------------------------------------
    def get_or_create_ata(self, mint: Pubkey, owner: Pubkey | None = None) -> Pubkey:
        owner = owner or self._payer.pubkey()
        ata = get_associated_token_address(owner, mint)

        # Check existence (robust across response shapes)
        resp = self._rpc.raw.get_account_info(ata)
        value = self._get_attr(resp, "value", None)
        if value is not None:
            return ata

        # Create ATA (idempotent on-chain; will fail if already exists, but we pre-checked)
        ix = create_associated_token_account(
            payer=self._payer.pubkey(),
            owner=owner,
            mint=mint,
        )
        tx = Transaction().add(ix)
        self._rpc.raw.send_transaction(tx, self._payer)

        return ata

    # ---------------------------------------------------------
    # Mint / Burn / Transfer
    # ---------------------------------------------------------
    def mint_to(self, mint: Pubkey, dest_ata: Pubkey, amount: int) -> str:
        token = self._as_token_client(mint)
        resp = token.mint_to(dest_ata, self._payer, amount)

        # Normalize all possible return types to a base58 signature string
        if resp is None:
            raise RuntimeError("Mint failed: no response")

        # solders Signature
        if hasattr(resp, "to_string"):
            return resp.to_string()

        # solana-py SendTransactionResp
        if hasattr(resp, "value"):
            return str(resp.value)

        # fallback
        return str(resp)


    def burn(self, mint: Pubkey, owner_ata: Pubkey, amount: int) -> str:
        token = self._as_token_client(mint)
        sig = token.burn(owner_ata, self._payer, amount)
        return str(sig)

    def transfer(self, mint: Pubkey, source_ata: Pubkey, dest_ata: Pubkey, amount: int) -> str:
        token = self._as_token_client(mint)
        sig = token.transfer(source_ata, dest_ata, self._payer, amount)
        return str(sig)

    # ---------------------------------------------------------
    # Read-only helpers
    # ---------------------------------------------------------
    def get_token_accounts_for_owner(self, owner: Pubkey) -> list[TokenAccountInfo]:
        """
        Returns SPL token accounts owned by `owner`.

        Important:
        - Some solana-py versions return jsonParsed automatically, some return base64 bytes.
        - This function handles both:
            - parsed dict style: item.account.data.parsed["info"]
            - dict style: item["account"]["data"]["parsed"]["info"]
        - If parsing isn't available, that account is skipped (no crash).
        """
        resp = self._rpc.get_token_accounts_by_owner_parsed(owner)

        # resp might be a solders response with .value, or a dict-like
        value = self._get_attr(resp, "value", None)
        if value is None:
            # try dict response
            d = self._as_dict(resp)
            value = d.get("value") or []
        if value is None:
            return []

        out: list[TokenAccountInfo] = []

        for item in value:
            # Normalize pubkey string
            pubkey_str: Optional[str] = None

            # item could be an object with .pubkey
            pubkey_obj = self._get_attr(item, "pubkey", None)
            if pubkey_obj is not None:
                pubkey_str = str(pubkey_obj)
            else:
                # or dict with 'pubkey'
                if isinstance(item, dict):
                    pubkey_str = str(item.get("pubkey", "")) or None

            # Normalize "account" container
            account_obj = self._get_attr(item, "account", None)
            account_dict = self._as_dict(account_obj) if account_obj is not None else (item.get("account") if isinstance(item, dict) else None)
            if account_dict is None:
                account_dict = {}

            # Try the parsed path (object-style)
            parsed_info: Any = None
            try:
                # object-style: item.account.data.parsed["info"]
                data_obj = self._get_attr(account_obj, "data", None)
                parsed_obj = self._get_attr(data_obj, "parsed", None)
                if parsed_obj is not None and isinstance(parsed_obj, dict):
                    parsed_info = parsed_obj.get("info")
                elif isinstance(parsed_obj, Any) and hasattr(parsed_obj, "__getitem__"):
                    # sometimes parsed_obj behaves dict-like
                    try:
                        parsed_info = parsed_obj["info"]
                    except Exception:
                        parsed_info = None
            except Exception:
                parsed_info = None

            # Try dict-style parsed path: item["account"]["data"]["parsed"]["info"]
            if parsed_info is None and isinstance(account_dict, dict):
                data_field = account_dict.get("data")
                if isinstance(data_field, dict):
                    parsed_field = data_field.get("parsed")
                    if isinstance(parsed_field, dict):
                        parsed_info = parsed_field.get("info")

            # If we still have no parsed info, we cannot reliably read mint/amount without decoding base64.
            # Keep it stable: skip silently.
            if not isinstance(parsed_info, dict):
                continue

            mint = str(parsed_info.get("mint", ""))
            owner_str = str(parsed_info.get("owner", ""))

            token_amount = parsed_info.get("tokenAmount", {})
            if not isinstance(token_amount, dict):
                token_amount = {}

            amount_str = token_amount.get("amount", "0")
            decimals = self._safe_int(token_amount.get("decimals", 0), 0)

            out.append(
                TokenAccountInfo(
                    address=str(pubkey_str or ""),
                    mint=mint,
                    owner=owner_str,
                    amount=self._safe_int(amount_str, 0),
                    decimals=decimals,
                )
            )

        return out
