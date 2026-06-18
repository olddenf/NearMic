r"""
NearMic PC 客户端打包脚本
用法: python build_exe.py
输出: dist/NearMic-PC/
"""

import os
import shutil
import subprocess
import sys

APP_NAME = "NearMic-PC"
ENTRY_POINT = "run_dashboard.py"

# 源目录
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "dist", APP_NAME)

# PyInstaller 参数
EXTRA_ARGS = [
    # 入口
    ENTRY_POINT,
    f"--name={APP_NAME}",
    "--onedir",                    # 目录模式（FunASR/modelscope 依赖复杂，需要此模式）
    "--console",                   # 保留控制台窗口（显示日志）

    # 附加数据文件
    "--add-data", f"dashboard.html{os.pathsep}.",
    "--add-data", f"favicon.png{os.pathsep}.",

    # 应用图标
    "--icon", "icon.ico",

    # 隐藏导入（PyInstaller 无法自动发现的模块）
    "--hidden-import", "funasr",
    "--collect-all", "funasr",
    "--hidden-import", "funasr_recognizer",
    "--hidden-import", "modelscope",
    "--collect-all", "modelscope",
    "--hidden-import", "omegaconf",
    "--hidden-import", "librosa",
    "--hidden-import", "sentencepiece",
    "--hidden-import", "scipy.signal",
    "--hidden-import", "soundfile",
    "--hidden-import", "jieba",
    "--hidden-import", "tensorboardX",
    "--hidden-import", "tiktoken",
    "--hidden-import", "kaldiio",
    "--hidden-import", "umap",
    "--hidden-import", "torch_complex",
    "--hidden-import", "websockets",
    "--hidden-import", "pynput.keyboard._win32",
    "--hidden-import", "pynput.keyboard._xorg",
    "--hidden-import", "pynput.mouse._win32",
    "--hidden-import", "zeroconf._utils.ipaddress",
    "--hidden-import", "zeroconf._handlers.answers",

    # 忽略不必要的模块（减小体积）
    "--exclude-module", "playwright",
    "--exclude-module", "panel",
    "--exclude-module", "bokeh",
    "--exclude-module", "selenium",
    "--exclude-module", "sphinx",
    "--exclude-module", "botocore",
    "--exclude-module", "babel",
    "--exclude-module", "sklearn",
    "--exclude-module", "skimage",
    "--exclude-module", "matplotlib",
    "--exclude-module", "PIL",
    "--exclude-module", "PyQt5",
    "--exclude-module", "PySide2",
    "--exclude-module", "scipy.spatial",
    "--exclude-module", "scipy.optimize",
    "--exclude-module", "scipy.special",
    "--exclude-module", "scipy.linalg",
    "--exclude-module", "scipy.integrate",
    "--exclude-module", "scipy.interpolate",
    "--exclude-module", "scipy.io",
    "--exclude-module", "scipy.stats",
    "--exclude-module", "scipy.signal",
    "--exclude-module", "scipy.ndimage",
    "--exclude-module", "scipy.fft",
    "--exclude-module", "torchvision",
    "--exclude-module", "tensorflow",
    "--exclude-module", "IPython",
    "--exclude-module", "notebook",
    "--exclude-module", "jupyter",

    # 清理
    "--clean",
    "--noconfirm",
]

def main():
    print("=" * 60)
    print(f"  构建 {APP_NAME}")
    print("  输出目录:", OUT_DIR)
    print("=" * 60)
    print()

    # 清理旧构建
    for d in ["build", "dist"]:
        p = os.path.join(HERE, d)
        if os.path.exists(p):
            print(f"  清理 {d}/...")
            shutil.rmtree(p)

    # 执行 PyInstaller（优先用系统 PATH 中的 pyinstaller）
    pyi = shutil.which("pyinstaller")
    if not pyi:
        pyi = shutil.which("pyinstaller.exe")
    if not pyi:
        pyi = os.path.join(os.path.dirname(sys.executable), "Scripts", "pyinstaller.exe")
    cmd = [pyi] + EXTRA_ARGS
    print(f"  运行: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, cwd=HERE)
    if result.returncode != 0:
        print(f"\n  [错误] 构建失败 (exit code {result.returncode})")
        sys.exit(1)

    # 验证输出
    exe_path = os.path.join(OUT_DIR, f"{APP_NAME}.exe")
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\n  [完成] {APP_NAME}.exe 构建成功!")
        print(f"  路径: {exe_path}")
        print(f"  大小: {size_mb:.1f} MB")

        # 列出目录内容
        files = os.listdir(OUT_DIR)
        print(f"  目录内容 ({len(files)} 项):")
        for f in sorted(files):
            fp = os.path.join(OUT_DIR, f)
            sz = os.path.getsize(fp) / (1024 * 1024)
            print(f"    {f} ({sz:.1f} MB)" if os.path.isfile(fp) else f"    {f}/")
    else:
        print(f"\n  [错误] 未找到输出文件: {exe_path}")
        sys.exit(1)

if __name__ == "__main__":
    main()
