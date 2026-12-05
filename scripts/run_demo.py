"""Fund two ledger accounts and race a same-nonce double-spend."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chain_tools.attacks import simulate_same_nonce_double_spend
from chain_tools.chain import get_web3
from chain_tools.contract import ContractRepository
from chain_tools.tx import send_call, wait_for_success
from chain_tools.wallet import load_account


def main():
    web3 = get_web3()
    print(f"Connected, block {web3.eth.block_number}")
    ledger = ContractRepository().get_contract(web3, "AccountLedger")
    sender, receiver = load_account(0), load_account(1)
    deposit = web3.to_wei("5", "ether")

    pending = []
    for account in (sender, receiver):
        if not ledger.functions.hasAccount(account.address).call():
            call = ledger.functions.createAccount(deposit)
        elif ledger.functions.checkBalance().call({"from": account.address}) < deposit:
            call = ledger.functions.deposit()
        else:
            continue
        pending.append(send_call(web3, account, call, value=deposit))
    wait_for_success(web3, pending)

    result = simulate_same_nonce_double_spend(web3, ledger, sender, receiver.address)
    print(f"Mined: 0x{bytes(result['winner']).hex()} (status {result['receipt']['status']})")
    for reason in result["rejected"]:
        print(f"Rejected by node: {reason}")
    for label in ("balance_before", "balance_after"):
        print(f"{label}: {web3.from_wei(result[label], 'ether')} ether")


if __name__ == "__main__":
    main()
