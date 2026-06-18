"""NearMic 主逻辑：协调 mDNS 发现、TCP 接收、语音识别、键盘输出"""

import threading
import time

from mdns_scanner import MdnsScanner
from tcp_receiver import TcpReceiver
from funasr_recognizer import FunasrRecognizer as SpeechRecognizer
from keyboard_output import type_text


def clean_text(text: str) -> str:
    """清理 Vosk 识别结果：去掉中文间的多余空格"""
    return text.replace(" ", "")


class NearMic:
    """NearMic 核心控制器"""

    def __init__(self, model_key: str = "small"):
        self.scanner = MdnsScanner()
        self.receiver = TcpReceiver()
        self.recognizer = SpeechRecognizer(model_key)
        self._connected_device = None
        self._status_callback = None
        self._partial_callback = None   # 部分识别结果回调（控制台显示）
        self._final_callback = None     # 完整识别结果回调
        self._device_found_callback = None
        self._device_lost_callback = None
        self._packet_count = 0          # 已接收的音频包数

        # 配置回调
        self.scanner.set_callbacks(on_found=self._on_device_found, on_lost=self._on_device_lost)
        self.receiver.set_callback(self._on_audio_data)
        self._last_typed = ""  # 防止重复输出
        self.recognizer.set_callbacks(
            on_partial=self._on_partial_text,
            on_final=self._on_final_text
        )

    def set_status_callback(self, callback):
        """设置状态更新回调 (text)"""
        self._status_callback = callback

    def set_partial_callback(self, callback):
        """设置部分识别结果回调 (text)，用于控制台实时显示"""
        self._partial_callback = callback

    def set_final_callback(self, callback):
        """设置完整识别结果回调 (text)，识别出一句话后调用"""
        self._final_callback = callback

    def set_device_callback(self, on_found=None, on_lost=None):
        """设置设备发现/离线回调"""
        self._device_found_callback = on_found
        self._device_lost_callback = on_lost

    def start(self):
        self._update_status("正在扫描设备...")
        self.scanner.start()

    def stop(self):
        self.scanner.stop()
        self.receiver.disconnect()
        self._update_status("已停止")

    def _update_status(self, text):
        if self._status_callback:
            self._status_callback(text)

    def _on_device_found(self, name, ip, port):
        """发现手机设备"""
        self._update_status(f"发现设备: {name} ({ip})")
        if self._device_found_callback:
            self._device_found_callback(name, ip)
        if not self.receiver.connected:
            threading.Thread(target=self._delayed_connect, args=(name, ip, port), daemon=True).start()

    def _delayed_connect(self, name, ip, port):
        time.sleep(0.5)
        self._connected_device = name
        self._packet_count = 0
        self._update_status(f"连接中: {name}")
        try:
            self.receiver.connect(ip, port)
            self.recognizer.reset()
            self._update_status(f"已连接: {name} — 说话吧")
        except Exception as e:
            self._update_status(f"连接失败: {e}")

    def _on_device_lost(self, name):
        """手机设备离线"""
        self._update_status(f"设备离线: {name}")
        if self._device_lost_callback:
            self._device_lost_callback(name)
        if self._connected_device == name:
            self.receiver.disconnect()
            self._connected_device = None

    def _on_audio_data(self, pcm_data: bytes):
        """收到 PCM 音频数据"""
        self._packet_count += 1
        self.recognizer.feed(pcm_data)

    def _on_partial_text(self, text: str):
        """部分识别结果（用户还在说话）"""
        cleaned = clean_text(text)
        if self._partial_callback:
            self._partial_callback(cleaned)

    def _on_final_text(self, text: str):
        """识别出一段完整文字（去重后输出）"""
        cleaned = clean_text(text)
        if not cleaned:
            return
        if cleaned == self._last_typed:
            return
        self._last_typed = cleaned
        print(f"[识别] {cleaned}")
        if self._final_callback:
            self._final_callback(cleaned)
        type_text(cleaned + " ")


def run_nearmic(status_callback=None, partial_callback=None, model_key="small"):
    """启动 NearMic（供 main.py 调用）"""
    mic = NearMic(model_key)
    if status_callback:
        mic.set_status_callback(status_callback)
    if partial_callback:
        mic.set_partial_callback(partial_callback)
    mic.start()
    return mic
