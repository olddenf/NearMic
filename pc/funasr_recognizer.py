"""FunASR 离线语音识别：使用 Paraformer + VAD + 标点

工作方式：
  1. 持续缓冲来自 TCP 的 PCM 音频（16000Hz, 16bit, mono）
  2. 用能量检测判断是否有人在说话
  3. 检测到连续静音 600ms 后，将缓冲的音频送入 VAD + ASR + 标点模型
  4. 输出完整的识别文本

首次运行会自动下载模型（~300MB），缓存到 ~/.cache/modelscope/hub/
"""

import time
import threading

import numpy as np
from funasr import AutoModel

SAMPLE_RATE = 16000
SILENCE_COMMIT_MS = 600

# 能量阈值（RMS），低于此值判定为静音
SILENCE_RMS_THRESHOLD = 500

# 最小提交长度（避免把噪音识别成文字）
MIN_COMMIT_BYTES = 4800  # 150ms 的音频


class FunasrRecognizer:
    """FunASR 离线语音识别器（VAD 端点检测 + 整句识别 + 标点）"""

    _model = None

    def __init__(self, model_key: str = "small"):
        if FunasrRecognizer._model is None:
            print(f"[NearMic] 加载 FunASR 模型 (paraformer + VAD + 标点)...")
            FunasrRecognizer._model = AutoModel(
                model="paraformer-zh",
                vad_model="fsmn-vad",
                punc_model="ct-punc",
                device="cpu",
                log_level="ERROR",
            )
            print(f"[NearMic] FunASR 模型就绪")

        self._on_partial = None
        self._on_final = None

        # 音频缓冲
        self._buffer = bytearray()
        self._last_speech_ms = 0.0
        self._has_speech = False  # 当前是否处于说话状态

        # 沉默提交定时器
        self._commit_timer: threading.Timer | None = None
        self._commit_lock = threading.Lock()
        self._processing = False  # 正在提交中，避免重入

    def set_callbacks(self, on_partial=None, on_final=None):
        self._on_partial = on_partial
        self._on_final = on_final

    def feed(self, pcm_data: bytes):
        """送入 PCM 数据 (16000Hz, 16bit, mono)"""
        self._buffer.extend(pcm_data)

        # 能量检测 VAD
        audio_int16 = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32)
        rms = np.sqrt(np.mean(audio_int16 ** 2))

        if rms > SILENCE_RMS_THRESHOLD:
            # 检测到说话
            self._last_speech_ms = time.time() * 1000
            if not self._has_speech:
                self._has_speech = True
                if self._on_partial:
                    self._on_partial("(听中...)")
            # 重置沉默定时器
            self._cancel_commit_timer()
        elif self._has_speech:
            # 静音期间，检查是否要提交
            if not self._processing:
                self._check_silence()

    def _check_silence(self):
        """检查静音时长是否达到提交阈值"""
        with self._commit_lock:
            silent_ms = time.time() * 1000 - self._last_speech_ms
            if silent_ms >= SILENCE_COMMIT_MS and not self._processing:
                self._processing = True
                threading.Thread(target=self._commit_utterance, daemon=True).start()

    def _cancel_commit_timer(self):
        if self._commit_timer:
            self._commit_timer.cancel()
            self._commit_timer = None

    def _commit_utterance(self):
        """提交缓冲的音频进行识别"""
        try:
            if len(self._buffer) < MIN_COMMIT_BYTES:
                self._buffer.clear()
                self._has_speech = False
                self._processing = False
                if self._on_partial:
                    self._on_partial("")
                return

            audio_int16 = np.frombuffer(bytes(self._buffer), dtype=np.int16)
            self._buffer.clear()

            # int16 PCM → float32 [-1, 1]
            audio_float = audio_int16.astype(np.float32) / 32768.0

            # 送入模型（VAD 自动切句 + ASR 识别 + 加标点）
            res = FunasrRecognizer._model.generate(
                input=audio_float,
                batch_size_s=0,  # 让 VAD 自动决定 batch
            )

            if res:
                texts = []
                for seg in res:
                    text = seg.get("text", "").strip()
                    if text:
                        texts.append(text)

                if texts:
                    full_text = "".join(texts)
                    if self._on_final:
                        self._on_final(full_text)
        except Exception as e:
            print(f"[NearMic] 识别出错: {e}")
        finally:
            self._has_speech = False
            self._processing = False
            if self._on_partial:
                self._on_partial("")

    def reset(self):
        """重置识别器"""
        self._cancel_commit_timer()
        self._buffer.clear()
        self._has_speech = False
        self._processing = False
        self._last_speech_ms = 0.0

    def get_final(self) -> str:
        """强制获取未完成的识别结果"""
        self._cancel_commit_timer()
        if len(self._buffer) >= MIN_COMMIT_BYTES:
            self._processing = True
            self._commit_utterance()
        return ""
