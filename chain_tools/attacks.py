"""Double-spend attack simulations against the local demo chain."""

import time

from web3.exceptions import TransactionNotFound, Web3RPCError

from .tx import send_call, sign_call, wait_for_success


def _first_mined(web3, tx_hashes, timeout: float, poll: float = 0.2):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for tx_hash in tx_hashes:
            try:
                return tx_hash, web3.eth.get_transaction_receipt(tx_hash)
            except TransactionNotFound:
                pass
        time.sleep(poll)
    raise TimeoutError("neither competing transaction was mined")


def simulate_same_nonce_double_spend(
    web3, ledger, account, receiver: str,
    amounts_ether=("3.0", "4.0"), gas_prices_gwei=("2300", "4300"), timeout: float = 120,
):
    """Race two transfers that share a nonce. At most one can ever be mined."""
    needed = max(web3.to_wei(a, "ether") for a in amounts_ether)
    before = ledger.functions.checkBalance().call({"from": account.address})
    if before < needed:
        raise ValueError("sender has insufficient ledger balance")

    nonce = web3.eth.get_transaction_count(account.address, "pending")
    # Sign both up front so they reach the pool as close together as possible.
    signed = [
        sign_call(web3, account,
                  ledger.functions.transfer(receiver, web3.to_wei(amount, "ether")),
                  nonce=nonce, gas_price=web3.to_wei(price, "gwei"))
        for amount, price in zip(amounts_ether, gas_prices_gwei)
    ]

    accepted, rejected = [], []
    for tx in signed:
        try:
            accepted.append(web3.eth.send_raw_transaction(tx.raw_transaction))
        except Web3RPCError as exc:
            rejected.append(str(exc))

    winner, receipt = _first_mined(web3, accepted, timeout)
    after = ledger.functions.checkBalance().call({"from": account.address})
    return {"winner": winner, "receipt": receipt, "rejected": rejected,
            "balance_before": before, "balance_after": after}


def exploit_vulnerable_transfer(web3, token, account, receiver: str, amount: int):
    """Exercise a token whose transfer() executes _transfer twice."""
    balance_of = token.functions.balanceOf(account.address)
    before = balance_of.call()
    wait_for_success(web3, [send_call(web3, account, token.functions.transfer(receiver, amount))])
    return before, balance_of.call()
