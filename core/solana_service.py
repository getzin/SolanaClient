from __future__ import annotations
from dataclasses import dataclass

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.system_program import transfer, TransferParams
from solders.signature import Signature
from solders.instruction import Instruction
from solders.signature import Signature

from core.rpc_client import RPCClient
from core import utils

# Official Memo program (SPL Memo)
MEMO_PROGRAM_ID = Pubkey.from_string(
    "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
)


@dataclass
class SolTransferResult:
    signature: str
    explorer_url: str | None = None


class SolanaService:
    """
    High-level SOL operations:
    - get balance
    - airdrop
    - send SOL (with optional memo)
    """

    def __init__(self, rpc: RPCClient, keypair: Keypair, cluster: str = "devnet"):
        self._rpc = rpc
        self._kp = keypair
        self._cluster = cluster

    # ------------------------------------------------------------------
    @property
    def pubkey(self) -> Pubkey:
        return self._kp.pubkey()

    # ------------------------------------------------------------------
    # Balance
    # ------------------------------------------------------------------
    def get_balance_lamports(self) -> int:
        return self._rpc.get_balance(self.pubkey)

    def get_balance_sol(self) -> float:
        return utils.lamports_to_sol(self.get_balance_lamports())

    # ------------------------------------------------------------------
    # Airdrop
    # ------------------------------------------------------------------

    def request_airdrop_sol(
        self,
        amount_sol: float,
        faucet_url: str | None = None,
    ) -> SolTransferResult:
        if amount_sol <= 0:
            raise ValueError("Amount must be greater than 0.")

        lamports = utils.sol_to_lamports(amount_sol)
        client = RPCClient(faucet_url) if faucet_url else self._rpc

        result = client.request_airdrop(self.pubkey, lamports)

        # ---- IMPORTANT FIX ----
        if not isinstance(result, Signature):
            # solders returns structured error objects
            raise RuntimeError(f"Airdrop RPC failed: {result}")

        sig_str = str(result)

        return SolTransferResult(
            signature=sig_str,
            explorer_url=utils.explorer_tx_url(sig_str, self._cluster),
        )


    # ------------------------------------------------------------------
    # Send SOL (WITH MEMO)
    # ------------------------------------------------------------------
    def send_sol(
        self,
        to_address: str,
        amount_sol: float,
        memo: str = "",
    ) -> SolTransferResult:
        if amount_sol <= 0:
            raise ValueError("Amount must be greater than 0.")

        to_pubkey = utils.parse_pubkey(to_address)
        lamports = utils.sol_to_lamports(amount_sol)
        blockhash = self._rpc.get_latest_blockhash()

        instructions: list[Instruction] = []

        # SOL transfer
        instructions.append(
            transfer(
                TransferParams(
                    from_pubkey=self.pubkey,
                    to_pubkey=to_pubkey,
                    lamports=lamports,
                )
            )
        )

        # Optional on-chain memo
        if memo.strip():
            instructions.append(
                Instruction(
                    program_id=MEMO_PROGRAM_ID,
                    accounts=[],
                    data=memo.encode("utf-8"),
                )
            )

        tx = Transaction.new_signed_with_payer(
            instructions,
            self.pubkey,
            [self._kp],
            blockhash,
        )

        sig: Signature = self._rpc.send_raw_transaction(bytes(tx))
        sig_str = str(sig)

        return SolTransferResult(
            signature=sig_str,
            explorer_url=utils.explorer_tx_url(sig_str, self._cluster),
        )
