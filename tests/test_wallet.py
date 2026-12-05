import json

import pytest
from eth_account import Account

from chain_tools.wallet import list_keystore_files, load_account, select_keystore_file, write_secret_file


def test_list_keystore_files(tmp_path):
    (tmp_path / "b.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a.json").write_text("{}", encoding="utf-8")
    assert [p.name for p in list_keystore_files(str(tmp_path))] == ["a.json", "b.json"]


def test_list_keystore_files_missing_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        list_keystore_files(str(tmp_path / "missing"))


@pytest.mark.parametrize("index", [-1, 1])
def test_out_of_range_index_rejected(tmp_path, index):
    (tmp_path / "a.json").write_text("{}", encoding="utf-8")
    with pytest.raises(IndexError):
        select_keystore_file(index, str(tmp_path))


def test_load_account_roundtrip(tmp_path, monkeypatch):
    original = Account.create()
    encrypted = Account.encrypt(original.key, "pw", kdf="pbkdf2", iterations=2)
    (tmp_path / "k.json").write_text(json.dumps(encrypted), encoding="utf-8")
    monkeypatch.setenv("CHAIN_PASSWORD", "pw")
    assert load_account(0, str(tmp_path)).address == original.address


def test_secret_file_is_never_overwritten(tmp_path):
    target = tmp_path / "key.txt"
    write_secret_file(target, "one")
    with pytest.raises(FileExistsError):
        write_secret_file(target, "two")
    assert target.read_text(encoding="utf-8") == "one"
