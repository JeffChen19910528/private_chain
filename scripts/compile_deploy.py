"""Compile contracts and deploy them with a locally held key.

    python scripts/compile_deploy.py          # safe contracts
    python scripts/compile_deploy.py --lab    # also the vulnerable training target
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chain_tools.chain import get_web3
from chain_tools.compiler import compile_contracts
from chain_tools.contract import ContractRepository
from chain_tools.tx import send_call, wait_for_success
from chain_tools.wallet import load_account

DEFAULT_CONTRACTS = ("ERC20Token", "AccountLedger")
LAB_CONTRACTS = ("VulnerableERC20",)


def main():
    parser = argparse.ArgumentParser(description="Compile and deploy contracts")
    parser.add_argument("--lab", action="store_true", help="also deploy vulnerable contracts")
    parser.add_argument("--account", type=int, default=0, help="deployer keystore index")
    args = parser.parse_args()

    repo = ContractRepository()
    artifacts = compile_contracts(repo.contracts_dir)
    web3 = get_web3()
    account = load_account(args.account)

    names = DEFAULT_CONTRACTS + (LAB_CONTRACTS if args.lab else ())
    nonce = web3.eth.get_transaction_count(account.address, "pending")
    hashes = []
    for offset, name in enumerate(names):
        factory = web3.eth.contract(abi=artifacts[name]["abi"], bytecode=artifacts[name]["bytecode"])
        hashes.append(send_call(web3, account, factory.constructor(), nonce=nonce + offset))

    for name, receipt in zip(names, wait_for_success(web3, hashes)):
        repo.save_address(name, receipt["contractAddress"])
        print(f"{name}: {receipt['contractAddress']}")


if __name__ == "__main__":
    main()
