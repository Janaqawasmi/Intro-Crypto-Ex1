from .utils import BlockHash, PublicKey, TxID, GENESIS_BLOCK_PREV, verify, Signature
from .transaction import Transaction
from .block import Block
from typing import List, Dict


class Bank:
    def __init__(self) -> None:
        """Creates a bank with an empty blockchain and an empty mempool."""
        # pending transactions that are not yet in a block
        self._mempool: List[Transaction] = []
        # mapping from block hash to Block object
        self._blocks: Dict[BlockHash, Block] = {}
        # ordered list of block hashes (our chain)
        self._chain: List[BlockHash] = []
        # UTXO set: txid -> Transaction (unspent outputs)
        self._utxo: Dict[TxID, Transaction] = {}
        # hash of the last block; before first block we use GENESIS_BLOCK_PREV
        self._latest_hash: BlockHash = GENESIS_BLOCK_PREV

    def add_transaction_to_mempool(self, transaction: Transaction) -> bool:
        """
        This function inserts the given transaction to the mempool.
        It will return False iff one of the following conditions hold:
        (i) the transaction is invalid (the signature fails)
        (ii) the source doesn't have the coin that he tries to spend
        (iii) there is contradicting tx in the mempool.
        (iv) there is no input (i.e., this is an attempt to create money from nothing)
        """
        # (iv) normal users cannot create money
        if transaction.input is None:
            return False

        # reject exact duplicates
        if transaction in self._mempool:
            return False

        # (iii) conflicting tx: same input already in mempool
        for tx in self._mempool:
            if tx.input == transaction.input:
                return False

        # (ii) referenced coin must exist in UTXO
        prev_tx = self._utxo.get(transaction.input)
        if prev_tx is None:
            return False

        # (i) verify signature using owner of that coin
        msg = bytes(transaction.output) + bytes(transaction.input)
        if not verify(msg, transaction.signature, prev_tx.output):
            return False

        self._mempool.append(transaction)
        return True

    def end_day(self, limit: int = 10) -> BlockHash:
        """
        This function tells the bank that the day ended,
        and that the first `limit` transactions in the mempool should be committed to the blockchain.
        If there are fewer than 'limit' transactions in the mempool, a smaller block is created.
        If there are no transactions, an empty block is created. The hash of the block is returned.
        """
        txs = self._mempool[:limit]

        block = Block(self._latest_hash, txs)
        block_hash = block.get_block_hash()

        # add block to chain
        self._blocks[block_hash] = block
        self._chain.append(block_hash)
        self._latest_hash = block_hash

        # update UTXO
        for tx in txs:
            if tx.input is not None:
                self._utxo.pop(tx.input, None)  # spent
            self._utxo[tx.get_txid()] = tx     # new coin

        # remove committed txs from mempool
        self._mempool = self._mempool[len(txs):]

        return block_hash

    def get_block(self, block_hash: BlockHash) -> Block:
        """
        This function returns a block object given its hash. If the block doesnt exist, an exception is thrown..
        """
        return self._blocks[block_hash]

    def get_latest_hash(self) -> BlockHash:
        """
        This function returns the hash of the last Block that was created by the bank.
        """
        return self._latest_hash

    def get_mempool(self) -> List[Transaction]:
        """
        This function returns the list of transactions that didn't enter any block yet.
        """
        return list(self._mempool)

    def get_utxo(self) -> List[Transaction]:
        """
        This function returns the list of unspent transactions.
        """
        return list(self._utxo.values())

    def create_money(self, target: PublicKey) -> None:
        """
        This function inserts a transaction into the mempool that creates a single coin out of thin air. Instead of a signature,
        this transaction includes a random string of 48 bytes (so that every two creation transactions are different).
        This function is a secret function that only the bank can use (currently for tests, and will make sense in a later exercise).
        """
        import secrets
        random_sig = Signature(secrets.token_bytes(48))
        tx = Transaction(output=target, input=None, signature=random_sig)
        # Insert directly into mempool, bypassing add_transaction_to_mempool checks.
        self._mempool.append(tx)
