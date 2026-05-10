from __future__ import annotations

from dataclasses import dataclass
from typing import List

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solders.system_program import transfer, TransferParams
from solders.instruction import Instruction
from solders.hash import Hash
from solders.signature import Signature

from core.rpc_client import RPCClient
from core import utils


# -------------------------------------------------------------------------
# Memo program (official Solana memo program)
# -------------------------------------------------------------------------
MEMO_PROGRAM_ID = Pubkey.from_string(
    "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
)


def memo_instruction(text: str) -> Instruction:
    return Instruction(
        program_id=MEMO_PROGRAM_ID,
        accounts=[],
        data=text.encode("utf-8"),
    )


# -------------------------------------------------------------------------
@dataclass
class BatchItem:
    description: str
    instruction: Instruction


@dataclass
class BatchResult:
    signature: str
    explorer_url: str | None = None


class BatchBuilder:
    """
    Build up a list of Instructions and send them as a single transaction.

    Supports:
    - multiple SOL transfers
    - memos (on-chain notes)
    - extensible instruction batching
    """

    def __init__(self, rpc: RPCClient, payer: Keypair, cluster: str = "devnet"):
        self._rpc = rpc
        self._payer = payer
        self._cluster = cluster
        self._items: List[BatchItem] = []

    # -------------------------------------------------------------------------
    @property
    def items(self) -> list[BatchItem]:
        return self._items

    def clear(self) -> None:
        self._items.clear()

    # -------------------------------------------------------------------------
    # Add helpers
    # -------------------------------------------------------------------------
    def add_sol_transfer(self, to_addr: str, amount_sol: float, note: str = ""):
        to_pub = utils.parse_pubkey(to_addr)
        lamports = utils.sol_to_lamports(amount_sol)

        # Optional memo FIRST (best practice)
        if note.strip():
            self._items.append(
                BatchItem(
                    description=f"Memo: {note}",
                    instruction=memo_instruction(note),
                )
            )

        ix = transfer(
            TransferParams(
                from_pubkey=self._payer.pubkey(),
                to_pubkey=to_pub,
                lamports=lamports,
            )
        )

        desc = f"Transfer {amount_sol} SOL to {to_addr}"
        self._items.append(BatchItem(description=desc, instruction=ix))

    def add_instruction(self, instruction: Instruction, description: str):
        self._items.append(BatchItem(description=description, instruction=instruction))

    # -------------------------------------------------------------------------
    # Build & send
    # -------------------------------------------------------------------------
    def build_transaction(self) -> Transaction:
        if not self._items:
            raise RuntimeError("No instructions in batch.")

        blockhash: Hash = self._rpc.get_latest_blockhash()
        instructions = [item.instruction for item in self._items]

        tx = Transaction.new_signed_with_payer(
            instructions,
            self._payer.pubkey(),
            [self._payer],
            blockhash,
        )
        return tx

    def send(self) -> BatchResult:
        tx = self.build_transaction()
        sig: Signature = self._rpc.send_raw_transaction(bytes(tx))
        sig_str = str(sig)

        return BatchResult(
            signature=sig_str,
            explorer_url=utils.explorer_tx_url(sig_str, self._cluster),
        )
