# NearMic 设计方案（修订版）

## 一句话描述

手机说话 → 自动发现连接电脑 → 文字直接出现在输入光标处

## 整体架构

```
┌──────────────────────┐       mDNS 自动发现        ┌──────────────────────────┐
│    Android 手机端      │ ◄──────────────────────►  │      Windows PC 端        │
│                      │       TCP 音频流传输        │                          │
│  ┌────────────────┐   │  ──────────────────────►  │  ┌────────────────────┐  │
│  │ AudioRecord     │   │                           │  │ mDNS Listener      │  │
│  │ (PCM 16bit      │   │                           │  │ (自动发现手机)     │  │
│  │  44100Hz mono)  │   │                           │  └────────┬───────────┘  │
│  └───────┬────────┘   │                           │           │              │
│          │            │                           │  ┌────────▼───────────┐  │
│  ┌───────▼────────┐   │                           │  │ TCP Audio Receiver │  │
│  │ ServerSocket    │   │                           │  │ (接收 PCM 数据)    │  │
│  │ (TCP 端口)      │   │                           │  └────────┬───────────┘  │
│  └───────┬────────┘   │                           │           │              │
│          │            │                           │  ┌────────▼───────────┐  │
│  ┌───────▼────────┐   │                           │  │ Vosk 流式语音识别   │  │
│  │ JmDNS           │   │                           │  │ (离线, 中文, 低延迟) │  │
│  │ (mDNS 广播)    │   │                           │  └────────┬───────────┘  │
│  └────────────────┘   │                           │           │              │
└──────────────────────┘                           │  ┌────────▼───────────┐  │
                                                   │  │ 键盘模拟输入       │  │
                                                   │  │ (光标处出字)       │  │
                                                   │  └────────────────────┘  │
                                                   └──────────────────────────┘
```

## 一、Android 端（NearMic-Android）

### 技术栈
- **语言**: Kotlin
- **最低 SDK**: Android 8.0 (API 26)
- **构建**: Gradle + Kotlin DSL
- **依赖**: `org.jmdns:jmdns:3.5.9`（仅此一个）

### 核心逻辑

```
用户点 Start
  → 启动前台 Service
    → AudioRecord 开始采集 PCM（44100Hz, 16bit, mono）
    → ServerSocket 打开，监听端口 1024
    → JmDNS 广播服务 _nearmic._tcp.local.
      → 携带：设备名、IP、端口号

等待 PC 连接
  → TCP 连接建立后，持续发送 PCM 数据包
  → 包头 4 字节 = 数据长度（小端序） + 裸 PCM 数据

用户点 Stop → 全部释放
```

### 数据包格式
```
[4字节长度(int, LE)] [PCM数据(byte[])]
```

## 二、PC 端（NearMic-PC）

### 技术栈
- **语言**: Python 3.11+
- **依赖**:
  - `python-zeroconf` — mDNS 监听
  - `vosk` — 离线语音识别（Vosk 中文模型）
  - `pynput` — 键盘模拟输入
  - `pystray` — 系统托盘
- **模型**: Vosk 中文语音模型（~50MB，自动下载或用国内镜像）

### 核心逻辑

```
启动 → 驻留系统托盘
  → 监听 mDNS _nearmic._tcp.local.
  → 发现手机 → 自动提取 IP:Port
  → 自动建立 TCP 连接
  → 持续接收 PCM 数据
  → 送入 Vosk 流式识别
  → 识别出文字 → pynput 模拟键盘敲入光标位置

手机断开 → 等待重新发现
```

### 延迟分析
```
AudioRecord 采集缓冲区     ~30ms
TCP 局域网传输             ~5ms
Vosk 流式识别             ~100-200ms
键盘模拟                  ~1ms
────────────────────────
端到端延迟                ~150-250ms
```
日常对话感知不到延迟。

## 三、外部依赖汇总

| 组件 | 依赖 | 原因 |
|------|------|------|
| Android 端 | JmDNS 库 | mDNS 广播，Gradle 自动拉取 |
| PC 端 | Vosk + 中文模型 | 离线语音识别 |
| PC 端 | python-zeroconf | mDNS 监听 |
| PC 端 | pynput | 模拟键盘输出到光标 |
| PC 端 | pystray | 系统托盘图标 |
| PC 端 | Python 3.11+ | 运行时环境 |

**零外部商业依赖，零安装包，全部免费开源。**

## 四、项目目录结构

```
D:\Programs\NearMic\
├── PLAN.md
├── android/             ← Android Studio 项目
│   ├── build.gradle.kts
│   ├── settings.gradle.kts
│   ├── gradle.properties
│   └── app/
│       ├── build.gradle.kts
│       └── src/main/
│           ├── AndroidManifest.xml
│           ├── java/com/nearmic/
│           │   ├── MainActivity.kt
│           │   ├── MicCaptureService.kt
│           │   ├── AudioCaptureEngine.kt
│           │   └── MdnsPublisher.kt
│           └── res/
│               └── layout/activity_main.xml
│
└── pc/                  ← Python 项目
    ├── main.py           ← 入口
    ├── near_mic.py       ← 主逻辑
    ├── mdns_scanner.py   ← mDNS 监听
    ├── tcp_receiver.py   ← TCP 接收音频
    ├── speech_recognizer.py  ← Vosk 识别
    └── keyboard_output.py    ← 键盘模拟输出
```

## 五、实施步骤

### 阶段一：PC 端先行（因为 Python 快，方便测试）
1. 实现 mDNS 监听（自动发现）
2. 实现 Vosk 流式语音识别
3. 实现键盘模拟输出
4. 系统托盘集成

### 阶段二：Android 端
1. 搭建 Android 项目
2. 实现 AudioRecord 采集
3. 实现 ServerSocket + TCP 发送
4. 实现 JmDNS 广播
5. 极简 UI

### 阶段三：联调
1. 同一 Wi-Fi 下自动发现 + 自动连接
2. 端到端测试：手机说话 → 电脑出字
3. 延迟和稳定性调优
