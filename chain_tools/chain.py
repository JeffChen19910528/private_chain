"""Web3 connection helper."""

from typing import Optional

from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware

from .config import SETTINGS, check_rpc_url


def get_web3(rpc_url: Optional[str] = None) -> Web3:
    url = check_rpc_url(rpc_url or SETTINGS.rpc_url, SETTINGS.allow_remote_rpc)
    web3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 30}))
    web3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
    if not web3.is_connected():
        raise ConnectionError(f"Unable to connect to chain node at {url}")
    # Never sign anything for a chain other than the one we expect.
    if web3.eth.chain_id != SETTINGS.chain_id:
        raise ConnectionError(
            f"Node at {url} is chain {web3.eth.chain_id}, expected {SETTINGS.chain_id}")
    return web3
