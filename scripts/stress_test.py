"""Load-test a local chain node: JSON-RPC reads and signed value transfers.

The funding account is unlocked locally from its keystore file; the node never
sees a password or private key.

    CHAIN_PASSWORD=... python scripts/stress_test.py --txs 4000
"""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import aiohttp
from eth_account import Account

from chain_tools.config import SETTINGS, check_rpc_url
from chain_tools.wallet import load_account


class Rpc:
    def __init__(self, session, url):
        self.session, self.url = session, url

    async def call(self, method, params=()):
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": list(params)}
        async with self.session.post(self.url, json=payload) as resp:
            body = await resp.json(content_type=None)
        if "error" in body:
            raise RuntimeError(body["error"].get("message", body["error"]))
        return body["result"]


def percentile(sorted_values, pct):
    if not sorted_values:
        return float("nan")
    return sorted_values[min(len(sorted_values) - 1, int(len(sorted_values) * pct / 100))]


async def run_bounded(concurrency, jobs):
    """Run coroutine factories with a fixed number of workers."""
    jobs = iter(jobs)

    async def worker():
        for job in jobs:
            await job()

    await asyncio.gather(*(worker() for _ in range(concurrency)))


async def bench_reads(rpc, address, total, concurrency):
    latencies, errors = [], 0
    calls = [("eth_blockNumber", []), ("eth_getBalance", [address, "latest"]),
             ("eth_getBlockByNumber", ["latest", False])]

    def job(i):
        async def run():
            nonlocal errors
            start = time.perf_counter()
            try:
                await rpc.call(*calls[i % len(calls)])
                latencies.append((time.perf_counter() - start) * 1000)
            except Exception:
                errors += 1
        return run

    start = time.perf_counter()
    await run_bounded(concurrency, (job(i) for i in range(total)))
    elapsed = time.perf_counter() - start
    latencies.sort()
    return {"requests": total, "concurrency": concurrency, "errors": errors,
            "rps": round(len(latencies) / elapsed, 1),
            "p50_ms": round(percentile(latencies, 50), 1),
            "p99_ms": round(percentile(latencies, 99), 1)}


async def watch_inclusion(rpc, from_block, pending, timeout):
    """Map tx hash -> time first seen in a block. Each block is fetched once."""
    seen, next_block = {}, from_block
    deadline = time.perf_counter() + timeout
    while len(seen) < len(pending) and time.perf_counter() < deadline:
        head = int(await rpc.call("eth_blockNumber"), 16)
        while next_block <= head:
            block = await rpc.call("eth_getBlockByNumber", [hex(next_block), False])
            now = time.perf_counter()
            for tx_hash in block["transactions"]:
                if tx_hash in pending:
                    seen[tx_hash] = now
            next_block += 1
        await asyncio.sleep(0.1)
    return seen


async def bench_writes(rpc, funder, total, senders, concurrency, timeout):
    chain_id = int(await rpc.call("eth_chainId"), 16)
    gas_price = max(int(await rpc.call("eth_gasPrice"), 16) * 2, 10**9)
    workers = [Account.create() for _ in range(senders)]
    per_sender = total // senders

    def transfer(key, nonce, to, value):
        signed = Account.sign_transaction(
            {"chainId": chain_id, "nonce": nonce, "to": to, "value": value,
             "gas": 21000, "gasPrice": gas_price}, key)
        return "0x" + bytes(signed.raw_transaction).hex()

    # Fund the throwaway senders and wait until the funds are on chain.
    nonce = int(await rpc.call("eth_getTransactionCount", [funder.address, "pending"]), 16)
    start_block = int(await rpc.call("eth_blockNumber"), 16)
    funding = set()
    for i, w in enumerate(workers):
        value = 21000 * gas_price * per_sender * 2
        funding.add(await rpc.call(
            "eth_sendRawTransaction", [transfer(funder.key, nonce + i, w.address, value)]))
    if len(await watch_inclusion(rpc, start_block, funding, timeout)) < len(funding):
        raise RuntimeError("funding transactions were not mined in time (is mining on?)")

    sink = Account.create().address
    batches = [[transfer(w.key, n, sink, 1) for n in range(per_sender)] for w in workers]
    start_block = int(await rpc.call("eth_blockNumber"), 16)
    sent, errors = {}, []

    def job(batch):
        async def run():
            for raw in batch:  # one sender's nonces stay ordered
                try:
                    submitted = time.perf_counter()
                    sent[await rpc.call("eth_sendRawTransaction", [raw])] = submitted
                except Exception as exc:
                    errors.append(str(exc))
        return run

    expected = per_sender * senders
    start = time.perf_counter()
    await run_bounded(min(concurrency, senders), (job(b) for b in batches))
    submit_elapsed = time.perf_counter() - start
    seen = await watch_inclusion(rpc, start_block, sent, timeout)
    latencies = sorted(seen[h] - sent[h] for h in seen)
    total_elapsed = (max(seen.values()) - start) if seen else float("nan")
    return {"transactions": expected, "senders": senders, "submit_errors": len(errors),
            "first_error": errors[0] if errors else None,
            "submit_tps": round(len(sent) / submit_elapsed, 1),
            "mined": len(seen), "mined_tps": round(len(seen) / total_elapsed, 1),
            "confirm_p50_s": round(percentile(latencies, 50), 2),
            "confirm_p99_s": round(percentile(latencies, 99), 2)}


async def block_interval(rpc, count=20):
    head = int(await rpc.call("eth_blockNumber"), 16)
    count = min(count, head - 1)
    if count < 1:
        return None
    newest = await rpc.call("eth_getBlockByNumber", [hex(head), False])
    oldest = await rpc.call("eth_getBlockByNumber", [hex(head - count), False])
    return round((int(newest["timestamp"], 16) - int(oldest["timestamp"], 16)) / count, 2)


async def main(args):
    funder = load_account(args.account, args.keystore)
    connector = aiohttp.TCPConnector(limit=args.concurrency)
    async with aiohttp.ClientSession(connector=connector,
                                     timeout=aiohttp.ClientTimeout(total=60)) as session:
        rpc = Rpc(session, args.rpc)
        report = {"client": await rpc.call("web3_clientVersion")}
        report["reads"] = await bench_reads(rpc, funder.address, args.reads, args.concurrency)
        report["writes"] = await bench_writes(
            rpc, funder, args.txs, args.senders, args.concurrency, args.timeout)
        report["avg_block_interval_s"] = await block_interval(rpc)
    print(json.dumps(report, indent=2))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rpc", default=SETTINGS.rpc_url)
    parser.add_argument("--keystore", default=str(SETTINGS.keystore_dir))
    parser.add_argument("--account", type=int, default=0, help="funding keystore index")
    parser.add_argument("--reads", type=int, default=5000)
    parser.add_argument("--txs", type=int, default=4000)
    parser.add_argument("--senders", type=int, default=40)
    parser.add_argument("--concurrency", type=int, default=50)
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args(argv)
    try:
        check_rpc_url(args.rpc)  # load tests are loopback-only, no override
    except ValueError as exc:
        parser.error(str(exc))
    return args


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
