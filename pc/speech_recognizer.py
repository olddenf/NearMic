"""Vosk 离线语音识别：流式中文识别，支持沉默自动提交"""

import json
import threading
from pathlib import Path

from vosk import Model, KaldiRecognizer, SetLogLevel
SetLogLevel(0)

MODEL_DIR = Path.home() / ".nearmic" / "models"
SAMPLE_RATE = 16000

# 模型配置
MODELS = {
    "small": {
        "name": "vosk-model-small-cn-0.22",
        "url": "https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip",
        "size": "~42MB",
        "desc": "轻量快速",
    },
    "large": {
        "name": "vosk-model-cn-0.22",
        "url": "https://alphacephei.com/vosk/models/vosk-model-cn-0.22.zip",
        "size": "~1.3GB",
        "desc": "高精度",
    },
}
DEFAULT_MODEL = "small"

# 沉默提交时间（毫秒）：部分识别结果稳定后多久自动提交
SILENCE_COMMIT_MS = 600


def set_model(model_key: str = "small"):
    """切换模型。small=轻量(~42MB), large=高精度(~1.3GB)"""
    import urllib.request
    import zipfile
    config = MODELS.get(model_key)
    if not config:
        print(f"[NearMic] 未知模型: {model_key}，使用 small")
        config = MODELS["small"]

    model_path = MODEL_DIR / config["name"]
    if model_path.exists():
        SpeechRecognizer._model_cache = Model(str(model_path))
        print(f"[NearMic] 语音模型: {config['name']} ({config['desc']})")
        return

    print(f"[NearMic] 下载语音模型: {config['name']} ({config['size']})")
    print(f"[NearMic] 如果下载慢，请手动下载后解压到: {model_path}")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = MODEL_DIR / f"{config['name']}.zip"
    import requests
    resp = requests.get(config["url"], stream=True, timeout=300)
    resp.raise_for_status()
    total = int(resp.headers.get("content-length", 0))
    downloaded = 0
    with open(zip_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
            downloaded += len(chunk)

    print(f"[NearMic] 下载完成，解压中...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(MODEL_DIR)
    zip_path.unlink()
    print(f"[NearMic] 模型就绪")
    SpeechRecognizer._model_cache = Model(str(model_path))


class SpeechRecognizer:
    """Vosk 流式语音识别器（含沉默自动提交）"""

    _model_cache: Model | None = None

    def __init__(self, model_key: str = DEFAULT_MODEL):
        if SpeechRecognizer._model_cache is None:
            set_model(model_key)
        self.model = SpeechRecognizer._model_cache
        self.recognizer = KaldiRecognizer(self.model, SAMPLE_RATE)
        self._on_partial = None
        self._on_final = None

        # 沉默提交相关
        self._last_partial = ""
        self._commit_timer: threading.Timer | None = None
        self._commit_lock = threading.Lock()

    def set_callbacks(self, on_partial=None, on_final=None):
        self._on_partial = on_partial
        self._on_final = on_final

    def feed(self, pcm_data: bytes):
        """送入 PCM 数据 (16000Hz, 16bit, mono)"""
        if self.recognizer.AcceptWaveform(pcm_data):
            result = json.loads(self.recognizer.Result())
            text = result.get("text", "").strip()
            if text:
                self._cancel_commit_timer()
                self._last_partial = ""
                if self._on_final:
                    self._on_final(text)
        else:
            partial = json.loads(self.recognizer.PartialResult())
            text = partial.get("partial", "").strip()
            if text and self._on_partial:
                self._on_partial(text)

            # 重置沉默计时器
            if text and text != self._last_partial and self._on_final:
                self._last_partial = text
                self._reset_commit_timer(text)

    def _reset_commit_timer(self, text: str):
        """重置沉默提交计时器"""
        with self._commit_lock:
            self._cancel_commit_timer()
            timer = threading.Timer(
                SILENCE_COMMIT_MS / 1000.0,
                self._commit_partial,
                args=[text]
            )
            timer.daemon = True
            self._commit_timer = timer
            timer.start()

    def _cancel_commit_timer(self):
        if self._commit_timer:
            self._commit_timer.cancel()
            self._commit_timer = None

    def _commit_partial(self, text: str):
        """沉默超时后自动提交部分识别结果"""
        if text == self._last_partial and text:
            self._last_partial = ""
            if self._on_final:
                self._on_final(text)

    def reset(self):
        """重置识别器"""
        self._cancel_commit_timer()
        self._last_partial = ""
        self.recognizer = KaldiRecognizer(self.model, SAMPLE_RATE)

    def get_final(self):
        """强制获取未完成的识别结果"""
        self._cancel_commit_timer()
        result = json.loads(self.recognizer.FinalResult())
        return result.get("text", "").strip()
