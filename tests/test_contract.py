import json

import pytest

from chain_tools.contract import ContractRepository

ADDRESS = "0x" + "ab" * 20


def _make_project(base):
    (base / "build").mkdir()
    (base / "build" / "ERC20Token.json").write_text(
        json.dumps({"abi": [{"type": "function", "name": "transfer"}]}), encoding="utf-8")
    return ContractRepository(str(base))


def test_save_and_load_address(tmp_path):
    _make_project(tmp_path).save_address("ERC20Token", ADDRESS)
    assert ContractRepository(str(tmp_path)).load_address("ERC20Token").lower() == ADDRESS


def test_undeployed_and_invalid_address(tmp_path):
    repo = _make_project(tmp_path)
    with pytest.raises(KeyError):
        repo.load_address("ERC20Token")
    repo.save_address("ERC20Token", "0xnothex")
    with pytest.raises(ValueError):
        repo.load_address("ERC20Token")


def test_artifact_is_cached(tmp_path):
    repo = _make_project(tmp_path)
    first = repo.load_artifact("ERC20Token")
    (tmp_path / "build" / "ERC20Token.json").unlink()
    assert repo.load_artifact("ERC20Token") is first


def test_artifact_name_cannot_traverse(tmp_path):
    with pytest.raises(ValueError):
        _make_project(tmp_path).load_artifact("../secret")
