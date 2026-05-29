# Whisper Realtime Transcribe

基于 OpenAI Whisper、Flask 和 Socket.IO 的实时语音转录 Web 应用。项目通过浏览器采集语音，将音频片段发送到后端，后端使用 Whisper 模型进行中文语音识别，并将转录结果实时返回到页面，同时保存到本地日志文件。

## 项目简介

本项目适合用于学习和演示本地化语音识别流程，包括：

- 浏览器端录音与实时交互；
- Flask Web 服务；
- Flask-SocketIO 双向通信；
- Whisper 语音识别模型调用；
- 转录结果实时展示与本地保存。

当前默认使用 Whisper `base` 模型，并指定中文转录模式。

## 功能特性

- **实时语音转录**：前端发送音频数据，后端按音频片段进行识别。
- **中文识别**：默认设置 `language="zh"`。
- **Web 页面交互**：提供开始录音、停止录音、状态显示和转录结果展示。
- **Socket.IO 通信**：前后端通过事件进行连接、录音状态同步和转录结果推送。
- **本地日志保存**：识别结果会追加保存到 `logs/transcriptions.txt`。
- **本地部署简单**：运行 `final_app.py` 后即可通过浏览器访问。

## 技术栈

- Python
- Flask
- Flask-SocketIO
- NumPy
- OpenAI Whisper
- HTML / JavaScript

## 项目结构

```text
whisper-realtime-transcribe/
├── final_app.py              # Flask + Socket.IO + Whisper 主程序
├── templates/
│   └── index.html            # 页面模板或前端页面参考
├── logs/
│   └── transcriptions.txt    # 转录日志文件
└── README.md                 # 项目说明文档
```

## 环境要求

建议环境：

- Python 3.8+
- pip
- ffmpeg
- 可用麦克风
- 浏览器，建议使用 Chrome 或 Edge

Whisper 可以在 CPU 上运行，但实时性会受到影响；如果有 NVIDIA GPU 和合适的 PyTorch/CUDA 环境，转录速度会更好。

## 安装步骤

### 1. 克隆项目

```bash
git clone https://github.com/RidaCao/whisper-realtime-transcribe.git
cd whisper-realtime-transcribe
```

### 2. 创建虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

Linux / macOS：

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. 安装 Python 依赖

```bash
pip install -U pip
pip install flask flask-socketio numpy openai-whisper eventlet
```

如果后续希望固定依赖版本，可以新增 `requirements.txt`：

```txt
flask
flask-socketio
numpy
openai-whisper
eventlet
```

然后使用：

```bash
pip install -r requirements.txt
```

### 4. 安装 ffmpeg

Ubuntu / Debian：

```bash
sudo apt update
sudo apt install ffmpeg
```

macOS：

```bash
brew install ffmpeg
```

Windows 可以使用 Chocolatey：

```powershell
choco install ffmpeg
```

也可以使用 Scoop：

```powershell
scoop install ffmpeg
```

安装完成后，检查是否可用：

```bash
ffmpeg -version
```

## 运行项目

```bash
python final_app.py
```

启动成功后，终端会显示类似信息：

```text
正在加载Whisper模型...
✓ 模型加载完成！
AI实时转录应用启动中...
访问地址: http://localhost:5000
```

然后在浏览器中打开：

```text
http://localhost:5000
```

点击页面中的“开始录音”，允许浏览器访问麦克风后开始说话，识别结果会显示在页面中，并保存到：

```text
logs/transcriptions.txt
```

## 工作流程

1. 浏览器访问 Flask 页面。
2. 前端通过 Socket.IO 连接后端。
3. 用户点击开始录音。
4. 浏览器采集麦克风音频，并将音频片段发送给后端。
5. 后端接收 16-bit PCM 音频数据。
6. 后端将音频转换为 `float32` 格式。
7. Whisper 模型执行中文语音转录。
8. 后端通过 Socket.IO 将转录文本返回前端。
9. 转录结果追加写入 `logs/transcriptions.txt`。

## 主要 Socket.IO 事件

| 事件名 | 方向 | 说明 |
|---|---|---|
| `connect` | 前端 → 后端 | 客户端连接服务器 |
| `start_recording` | 前端 → 后端 | 请求开始录音 |
| `stop_recording` | 前端 → 后端 | 请求停止录音 |
| `audio_data` | 前端 → 后端 | 上传音频片段，后端进行识别 |
| `transcript` | 后端 → 前端 | 返回转录文本和时间戳 |
| `disconnect` | 前端 → 后端 | 客户端断开连接 |

## 模型配置

当前代码中默认加载 Whisper `base` 模型：

```python
model = whisper.load_model("base")
```

可以根据机器性能修改为其他模型：

```python
model = whisper.load_model("tiny")    # 更快，精度较低
model = whisper.load_model("small")   # 精度更高，速度更慢
model = whisper.load_model("medium")  # 需要更强硬件
```

转录时当前默认使用中文：

```python
result = model.transcribe(
    audio_float32,
    language="zh",
    task="transcribe",
    fp16=False
)
```

如果需要自动识别语言，可以去掉 `language="zh"`。

## 日志说明

转录结果会保存在：

```text
logs/transcriptions.txt
```

格式示例：

```text
[22:16:39] 你看这样东西我们
[22:16:45] 超级多快时间
```

如果项目公开发布，建议不要提交真实录音转录内容，可以在 `.gitignore` 中加入：

```gitignore
logs/*.txt
__pycache__/
.venv/
*.pyc
```

## 常见问题

### 1. 第一次启动很慢

第一次运行时 Whisper 需要加载或下载模型文件，耗时较长是正常现象。

### 2. 浏览器没有录音权限

请检查浏览器是否允许当前网页访问麦克风。建议使用 Chrome 或 Edge，并在地址栏左侧权限设置中允许麦克风权限。

### 3. CPU 运行速度慢

Whisper 在 CPU 上可以运行，但实时转录会比较慢。可以尝试使用 `tiny` 模型提高速度：

```python
model = whisper.load_model("tiny")
```

### 4. 安装 Whisper 报错

请先确认：

- Python 版本符合要求；
- pip 已更新；
- ffmpeg 已安装并加入系统 PATH；
- Windows 环境下可尝试安装 Rust 或 Visual Studio Build Tools。

### 5. 无法访问页面

确认程序已运行，并访问：

```text
http://localhost:5000
```

如果部署在服务器上，需要确认安全组、防火墙和端口 `5000` 是否开放。

## 后续优化方向

- 增加 `requirements.txt`，方便一键安装依赖；
- 增加 `.gitignore`，避免提交虚拟环境、缓存和转录日志；
- 将内嵌 HTML 页面拆分到 `templates/index.html`；
- 增加前端音频采样率提示和错误处理；
- 支持多语言自动识别；
- 支持选择 Whisper 模型大小；
- 支持导出 `.txt`、`.srt` 或 `.json` 转录文件；
- 增加 Docker 部署方式；
- 增加 HTTPS 支持，便于浏览器在公网环境下访问麦克风。

## 许可证

当前仓库暂未声明 License。正式开源前建议添加一个开源许可证，例如 MIT License。
