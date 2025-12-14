from .utils import *
from .transaction import Transaction
from .bank import Bank
from typing import Optional, Dict, Set


class Wallet:
    def __init__(self) -> None:
        """This function generates a new wallet with a new private key."""
        self._priv_key, self._pub_key = gen_keys()
        # coins (UTXOs) this wallet owns: txid -> Transaction
        self._owned_outputs: Dict[TxID, Transaction] = {}
        # txids that we already used to create a transaction (but not yet in a block)
        self._frozen: Set[TxID] = set()
        # index of last block processed in the bank's chain
        self._last_block_index: int = -1

    def update(self, bank: Bank) -> None:
        """
        This function updates the balance allocated to this wallet by querying the bank.
        Don't read all of the bank's utxo, but rather process the blocks since the last update one at a time.
        For this exercise, there is no need to validate all transactions in the block.
        """
        # We use the bank's internal ordered list of block hashes.
        chain = getattr(bank, "_chain", [])
        for idx in range(self._last_block_index + 1, len(chain)):
            block_hash = chain[idx]
            block = bank.get_block(block_hash)
            for tx in block.get_transactions():
                # If tx creates a coin for us
                if tx.output == self._pub_key:
                    self._owned_outputs[tx.get_txid()] = tx
                # If tx spends one of our coins
                if tx.input is not None and tx.input in self._owned_outputs:
                    self._owned_outputs.pop(tx.input, None)
                    self._frozen.discard(tx.input)
            self._last_block_index = idx

    def create_transaction(self, target: PublicKey) -> Optional[Transaction]:
        """
        This function returns a signed transaction that moves an unspent coin to the target.
        It chooses the coin based on the unspent coins that this wallet had since the last update.
        If the wallet already spent a specific coin, but that transaction wasn't confirmed by the
        bank just yet (it still wasn't included in a block) then the wallet  should'nt spend it again
        until unfreeze_all() is called. The method returns None if there are no unspent outputs that can be used.
        """
        chosen_txid: Optional[TxID] = None
        for txid in self._owned_outputs.keys():
            if txid not in self._frozen:
                chosen_txid = txid
                break

        if chosen_txid is None:
            return None

        # sign: message = target || chosen_txid (same as Bank uses for verification)
        msg = bytes(target) + bytes(chosen_txid)
        signature = sign(msg, self._priv_key)
        tx = Transaction(output=target, input=chosen_txid, signature=signature)

        # prevent this coin from being reused until unfreeze_all()
        self._frozen.add(chosen_txid)
        return tx

    def unfreeze_all(self) -> None:
        """
        Allows the wallet to try to re-spend outputs that it created transactions for (unless these outputs made it into the blockchain).
        """
        self._frozen.clear()

    def get_balance(self) -> int:
        """
        This function returns the number of coins that this wallet has.
        It will return the balance according to information gained when update() was last called.
        Coins that the wallet owned and sent away will still be considered as part of the balance until the spending
        transaction is in the blockchain.
        """
        # We keep coins in _owned_outputs until their spending tx is confirmed in a block,
        # so balance behaves exactly as described.
        return len(self._owned_outputs)

    def get_address(self) -> PublicKey:
        """
        This function returns the public address of this wallet (see the utils module for generating keys).
        """
        return self._pub_key
