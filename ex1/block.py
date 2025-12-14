from .utils import BlockHash
from .transaction import Transaction
from typing import List
import hashlib


class Block:
    """A block in the blockchain.

    Each block contains a list of transactions and the hash of the previous
    block in the chain. The block hash is the SHA256 digest of the previous
    block hash concatenated with the identifiers of all transactions in the
    block (in order).
    """

    def __init__(self, prev_block_hash: BlockHash, transactions: List[Transaction]) -> None:
        self._prev_block_hash: BlockHash = prev_block_hash
        # copy so no one can change our internal list from outside
        self._transactions: List[Transaction] = list(transactions)

        data = bytes(prev_block_hash)
        for tx in self._transactions:
            data += bytes(tx.get_txid())
        self._block_hash: BlockHash = BlockHash(hashlib.sha256(data).digest())

    def get_block_hash(self) -> BlockHash:
        """returns hash of this block"""
        return self._block_hash

    def get_transactions(self) -> List[Transaction]:
        """returns the list of transactions in this block."""
        return list(self._transactions)

    def get_prev_block_hash(self) -> BlockHash:
        """Gets the hash of the previous block in the chain"""
        return self._prev_block_hash
