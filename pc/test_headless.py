"""NearMic 命令行测试版 — 不依赖系统托盘"""

import time
import sys
from near_mic import NearMic

def status_callback(text):
    print(f"[状态] {text}")

print("=" * 50)
print("NearMic 命令行测试版")
print("确保手机已打开 NearMic 并点击了「启动」")
print("=" * 50)

mic = NearMic()
mic.set_status_callback(status_callback)
mic.start()

print("\n正在等待设备... (按 Ctrl+C 退出)\n")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n正在停止...")
    mic.stop()
    print("已退出")
