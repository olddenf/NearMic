"""NearMic PC 端入口 — 控制台模式 / 系统托盘模式"""

import io
import sys
import threading
import time

from near_mic import NearMic

# 不同模式下的主函数


def console_mode(model="small"):
    """控制台模式：在 CMD 窗口中运行，显示实时状态"""
    import signal

    running = True

    def handle_exit(sig, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_exit)

    print("=" * 56)
    print("  NearMic — 手机说话，电脑出字")
    print("=" * 56)
    print()
    print("  [1] 手机打开 NearMic，点「启动」")
    print("  [2] 光标放在你想要输入的位置")
    print("  [3] 对着手机说话")
    print()
    print("  按 Ctrl+C 退出")
    print("=" * 56)
    print()

    last_partial = ""

    def on_status(text):
        print(f"  [{time.strftime('%H:%M:%S')}] {text}")

    def on_partial(text):
        nonlocal last_partial
        if text != last_partial:
            last_partial = text
            print(f"  [{time.strftime('%H:%M:%S')}] 识别中: {text}")

    mic = NearMic(model_key=model)
    mic.set_status_callback(on_status)
    mic.set_partial_callback(on_partial)

    print(f"  正在启动 (模型: {model})...")
    mic.start()

    # 状态刷新循环
    while running:
        try:
            time.sleep(1)
            pkt = mic._packet_count
            conn = "已连接" if mic.receiver.connected else "未连接"
            if mic.receiver.connected:
                print(f"\r  [{time.strftime('%H:%M:%S')}] {conn} | 音频包: {pkt}", end="", flush=True)
            else:
                print(f"\r  [{time.strftime('%H:%M:%S')}] {conn}", end="", flush=True)
        except KeyboardInterrupt:
            break

    print("\n\n  正在停止...")
    mic.stop()
    print("  已退出")


def tray_mode(model="small"):
    """系统托盘模式（GUI 版本）"""
    try:
        import tkinter as tk
        from tkinter import ttk
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        print("系统托盘模式需要 pystray 和 Pillow 库")
        print("请运行: pip install pystray Pillow")
        sys.exit(1)

    def create_tray_icon(size=64):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cx, cy = size // 2, size // 2 - 4
        bw, bh = 16, 22
        draw.rounded_rectangle(
            [cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2],
            radius=4, fill=(100, 180, 255, 255),
        )
        draw.rectangle(
            [cx - 10, cy + bh // 2, cx + 10, cy + bh // 2 + 4],
            fill=(100, 180, 255, 255),
        )
        draw.ellipse(
            [cx - 8, cy + bh // 2 - 2, cx + 8, cy + bh // 2 + 6],
            fill=(100, 180, 255, 255),
        )
        return img

    root = tk.Tk()
    root.title("NearMic")
    root.geometry("320x140")
    root.resizable(False, False)

    status_var = tk.StringVar(value="就绪")
    status_label = ttk.Label(
        root, textvariable=status_var, font=("微软雅黑", 12), anchor="center"
    )
    status_label.pack(expand=True, fill="both", padx=20, pady=(20, 5))

    device_var = tk.StringVar(value="等待设备...")
    device_label = ttk.Label(
        root, textvariable=device_var, font=("微软雅黑", 10),
        foreground="gray", anchor="center"
    )
    device_label.pack(expand=True, fill="both", padx=20, pady=(0, 10))

    near_mic = NearMic(model)
    running = [False]

    def on_status(text):
        root.after(0, lambda: status_var.set(text))

    near_mic.set_status_callback(on_status)

    def toggle():
        if running[0]:
            running[0] = False
            btn_toggle.config(text="启动 NearMic")
            near_mic.stop()
            status_var.set("已停止")
            device_var.set("等待设备...")
        else:
            running[0] = True
            btn_toggle.config(text="停止")
            near_mic.start()

    def hide_window():
        root.withdraw()

    def show_window():
        root.deiconify()
        root.lift()

    def quit_app():
        running[0] = False
        near_mic.stop()
        if tray_icon:
            tray_icon.stop()
        root.quit()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", hide_window)

    btn_toggle = ttk.Button(root, text="启动 NearMic", command=toggle)
    btn_toggle.pack(pady=(0, 15))

    tray_icon = pystray.Icon(
        "NearMic",
        create_tray_icon(),
        "NearMic - 手机语音输入",
        menu=pystray.Menu(
            pystray.MenuItem("显示窗口", show_window, default=True),
            pystray.MenuItem("退出", quit_app),
        ),
    )

    threading.Thread(target=tray_icon.run, daemon=True).start()
    root.mainloop()


if __name__ == "__main__":
    mode = "console"  # 默认控制台模式

    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()

    model = "small"
    if len(sys.argv) > 2:
        model = sys.argv[2].lower()

    if mode == "tray":
        tray_mode(model)
    else:
        console_mode(model)
