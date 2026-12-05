"""Compile Solidity sources with a pinned solc (no Node-based build tool)."""

import json
from pathlib import Path
from typing import Dict

import solcx

SOLC_VERSION = "0.8.20"
EVM_VERSION = "london"  # newest fork enabled in genesis.json


def compile_contracts(contracts_dir: Path) -> Dict[str, dict]:
    """Compile every source in one solc run and write build/<Name>.json."""
    contracts_dir = Path(contracts_dir).resolve()
    node_modules = contracts_dir / "node_modules"
    if not (node_modules / "@openzeppelin").is_dir():
        raise FileNotFoundError("OpenZeppelin missing; run: npm ci --prefix contracts")

    sources = {
        p.relative_to(contracts_dir).as_posix(): {"content": p.read_text(encoding="utf-8")}
        for p in sorted((contracts_dir / "src").rglob("*.sol"))
    }
    solcx.install_solc(SOLC_VERSION)
    output = solcx.compile_standard(
        {
            "language": "Solidity",
            "sources": sources,
            "settings": {
                "evmVersion": EVM_VERSION,
                "optimizer": {"enabled": True, "runs": 200},
                "remappings": [f"@openzeppelin/={node_modules.as_posix()}/@openzeppelin/"],
                "outputSelection": {"*": {"*": ["abi", "evm.bytecode.object"]}},
            },
        },
        solc_version=SOLC_VERSION,
        allow_paths=[str(contracts_dir)],
    )

    build_dir = contracts_dir / "build"
    build_dir.mkdir(exist_ok=True)
    artifacts = {}
    for source_name in sources:
        for name, data in output["contracts"][source_name].items():
            artifact = {"abi": data["abi"], "bytecode": "0x" + data["evm"]["bytecode"]["object"]}
            (build_dir / f"{name}.json").write_text(json.dumps(artifact), encoding="utf-8")
            artifacts[name] = artifact
    return artifacts
