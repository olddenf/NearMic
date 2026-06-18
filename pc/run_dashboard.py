"""
NearMic PC 控制面板 — 同时启动 NearMic 引擎 + Web 控制面板
"""

import asyncio
import threading
import time

from near_mic import NearMic
from web_server import NearMicWebServer


def run_nearmic_in_thread(mic: NearMic, web: NearMicWebServer, loop: asyncio.AbstractEventLoop):
    """在后台线程中运行 NearMic，通过 callable 将事件发送到 web server"""

    def on_status(text):
        state = "idle"
        if "扫描" in text or "发现" in text:
            state = "scanning"
        elif "已连接" in text or "说话" in text:
            state = "connected"
        elif "离线" in text:
            state = "scanning"
        elif "已停止" in text:
            state = "idle"
        print(f"  [{time.strftime('%H:%M:%S')}] {text}")
        asyncio.run_coroutine_threadsafe(web.set_status(text, state), loop)

    def on_device_found(name, ip):
        asyncio.run_coroutine_threadsafe(web.device_found(name, ip), loop)

    def on_device_lost(name):
        asyncio.run_coroutine_threadsafe(web.device_lost(name), loop)

    def on_partial(text):
        print(f"  [{time.strftime('%H:%M:%S')}] 识别中: {text}")
        asyncio.run_coroutine_threadsafe(web.partial_text(text), loop)

    def on_final(text):
        asyncio.run_coroutine_threadsafe(web.final_text(text), loop)

    # 包计数心跳
    last_pkt = 0

    def packet_poller():
        nonlocal last_pkt
        while True:
            time.sleep(0.2)
            pkt = mic._packet_count
            if pkt != last_pkt:
                last_pkt = pkt
                asyncio.run_coroutine_threadsafe(web.update_packets(pkt), loop)

    mic.set_status_callback(on_status)
    mic.set_partial_callback(on_partial)
    mic.set_final_callback(on_final)
    mic.set_device_callback(on_found=on_device_found, on_lost=on_device_lost)

    mic.start()

    # 启动包计数轮询
    t = threading.Thread(target=packet_poller, daemon=True)
    t.start()


async def main():
    print("=" * 56)
    print("  NearMic — 手机说话，电脑出字")
    print("  PC 控制面板: http://localhost:1025")
    print("=" * 56)
    print()

    mic = NearMic(model_key="small")
    web = NearMicWebServer(mic=mic)

    loop = asyncio.get_running_loop()
    t = threading.Thread(target=run_nearmic_in_thread, args=(mic, web, loop), daemon=True)
    t.start()

    await web.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n  Bye!")
