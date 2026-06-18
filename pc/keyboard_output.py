"""键盘模拟输出：在光标位置输入文字"""

import time
from pynput.keyboard import Controller, Key

_keyboard = Controller()


def type_text(text: str):
    """在当前光标位置输入文字"""
    if not text or not text.strip():
        return
    try:
        _keyboard.type(text)
    except Exception as e:
        print(f"[NearMic] 键盘输出错误: {e}")
