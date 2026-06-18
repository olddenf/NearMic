"""
NearMic Web 服务器 — 提供 PC 控制面板和实时 WebSocket 数据
HTTP 端口 1025 (dashboard.html + 静态文件)
WS  端口 1026 (实时事件推送)
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

import websockets

# PyInstaller 兼容路径：打包后从 _MEIPASS 读取
def _app_dir() -> Path:
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS)
    return Path(__file__).parent

HERE = _app_dir()
DASHBOARD_HTML = HERE / "dashboard.html"
HTTP_PORT = 1025
WS_PORT = 1026


class NearMicWebServer:
    """Web 服务器 + WebSocket 广播"""

    def __init__(self, mic=None):
        self._ws_clients: set = set()
        self._mic = mic  # NearMic 实例引用，用于接收命令
        # 状态快照 —— 默认就是扫描中（连上即聆听）
        self._snapshot = {
            "status": "scanning",
            "status_text": "正在扫描设备...",
            "packets": 0,
            "utterances": 0,
            "device_name": None,
            "device_ip": None,
            "latency_ms": 0,
        }

    # ── 广播 ──────────────────────────────────────────

    async def _broadcast(self, event: str, data: dict):
        msg = json.dumps({"event": event, "data": data}, ensure_ascii=False)
        if self._ws_clients:
            await asyncio.gather(
                *(c.send(msg) for c in self._ws_clients.copy()),
                return_exceptions=True,
            )

    async def set_status(self, text: str, state: str = None):
        if state:
            self._snapshot["status"] = state
        self._snapshot["status_text"] = text
        await self._broadcast("status", {"text": text, "state": self._snapshot["status"]})

    async def device_found(self, name: str, ip: str):
        self._snapshot["device_name"] = name
        self._snapshot["device_ip"] = ip
        await self._broadcast("device_found", {"name": name, "ip": ip})

    async def device_lost(self, name: str):
        if self._snapshot["device_name"] == name:
            self._snapshot["device_name"] = None
            self._snapshot["device_ip"] = None
        await self._broadcast("device_lost", {"name": name})

    async def partial_text(self, text: str):
        await self._broadcast("partial", {"text": text})

    async def final_text(self, text: str):
        self._snapshot["utterances"] += 1
        await self._broadcast("final", {"text": text, "utterances": self._snapshot["utterances"]})

    async def update_packets(self, count: int):
        self._snapshot["packets"] = count
        await self._broadcast("packets", {"count": count})

    async def update_latency(self, ms: int):
        self._snapshot["latency_ms"] = ms
        await self._broadcast("latency", {"ms": ms})

    # ── HTTP 服务器 ──────────────────────────────────

    async def _http_handler(self, reader, writer):
        try:
            request_line = await asyncio.wait_for(reader.readline(), timeout=5)
            if not request_line:
                return
            request_str = request_line.decode("utf-8", errors="replace").strip()

            # 读取并丢弃剩余请求头
            while True:
                line = await asyncio.wait_for(reader.readline(), timeout=5)
                if not line or line.strip() == b"":
                    break

            parts = request_str.split(" ")
            method = parts[0] if len(parts) > 0 else "GET"
            path = parts[1] if len(parts) > 1 else "/"

            if method == "GET":
                body = None
                ct = "text/plain"
                if path == "/" or path == "/index.html":
                    body = DASHBOARD_HTML.read_bytes()
                    ct = "text/html; charset=utf-8"
                elif norm == "/favicon.png":
                    fp = HERE / "favicon.png"
                    if fp.exists():
                        body = fp.read_bytes()
                        ct = "image/png"
                    else:
                        body = b""
                elif norm.startswith("/static/"):
                    fp = HERE / norm[1:]
                    if fp.exists() and fp.is_file():
                        body = fp.read_bytes()
                    else:
                        body = b"Not Found"
                else:
                    body = b"Not Found"

                if body is None:
                    body = b"Not Found"

                resp = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: {ct}\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    f"Access-Control-Allow-Origin: *\r\n"
                    f"Connection: close\r\n"
                    f"\r\n"
                ).encode() + (body if isinstance(body, bytes) else body.encode())
                writer.write(resp)
                await writer.drain()
        except Exception as e:
            print(f"[NearMic] HTTP error: {e}")
        finally:
            try:
                writer.close()
            except Exception:
                pass

    async def _run_http(self):
        server = await asyncio.start_server(self._http_handler, "0.0.0.0", HTTP_PORT)
        print(f"[NearMic] 控制面板: http://localhost:{HTTP_PORT}")
        async with server:
            await server.serve_forever()

    # ── WebSocket 服务器 ─────────────────────────────

    async def _ws_handler(self, websocket):
        self._ws_clients.add(websocket)
        try:
            # 新连接发送快照
            msg = json.dumps({"event": "snapshot", "data": self._snapshot}, ensure_ascii=False)
            await websocket.send(msg)
            # 接收命令
            async for raw in websocket:
                try:
                    cmd = json.loads(raw)
                    action = cmd.get("command")
                    if action == "start" and self._mic:
                        if self._snapshot["status"] != "idle":
                            await self.set_status("已经在运行中", "scanning")
                        else:
                            await asyncio.get_event_loop().run_in_executor(None, self._mic.start)
                            await self.set_status("正在扫描设备...", "scanning")
                    elif action == "stop" and self._mic:
                        await asyncio.get_event_loop().run_in_executor(None, self._mic.stop)
                        await self.set_status("已停止", "idle")
                except json.JSONDecodeError:
                    pass
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self._ws_clients.discard(websocket)

    # ── 启动 ──────────────────────────────────────────

    async def start(self):
        """启动 HTTP + WebSocket 服务器"""
        ws_server = await websockets.serve(self._ws_handler, "0.0.0.0", WS_PORT)
        print(f"[NearMic] WebSocket: ws://localhost:{WS_PORT}")
        # 同时运行 HTTP 和 WS
        await asyncio.gather(
            self._run_http(),
            ws_server.serve_forever(),
        )
