import pytest

from chain_tools.config import PROJECT_ROOT, Settings, check_rpc_url


def test_defaults_when_env_unset(monkeypatch):
    monkeypatch.delenv("CHAIN_RPC_URL", raising=False)
    monkeypatch.delenv("KEYSTORE_DIR", raising=False)
    settings = Settings()
    assert settings.rpc_url == "http://127.0.0.1:8545"
    assert settings.keystore_dir == PROJECT_ROOT / "data" / "keystore"


def test_env_override(monkeypatch):
    monkeypatch.setenv("CHAIN_RPC_URL", "http://localhost:1234")
    assert Settings().rpc_url == "http://localhost:1234"


@pytest.mark.parametrize("url", ["http://127.0.0.1:8545", "http://localhost:1", "http://[::1]:8545"])
def test_loopback_urls_accepted(url):
    assert check_rpc_url(url) == url


@pytest.mark.parametrize("url", [
    "http://example.com:8545", "http://localhost.evil.example", "http://127.0.0.1@evil.example",
    "http://0.0.0.0:8545", "file:///etc/passwd",
])
def test_unsafe_urls_rejected(url):
    with pytest.raises(ValueError):
        check_rpc_url(url)


def test_remote_requires_opt_in():
    assert check_rpc_url("http://10.0.0.5:8545", allow_remote=True)
