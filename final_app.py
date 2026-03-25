# final_app.py - 最终工作版本
import os
import numpy as np
from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit
import whisper

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

print("=" * 50)
print("正在加载Whisper模型...")
model = whisper.load_model("base")
print("✓ 模型加载完成！")
print("=" * 50)

# 简单的HTML页面（内置，不需要单独的模板文件）
HTML_PAGE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI实时语音转录</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
        }
        .card {
            background: white;
            border-radius: 20px;
            overflow: hidden;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        .header {
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .header p { opacity: 0.9; font-size: 14px; }
        .controls {
            padding: 30px;
            text-align: center;
            background: #f8f9fa;
        }
        button {
            padding: 12px 30px;
            font-size: 16px;
            margin: 0 10px;
            border: none;
            border-radius: 50px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s;
        }
        #startBtn {
            background: #4CAF50;
            color: white;
        }
        #stopBtn {
            background: #f44336;
            color: white;
        }
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .status {
            margin-top: 15px;
            padding: 10px;
            border-radius: 10px;
            background: white;
            display: inline-block;
            font-size: 14px;
        }
        .recording {
            color: #f44336;
            animation: pulse 1s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .transcript-section {
            padding: 30px;
        }
        .transcript-box {
            background: #f8f9fa;
            border-radius: 15px;
            padding: 20px;
            min-height: 300px;
            max-height: 400px;
            overflow-y: auto;
        }
        .transcript-item {
            background: white;
            padding: 12px;
            margin-bottom: 10px;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
            animation: slideIn 0.3s ease;
        }
        @keyframes slideIn {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        .timestamp {
            color: #999;
            font-size: 12px;
            margin-right: 10px;
        }
        .empty-state {
            text-align: center;
            color: #999;
            padding: 40px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <div class="header">
                <h1>🎤 AI实时语音转录</h1>
                <p>基于 OpenAI Whisper 的实时语音识别</p>
            </div>
            <div class="controls">
                <button id="startBtn" onclick="startRecording()">🎙️ 开始录音</button>
                <button id="stopBtn" onclick="stopRecording()" disabled>⏹️ 停止录音</button>
                <div>
                    <div class="status" id="status">⚪ 未开始录音</div>
                </div>
            </div>
            <div class="transcript-section">
                <h3>📝 实时转录结果：</h3>
                <div class="transcript-box" id="transcriptBox">
                    <div class="empty-state">
                        点击"开始录音"并说话，转录结果将实时显示在这里
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script>
        const socket = io();
        let audioContext = null;
        let mediaStream = null;
        let sourceNode = null;
        let processorNode = null;
        let isRecording = false;

        socket.on('connect', () => {
            console.log('✅ 已连接到服务器');
            updateStatus('已连接', 'success');
        });

        socket.on('transcript', (data) => {
            console.log('收到转录:', data.text);
            addTranscript(data.text, data.timestamp);
        });

        socket.on('recording_started', () => {
            console.log('录音已开始');
            updateUIForRecording(true);
        });

        socket.on('recording_stopped', () => {
            console.log('录音已停止');
            updateUIForRecording(false);
        });

        function addTranscript(text, timestamp) {
            const box = document.getElementById('transcriptBox');
            const emptyState = box.querySelector('.empty-state');
            if (emptyState) {
                box.innerHTML = '';
            }

            const div = document.createElement('div');
            div.className = 'transcript-item';
            const time = timestamp || new Date().toLocaleTimeString();
            div.innerHTML = `<span class="timestamp">[${time}]</span> ${escapeHtml(text)}`;
            box.appendChild(div);
            box.scrollTop = box.scrollHeight;

            // 只保留最近50条
            while (box.children.length > 50) {
                box.removeChild(box.firstChild);
            }
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        function updateStatus(msg, type) {
            const statusDiv = document.getElementById('status');
            statusDiv.textContent = msg;
        }

        function updateUIForRecording(recording) {
            const startBtn = document.getElementById('startBtn');
            const stopBtn = document.getElementById('stopBtn');
            const statusDiv = document.getElementById('status');

            if (recording) {
                startBtn.disabled = true;
                stopBtn.disabled = false;
                statusDiv.innerHTML = '🔴 录音中...';
                statusDiv.className = 'status recording';
            } else {
                startBtn.disabled = false;
                stopBtn.disabled = true;
                statusDiv.innerHTML = '⚪ 录音已停止';
                statusDiv.className = 'status';
            }
        }

        async function startRecording() {
            try {
                // 请求麦克风权限
                mediaStream = await navigator.mediaDevices.getUserMedia({ 
                    audio: {
                        sampleRate: 16000,
                        channelCount: 1,
                        echoCancellation: true,
                        noiseSuppression: true
                    } 
                });

                // 创建AudioContext
                audioContext = new (window.AudioContext || window.webkitAudioContext)({
                    sampleRate: 16000
                });

                // 创建音频源
                sourceNode = audioContext.createMediaStreamSource(mediaStream);

                // 创建ScriptProcessorNode来捕获音频数据
                processorNode = audioContext.createScriptProcessor(4096, 1, 1);

                // 收集音频数据的缓冲区
                let audioBuffer = [];

                processorNode.onaudioprocess = (event) => {
                    if (!isRecording) return;

                    const inputData = event.inputBuffer.getChannelData(0);
                    // 复制数据
                    const samples = new Float32Array(inputData.length);
                    for (let i = 0; i < inputData.length; i++) {
                        samples[i] = inputData[i];
                    }
                    audioBuffer.push(samples);

                    // 每收集到约2秒的数据就发送一次
                    const totalSamples = audioBuffer.reduce((sum, arr) => sum + arr.length, 0);
                    if (totalSamples >= 32000) { // 2秒 @ 16kHz
                        // 合并所有数据
                        const combined = new Float32Array(totalSamples);
                        let offset = 0;
                        for (const arr of audioBuffer) {
                            combined.set(arr, offset);
                            offset += arr.length;
                        }
                        audioBuffer = [];

                        // 转换为16-bit PCM并发送
                        const pcm16 = new Int16Array(combined.length);
                        for (let i = 0; i < combined.length; i++) {
                            let s = Math.max(-1, Math.min(1, combined[i]));
                            pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                        }

                        // 发送到服务器
                        socket.emit('audio_data', pcm16.buffer);
                    }
                };

                // 连接节点
                sourceNode.connect(processorNode);
                processorNode.connect(audioContext.destination);

                // 启动AudioContext
                await audioContext.resume();
                isRecording = true;

                socket.emit('start_recording');
                updateStatus('🔴 录音中...', 'recording');

            } catch (err) {
                console.error('启动失败:', err);
                alert('无法访问麦克风: ' + err.message);
            }
        }

        function stopRecording() {
            if (isRecording) {
                isRecording = false;

                if (processorNode) {
                    processorNode.disconnect();
                    processorNode = null;
                }
                if (sourceNode) {
                    sourceNode.disconnect();
                    sourceNode = null;
                }
                if (audioContext) {
                    audioContext.close();
                    audioContext = null;
                }
                if (mediaStream) {
                    mediaStream.getTracks().forEach(track => track.stop());
                    mediaStream = null;
                }

                socket.emit('stop_recording');
                updateStatus('⚪ 录音已停止', 'stopped');
            }
        }

        // 页面关闭时清理
        window.addEventListener('beforeunload', () => {
            if (isRecording) {
                stopRecording();
            }
        });
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    return render_template_string(HTML_PAGE)


@socketio.on('connect')
def handle_connect():
    print('✓ 客户端已连接')
    emit('connected', {'message': '连接成功'})


@socketio.on('start_recording')
def handle_start_recording():
    print('收到开始录音请求')
    emit('recording_started', {'status': 'started'})


@socketio.on('stop_recording')
def handle_stop_recording():
    print('收到停止录音请求')
    emit('recording_stopped', {'status': 'stopped'})


@socketio.on('audio_data')
def handle_audio_data(data):
    """处理音频数据 - 直接接收16-bit PCM"""
    try:
        print(f"收到音频数据: {len(data)} 字节")

        # 将bytes转换为int16数组
        audio_int16 = np.frombuffer(data, dtype=np.int16)
        print(f"音频采样点数: {len(audio_int16)}")

        if len(audio_int16) < 16000:  # 少于1秒，跳过
            print("音频太短，跳过")
            return

        # 转换为float32 (-1 到 1)
        audio_float32 = audio_int16.astype(np.float32) / 32768.0

        # 转录音频
        print("开始转录...")
        result = model.transcribe(
            audio_float32,
            language="zh",
            task="transcribe",
            fp16=False
        )
        text = result["text"].strip()

        if text:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"✓ 转录结果 [{timestamp}]: {text}")
            emit('transcript', {'text': text, 'timestamp': timestamp})

            # 保存到文件
            os.makedirs('logs', exist_ok=True)
            with open('logs/transcriptions.txt', 'a', encoding='utf-8') as f:
                f.write(f"[{timestamp}] {text}\n")
        else:
            print("未检测到语音")

    except Exception as e:
        print(f"处理音频错误: {e}")
        import traceback
        traceback.print_exc()


@socketio.on('disconnect')
def handle_disconnect():
    print('客户端已断开')


if __name__ == '__main__':
    os.makedirs('logs', exist_ok=True)
    print("=" * 50)
    print("AI实时转录应用启动中...")
    print(f"访问地址: http://localhost:5000")
    print("按 Ctrl+C 停止服务")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)