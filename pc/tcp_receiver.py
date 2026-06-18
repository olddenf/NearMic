"""TCP 音频流接收：连接手机，接收 PCM 数据"""

import socket
import struct
import threading

# 数据包格式：[4字节长度(大端int32)] [PCM数据]


class TcpReceiver:
    def __init__(self):
        self._socket: socket.socket | None = None
        self._running = False
        self._thread: threading.Thread | None = None
        self._on_audio_data = None  # callback(chunk: bytes)
        self._packet_count = 0

    def set_callback(self, callback):
        """设置收到音频数据的回调，参数为 PCM bytes"""
        self._on_audio_data = callback

    def connect(self, ip: str, port: int = 1024):
        self.disconnect()
        print(f"[NearMic] 连接手机: {ip}:{port}")
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.settimeout(5.0)
        self._socket.connect((ip, port))
        self._socket.settimeout(None)  # 接收时阻塞不超时
        self._running = True
        self._thread = threading.Thread(target=self._receive_loop, daemon=True)
        self._thread.start()
        print(f"[NearMic] 已连接: {ip}:{port}")

    def disconnect(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        if self._socket:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None
        print("[NearMic] 已断开连接")

    @property
    def connected(self) -> bool:
        return self._running and self._socket is not None

    def _receive_loop(self):
        """持续接收 PCM 数据包"""
        while self._running and self._socket:
            try:
                # 读取 4 字节长度头
                header = self._recv_exact(4)
                if not header:
                    print("[NearMic] 连接已关闭")
                    break
                data_len = struct.unpack(">I", header)[0]  # Java DataOutputStream 用大端序

                # 读取 PCM 数据
                if data_len > 0:
                    pcm_data = self._recv_exact(data_len)
                    if pcm_data and self._on_audio_data:
                        self._on_audio_data(pcm_data)
            except (ConnectionError, OSError) as e:
                print(f"[NearMic] 接收错误: {e}")
                break

        self._running = False
        print("[NearMic] 接收循环结束")

    def _recv_exact(self, size: int) -> bytes | None:
        """确保读取到指定字节数"""
        buf = bytearray()
        while len(buf) < size:
            try:
                chunk = self._socket.recv(size - len(buf))
                if not chunk:
                    return None
                buf.extend(chunk)
            except socket.timeout:
                continue
            except (ConnectionError, OSError):
                return None
        return bytes(buf)
