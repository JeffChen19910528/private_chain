"""Locally signed transactions."""

from typing import Iterable, List, Optional


def sign_call(web3, account, call, *, value: int = 0,
              nonce: Optional[int] = None, gas_price: Optional[int] = None):
    """Build and sign a contract call (or constructor) for account."""
    if nonce is None:
        nonce = web3.eth.get_transaction_count(account.address, "pending")
    tx = call.build_transaction({
        "from": account.address,
        "value": value,
        "nonce": nonce,
        "gasPrice": web3.eth.gas_price * 2 if gas_price is None else gas_price,
    })
    return account.sign_transaction(tx)


def send_call(web3, account, call, **kwargs):
    return web3.eth.send_raw_transaction(sign_call(web3, account, call, **kwargs).raw_transaction)


def wait_for_success(web3, tx_hashes: Iterable, timeout: float = 120) -> List:
    """Wait for already-submitted transactions; submit first, then wait, so
    independent transactions share blocks instead of taking one block each."""
    receipts = []
    for tx_hash in tx_hashes:
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout, poll_latency=0.2)
        if receipt["status"] != 1:
            raise RuntimeError(f"Transaction 0x{bytes(tx_hash).hex()} reverted")
        receipts.append(receipt)
    return receipts
