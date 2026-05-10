# core/rpc_client.py

from __future__ import annotations

from typing import Any

from solana.rpc.api import Client
from solana.rpc.types import TxOpts, TokenAccountOpts
from solders.pubkey import Pubkey
from solders.signature import Signature
from solders.hash import Hash
from solana.rpc.types import TokenAccountOpts
from spl.token.constants import TOKEN_PROGRAM_ID


class RPCClient:
    """
    Thin wrapper around solana.rpc.api.Client so the rest of the app depends
    on this interface and not directly on the raw client.
    """

    def __init__(self, endpoint: str):
        self._client = Client(endpoint)

    # ------------------------------------------------------------------
    @property
    def raw(self) -> Client:
        return self._client

    # ------------------------------------------------------------------
    # Basic SOL operations
    # ------------------------------------------------------------------
    def get_balance(self, pubkey: Pubkey) -> int:
        resp = self._client.get_balance(pubkey)
        return resp.value

    def request_airdrop(self, pubkey: Pubkey, lamports: int) -> Signature:
        resp = self._client.request_airdrop(pubkey, lamports)
        return resp.value

    def get_latest_blockhash(self) -> Hash:
        resp = self._client.get_latest_blockhash()
        bh = resp.value.blockhash

        if isinstance(bh, Hash):
            return bh

        return Hash.from_string(str(bh))

    def send_raw_transaction(
        self,
        tx_bytes: bytes,
        skip_preflight: bool = False,
        max_retries: int | None = None,
    ) -> Signature:
        opts = TxOpts(skip_preflight=skip_preflight, max_retries=max_retries)
        resp = self._client.send_raw_transaction(tx_bytes, opts=opts)
        return resp.value

    # ------------------------------------------------------------------
    # Rent / account info
    # ------------------------------------------------------------------
    def get_minimum_balance_for_rent_exemption(self, data_len: int) -> int:
        return self._client.get_minimum_balance_for_rent_exemption(data_len)

    def get_account_info(self, pubkey: Pubkey) -> Any:
        return self._client.get_account_info(pubkey)

    # ------------------------------------------------------------------
    # SPL Token helpers
    # ------------------------------------------------------------------
    def get_token_accounts_by_owner(
        self,
        owner: Pubkey,
        program_id: Pubkey | None = None,
        mint: Pubkey | None = None,
    ) -> Any:
        if program_id:
            opts = TokenAccountOpts(program_id=program_id)
            return self._client.get_token_accounts_by_owner(owner, opts)

        if mint:
            opts = TokenAccountOpts(mint=mint)
            return self._client.get_token_accounts_by_owner(owner, opts)

        raise ValueError("Either program_id or mint must be provided.")

    def get_token_accounts_by_owner_parsed(self, owner: Pubkey):
        """
        Uses solana-py's native jsonParsed endpoint.
        This avoids encoding bugs and solders enum errors.
        """
        return self._client.get_token_accounts_by_owner_json_parsed(
            owner,
            TokenAccountOpts(program_id=TOKEN_PROGRAM_ID),
        )