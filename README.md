# NearMic

> 手机说话，电脑出字。

把你的手机变成无线麦克风。对着手机说话，文字实时出现在电脑的光标位置。零配置、零云端、零延迟。

## 原理

```
手机麦克风 → WiFi → PC 本地 ASR (FunASR Paraformer) → 键盘输出
```

## 下载

### Android

下载 APK 安装到手机，打开后点击麦克风按钮。

### Windows

下载 ZIP 压缩包，解压后双击 `NearMic-PC.exe`，浏览器打开 `http://localhost:1025` 即可。

首次运行会自动下载识别模型（约 1GB），只需等待一次。

## 使用

1. 手机和电脑连接同一 WiFi
2. 电脑上运行 NearMic-PC.exe
3. 浏览器打开 `http://localhost:1025`
4. 手机打开 NearMic 点击启动
5. 把光标放在任意输入框，对着手机说话

## 构建

```bash
# PC 端打包
cd pc
pip install -r requirements.txt
python build_exe.py

# Android 端
# 用 Android Studio 打开 android/ 目录编译
```

## 技术栈

- **手机端**: Android (Kotlin), TCP Socket 音频流
- **PC 端**: Python, FunASR (Paraformer), WebSocket
- **发现**: mDNS (Zeroconf)
- **传输**: TCP (PCM 16kHz 16bit mono)

## 协议

MIT License
