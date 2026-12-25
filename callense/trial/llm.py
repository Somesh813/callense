"""The local AI model (Qwen3-4B, 4-bit) through llama.cpp, on this computer only.
Uses the graphics card if it starts there, otherwise the processor."""
from __future__ import annotations

import json
import subprocess
import time

import psutil
import requests

from . import config

PORT = 8089
URL = f"http://127.0.0.1:{PORT}"
_NO_WINDOW = 0x08000000


class LLMError(Exception):
    pass


def stop_leftover_server(port: int = PORT, exe_name: str = "llama-server.exe") -> list[int]:
    """Stop an AI server left running when an earlier trial window was closed while
    it worked. Only a program with this name listening on this port is touched."""
    stopped = []
    for c in psutil.net_connections(kind="tcp"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port and c.pid:
            try:
                p = psutil.Process(c.pid)
                if p.name().lower() == exe_name.lower():
                    p.kill()
                    p.wait(timeout=10)
                    stopped.append(c.pid)
            except psutil.Error:
                pass
    return stopped


class LocalLLM:
    def __init__(self):
        self.proc = None
        self.device = None
        stop_leftover_server()
        attempts = []
        if config.LLAMA_GPU.exists():
            attempts.append(("graphics card", [str(config.LLAMA_GPU), "-ngl", "99", "-fa", "on",
                                               "-ctk", "q8_0", "-ctv", "q8_0"]))
        attempts.append(("processor", [str(config.LLAMA_CPU), "-t", "8"]))
        for device, cmd in attempts:
            if self._start(cmd + ["-m", str(config.LLM_GGUF), "-c", str(config.LLM_CTX), "-np", "1",
                                  "--port", str(PORT), "--host", "127.0.0.1", "--no-webui"]):
                self.device = device
                return
        raise LLMError("the AI model could not start (see trial/llm-server.log)")

    def _start(self, cmd: list[str]) -> bool:
        log = open(config.TRIAL / "llm-server.log", "w", encoding="utf-8")
        self.proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                     creationflags=_NO_WINDOW)
        for _ in range(240):
            if self.proc.poll() is not None:
                return False
            try:
                if requests.get(f"{URL}/health", timeout=2).status_code == 200:
                    return True
            except requests.RequestException:
                pass
            time.sleep(0.5)
        self.close()
        return False

    def tokens(self, text: str) -> int:
        r = requests.post(f"{URL}/tokenize", json={"content": text}, timeout=60)
        return len(r.json()["tokens"])

    def ask(self, system: str, user: str, schema: dict, max_tokens: int = 900) -> dict:
        body = {"messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "temperature": 0, "max_tokens": max_tokens, "cache_prompt": True,
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "out", "schema": schema}}}
        for attempt in range(2):
            r = requests.post(f"{URL}/v1/chat/completions", json=body, timeout=1800).json()
            try:
                return json.loads(r["choices"][0]["message"]["content"])
            except (KeyError, json.JSONDecodeError):
                body["max_tokens"] = max_tokens * 2  # answer was cut off: once more, longer
        raise LLMError("the AI gave an unreadable answer")

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
