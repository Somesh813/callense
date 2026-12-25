"""Make sure the trial never uses the internet.

Every network connection from this program is refused unless it goes to this
computer itself (the local AI server). Model libraries are told to stay offline.
"""
from __future__ import annotations

import os
import socket

_LOCAL = {"127.0.0.1", "::1", "localhost"}
blocked: list[str] = []


def _host(address) -> str:
    return str(address[0]) if isinstance(address, tuple) else str(address)


def enable() -> None:
    for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
        os.environ[k] = "1"
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex

    def guard(sock, address):
        host = _host(address)
        if sock.family in (socket.AF_INET, socket.AF_INET6) and host not in _LOCAL:
            blocked.append(host)
            raise ConnectionRefusedError(f"Callense trial is offline: blocked a connection to {host}")

    def connect(sock, address):
        guard(sock, address)
        return real_connect(sock, address)

    def connect_ex(sock, address):
        guard(sock, address)
        return real_connect_ex(sock, address)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
