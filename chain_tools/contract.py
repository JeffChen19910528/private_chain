"""Loading compiled artifacts and deployed addresses."""

import json
from pathlib import Path
from typing import Optional

from web3 import Web3

from .config import SETTINGS


class ContractRepository:
    """Reads each JSON file at most once; later lookups are O(1)."""

    def __init__(self, contracts_dir: Optional[str] = None):
        self.contracts_dir = Path(contracts_dir or SETTINGS.contracts_dir)
        self.build_dir = self.contracts_dir / "build"
        self.deployments_file = self.contracts_dir / "deployments.json"
        self._artifacts = {}
        self._deployments = None

    def deployments(self) -> dict:
        if self._deployments is None:
            if self.deployments_file.exists():
                self._deployments = json.loads(self.deployments_file.read_text(encoding="utf-8"))
            else:
                self._deployments = {}
        return self._deployments

    def load_address(self, name: str) -> str:
        try:
            address = self.deployments()[name]
        except KeyError:
            raise KeyError(f"{name} is not deployed; run scripts/compile_deploy.py") from None
        if not Web3.is_address(address):
            raise ValueError(f"Invalid address for {name}: {address!r}")
        return Web3.to_checksum_address(address)

    def save_address(self, name: str, address: str) -> None:
        self.deployments()[name] = address
        self.deployments_file.write_text(
            json.dumps(self.deployments(), indent=2) + "\n", encoding="utf-8")

    def load_artifact(self, name: str) -> dict:
        if name not in self._artifacts:
            if not name.isidentifier():
                raise ValueError(f"Invalid contract name: {name!r}")
            path = self.build_dir / f"{name}.json"
            self._artifacts[name] = json.loads(path.read_text(encoding="utf-8"))
        return self._artifacts[name]

    def get_contract(self, web3, name: str):
        address = self.load_address(name)
        if not web3.eth.get_code(address):
            raise RuntimeError(f"No code at {address}; was the chain reset? Redeploy {name}.")
        return web3.eth.contract(address=address, abi=self.load_artifact(name)["abi"])
