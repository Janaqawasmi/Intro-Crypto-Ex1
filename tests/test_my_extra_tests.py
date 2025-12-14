from ex1 import *
from ex1 import Wallet, Bank, GENESIS_BLOCK_PREV


def test_block(bank: Bank, alice_coin: Transaction) -> None:
    hash1 = bank.get_latest_hash()
    block = bank.get_block(hash1)
    assert len(block.get_transactions()) == 1
    assert block.get_prev_block_hash() == GENESIS_BLOCK_PREV

    bank.end_day()

    hash2 = bank.get_latest_hash()
    block2 = bank.get_block(hash2)
    assert len(block2.get_transactions()) == 0
    assert block2.get_prev_block_hash() == hash1


def test_create_money_happy_flow(bank: Bank, alice: Wallet, bob: Wallet, alice_coin: Transaction) -> None:
    alice.update(bank)
    bob.update(bank)
    assert alice.get_balance() == 1
    assert bob.get_balance() == 0
    utxo = bank.get_utxo()
    assert len(utxo) == 1
    assert utxo[0].output == alice.get_address()


def test_transaction_happy_flow(bank: Bank, alice: Wallet, bob: Wallet,
                                alice_coin: Transaction) -> None:
    tx = alice.create_transaction(bob.get_address())
    assert tx is not None
    assert bank.add_transaction_to_mempool(tx)
    assert bank.get_mempool() == [tx]
    bank.end_day(limit=1)
    alice.update(bank)
    bob.update(bank)
    assert alice.get_balance() == 0
    assert bob.get_balance() == 1
    assert not bank.get_mempool()
    assert bank.get_utxo()[0].output == bob.get_address()
    assert tx == bank.get_block(bank.get_latest_hash()).get_transactions()[0]


def test_re_transmit_the_same_transaction(bank: Bank, alice: Wallet, bob: Wallet,
                                          alice_coin: Transaction) -> None:
    tx = alice.create_transaction(bob.get_address())
    assert tx is not None
    assert bank.add_transaction_to_mempool(tx)
    assert not bank.add_transaction_to_mempool(tx)
    assert bank.get_mempool() == [tx]


def test_spend_coin_not_mine(bank2: Bank, alice: Wallet, bob: Wallet, alice_coin: Transaction) -> None:
    tx = alice.create_transaction(bob.get_address())
    assert tx is not None
    assert not bank2.add_transaction_to_mempool(tx)
    assert not bank2.get_mempool()


def test_change_output_of_signed_transaction(bank: Bank, alice: Wallet, bob: Wallet, charlie: Wallet,
                                             alice_coin: Transaction) -> None:
    tx = alice.create_transaction(bob.get_address())
    assert tx is not None
    tx = Transaction(output=charlie.get_address(),
                     input=tx.input, signature=tx.signature)
    assert not bank.add_transaction_to_mempool(tx)
    assert not bank.get_mempool()
    bank.end_day()
    alice.update(bank)
    bob.update(bank)
    assert alice.get_balance() == 1
    assert bob.get_balance() == 0
    assert charlie.get_balance() == 0


def test_change_coin_of_signed_transaction(bank: Bank, alice: Wallet, bob: Wallet, charlie: Wallet,
                                           alice_coin: Transaction) -> None:
    tx = alice.create_transaction(bob.get_address())
    assert tx is not None
    bank.add_transaction_to_mempool(tx)
    bank.create_money(bob.get_address())
    bank.end_day()
    alice.update(bank)
    bob.update(bank)
    charlie.update(bank)
    bob_coin1, bob_coin2 = bank.get_utxo()

    tx = bob.create_transaction(charlie.get_address())
    assert tx is not None

    tx2 = Transaction(
        output=tx.output,
        input=bob_coin2.get_txid() if tx.input == bob_coin1.get_txid() else bob_coin1.get_txid(),
        signature=tx.signature
    )
    assert not bank.add_transaction_to_mempool(tx2)
    assert not bank.get_mempool()

    assert bank.add_transaction_to_mempool(tx)
    assert bank.get_mempool()

    bank.end_day()
    alice.update(bank)
    bob.update(bank)
    charlie.update(bank)

    assert alice.get_balance() == 0
    assert bob.get_balance() == 1
    assert charlie.get_balance() == 1


def test_double_spend_fail(bank: Bank, alice: Wallet, bob: Wallet, charlie: Wallet, alice_coin: Transaction) -> None:
    tx1 = alice.create_transaction(bob.get_address())
    assert tx1 is not None

    alice.update(bank)
    alice.unfreeze_all()

    tx2 = alice.create_transaction(charlie.get_address())
    assert tx2 is not None

    assert bank.add_transaction_to_mempool(tx1)
    assert not bank.add_transaction_to_mempool(tx2)
    bank.end_day(limit=2)

    alice.update(bank)
    bob.update(bank)
    charlie.update(bank)

    assert alice.get_balance() == 0
    assert bob.get_balance() == 1
    assert charlie.get_balance() == 0


def test_wallet_cannot_spend_frozen_coin():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx1 = alice.create_transaction(bob.get_address())
    assert tx1 is not None
    assert len(alice._frozen) == 1

    tx2 = alice.create_transaction(bob.get_address())
    assert tx2 is None


def test_unfreeze_allows_respend():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx = alice.create_transaction(bob.get_address())
    assert tx is not None

    alice.unfreeze_all()
    tx2 = alice.create_transaction(bob.get_address())
    assert tx2 is not None


def test_update_processes_only_new_blocks():
    bank = Bank()
    alice = Wallet()

    assert alice._last_seen_block == GENESIS_BLOCK_PREV

    bank.create_money(alice.get_address())
    h1 = bank.end_day()
    alice.update(bank)
    assert alice._last_seen_block == h1

    bank.create_money(alice.get_address())
    h2 = bank.end_day()
    alice.update(bank)
    assert alice._last_seen_block == h2


def test_bank_utxo_consistency():
    bank = Bank()
    alice = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()

    utxo = bank.get_utxo()
    assert len(utxo) == 1
    assert isinstance(utxo[0].get_txid(), bytes)


def test_block_hash_changes_if_order_changes():
    from ex1.block import Block
    from ex1.transaction import Transaction
    from ex1.utils import PublicKey, Signature, BlockHash

    pk = PublicKey(b"A" * 32)
    sig = Signature(b"B" * 64)
    sig2 = Signature(b"C" * 64)

    t1 = Transaction(pk, None, sig)
    t2 = Transaction(pk, None, sig2)

    b1 = Block([t1, t2], BlockHash(b"Prev"))
    b2 = Block([t2, t1], BlockHash(b"Prev"))

    assert b1.get_block_hash() != b2.get_block_hash()


def test_txid_changes_on_modification():
    from ex1.transaction import Transaction
    from ex1.utils import PublicKey, Signature

    pk = PublicKey(b"A" * 32)
    sig = Signature(b"B" * 64)

    t1 = Transaction(pk, None, sig)
    t2 = Transaction(pk, None, Signature(b"C" * 64))

    assert t1.get_txid() != t2.get_txid()


def test_wallet_receives_multiple_coins():
    bank = Bank()
    alice = Wallet()

    bank.create_money(alice.get_address())
    bank.create_money(alice.get_address())
    bank.end_day()

    alice.update(bank)
    assert alice.get_balance() == 2


def test_invalid_signature_rejected():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx = alice.create_transaction(bob.get_address())
    bad_tx = Transaction(
        output=tx.output,
        input=tx.input,
        signature=Signature(b"fake_sig")
    )

    assert not bank.add_transaction_to_mempool(bad_tx)


def test_wallet_cannot_spend_without_update():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()

    assert alice.get_balance() == 0

    tx = alice.create_transaction(bob.get_address())
    assert tx is None


def test_blockchain_is_linear():
    bank = Bank()

    bank.end_day()
    h1 = bank.get_latest_hash()

    bank.end_day()
    h2 = bank.get_latest_hash()

    assert h1 != h2
    assert bank.get_block(h2).get_prev_block_hash() == h1


def test_mempool_prunes_impossible_transactions():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx = alice.create_transaction(bob.get_address())
    bank.add_transaction_to_mempool(tx)
    bank.end_day()

    assert not bank.get_mempool()


def test_block_prevents_double_spending_in_same_block():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    # wallet will freeze coin after first transaction attempt
    tx1 = alice.create_transaction(bob.get_address())
    alice.unfreeze_all()
    tx2 = alice.create_transaction(bob.get_address())

    assert tx1 is not None and tx2 is not None

    bank.add_transaction_to_mempool(tx1)
    bank.add_transaction_to_mempool(tx2)

    bank.end_day(limit=2)

    # only one UTXO must remain
    utxo = bank.get_utxo()
    assert len(utxo) == 1


def test_wallet_consistency_over_many_updates():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    for _ in range(5):
        bank.create_money(alice.get_address())
    bank.end_day()

    alice.update(bank)
    assert alice.get_balance() == 5

    for _ in range(3):
        tx = alice.create_transaction(bob.get_address())
        bank.add_transaction_to_mempool(tx)
    bank.end_day()

    alice.update(bank)
    bob.update(bank)
    assert alice.get_balance() == 2
    assert bob.get_balance() == 3


def test_utxo_never_includes_spent_tx():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx = alice.create_transaction(bob.get_address())
    bank.add_transaction_to_mempool(tx)
    bank.end_day()

    utxo = bank.get_utxo()

    # the input spent must be gone; the new TX (output) must remain
    spent_input = tx.input
    assert spent_input not in [t.get_txid() for t in utxo]


def test_signature_binds_input_and_output():
    bank = Bank()
    alice = Wallet()
    bob = Wallet()
    charlie = Wallet()

    bank.create_money(alice.get_address())
    bank.end_day()
    alice.update(bank)

    tx = alice.create_transaction(bob.get_address())

    tampered = Transaction(charlie.get_address(), tx.input, tx.signature)
    assert not bank.add_transaction_to_mempool(tampered)