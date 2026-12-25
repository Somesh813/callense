import socket
import subprocess
import sys
import time
from pathlib import Path

import psutil

from callense.trial.llm import stop_leftover_server

PY = Path(sys.executable).name  # python.exe


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _listening(port: int) -> bool:
    return any(c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port
               for c in psutil.net_connections(kind="tcp"))


def _leftover(port: int) -> subprocess.Popen:
    """A stand-in for an AI server left running after its trial window was closed."""
    p = subprocess.Popen([sys.executable, "-c",
                          "import socket,time; s=socket.socket(); "
                          f"s.bind(('127.0.0.1',{port})); s.listen(); time.sleep(60)"])
    for _ in range(100):
        if _listening(port):
            return p
        time.sleep(0.1)
    p.kill()
    raise RuntimeError("stand-in server did not start")


def test_leftover_server_on_the_trial_port_is_stopped():
    port = _free_port()
    p = _leftover(port)
    try:
        assert stop_leftover_server(port, exe_name=PY)
        p.wait(timeout=10)
        assert not _listening(port)
    finally:
        if p.poll() is None:
            p.kill()


def test_other_programs_on_the_port_are_left_alone():
    port = _free_port()
    p = _leftover(port)
    try:
        assert stop_leftover_server(port, exe_name="llama-server.exe") == []
        assert p.poll() is None and _listening(port)
    finally:
        p.kill()
