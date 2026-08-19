<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Локальный шифрованный мессенджер</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 600px;
            margin: 20px auto;
            padding: 15px;
            background: #121212;
            color: #eee;
        }
        .card {
            background: #1e1e1e;
            padding: 15px;
            border-radius: 12px;
            margin-bottom: 15px;
            border: 1px solid #333;
        }
        textarea, input, button {
            width: 100%;
            padding: 12px;
            margin: 6px 0;
            border-radius: 8px;
            border: none;
            font-size: 16px;
            box-sizing: border-box;
        }
        input, textarea {
            background: #2a2a2a;
            color: #fff;
            border: 1px solid #444;
        }
        button {
            background: #0d6efd;
            color: white;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
        }
        button:hover {
            background: #0b5ed7;
        }
        button.secondary {
            background: #6c757d;
        }
        button.secondary:hover {
            background: #5a6268;
        }
        #chat {
            height: 320px;
            overflow-y: auto;
            background: #0a0a0a;
            padding: 12px;
            border-radius: 10px;
            border: 1px solid #333;
            margin: 10px 0;
        }
        .msg {
            padding: 6px 10px;
            margin: 4px 0;
            border-radius: 10px;
            max-width: 85%;
            word-wrap: break-word;
        }
        .msg.own {
            background: #0d6efd;
            align-self: flex-end;
            margin-left: auto;
            text-align: right;
        }
        .msg.other {
            background: #2a2a2a;
            align-self: flex-start;
        }
        .flex {
            display: flex;
            gap: 8px;
        }
        .flex > * {
            flex: 1;
        }
        .sdp-box {
            background: #1a1a1a;
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #444;
            font-size: 12px;
            max-height: 150px;
            overflow: auto;
            white-space: pre-wrap;
            word-break: break-all;
            color: #0f0;
        }
        .label {
            font-weight: bold;
            color: #aaa;
            margin-top: 8px;
        }
        .status {
            color: #0f0;
            font-size: 14px;
        }
    </style>
</head>
<body>

<h2 style="text-align:center;">🔒 Локальный мессенджер</h2>
<p style="text-align:center; color:#888;">Шифрование DTLS (WebRTC) · Без серверов</p>

<div class="card">
    <div style="display: flex; gap: 8px; flex-wrap: wrap;">
        <button onclick="createOffer()" style="flex:1;">📞 Создать комнату</button>
        <button onclick="showAnswerInput()" style="flex:1; background:#28a745;">📲 Войти по коду</button>
    </div>
    <div id="answerInputArea" style="display:none; margin-top:10px;">
        <textarea id="answerSDP" rows="3" placeholder="Вставьте код (SDP) от собеседника..."></textarea>
        <button onclick="acceptAnswer()" style="background:#28a745;">✅ Подключиться</button>
    </div>
</div>

<div class="card">
    <div class="label">📤 Ваш код (отправьте собеседнику):</div>
    <div id="mySDPArea" class="sdp-box" style="color:#ff0;">Нажмите "Создать комнату"</div>
    <button onclick="copySDP()" class="secondary" style="margin-top:6px;">📋 Скопировать код</button>
</div>

<div class="card">
    <div class="status" id="status">⚪ Ожидание подключения...</div>
    <div id="chat"></div>
    <div class="flex">
        <input id="msgInput" placeholder="Сообщение..." />
        <button onclick="sendMessage()" style="flex:0 0 80px;">Отправить</button>
    </div>
    <button onclick="sendFile()" class="secondary" style="margin-top:6px;">📎 Отправить файл</button>
    <input type="file" id="fileInput" style="display:none" onchange="handleFile(event)" />
</div>

<script>
    let pc, dc, channelReady = false;
    let mySDP = '';

    const config = {
        iceServers: [
            { urls: 'stun:stun.l.google.com:19302' },
            { urls: 'stun:stun1.l.google.com:19302' }
        ]
    };

    function log(msg, type = 'other') {
        const chat = document.getElementById('chat');
        const div = document.createElement('div');
        div.className = `msg ${type}`;
        div.textContent = msg;
        chat.appendChild(div);
        chat.scrollTop = chat.scrollHeight;
    }

    function status(text) {
        document.getElementById('status').textContent = '🔵 ' + text;
    }

    function createOffer() {
        if (pc) pc.close();
        pc = new RTCPeerConnection(config);
        dc = pc.createDataChannel('chat');
        setupChannel();

        pc.onicecandidate = e => {
            if (e.candidate) {
                // обновляем SDP с новыми кандидатами
                const sdp = JSON.stringify(pc.localDescription);
                document.getElementById('mySDPArea').textContent = sdp;
                mySDP = sdp;
            }
        };

        pc.createOffer()
            .then(offer => pc.setLocalDescription(offer))
            .then(() => {
                const sdp = JSON.stringify(pc.localDescription);
                document.getElementById('mySDPArea').textContent = sdp;
                mySDP = sdp;
                status('Ожидаем собеседника...');
                log('📡 Комната создана. Отправьте код собеседнику.');
            })
            .catch(e => log('Ошибка: ' + e.message));
    }

    function setupChannel() {
        dc.onopen = () => {
            channelReady = true;
            status('✅ Соединение установлено (защищено DTLS)');
            log('🔗 Канал открыт. Можно общаться!', 'own');
        };
        dc.onclose = () => {
            channelReady = false;
            status('❌ Канал закрыт');
        };
        dc.onmessage = e => {
            if (e.data instanceof ArrayBuffer) {
                const blob = new Blob([e.data]);
                const url = URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.href = url;
                link.download = 'файл_от_собеседника';
                link.textContent = '📎 Скачать файл';
                const chat = document.getElementById('chat');
                const div = document.createElement('div');
                div.className = 'msg other';
                div.appendChild(link);
                chat.appendChild(div);
                chat.scrollTop = chat.scrollHeight;
                log('📎 Получен файл', 'other');
            } else {
                log('👤 ' + e.data, 'other');
            }
        };
    }

    function showAnswerInput() {
        document.getElementById('answerInputArea').style.display = 'block';
    }

    function acceptAnswer() {
        const sdpText = document.getElementById('answerSDP').value.trim();
        if (!sdpText) return alert('Вставьте код от собеседника');
        try {
            const sdp = JSON.parse(sdpText);
            if (pc) pc.close();
            pc = new RTCPeerConnection(config);
            pc.ondatachannel = e => {
                dc = e.channel;
                setupChannel();
            };
            pc.setRemoteDescription(new RTCSessionDescription(sdp))
                .then(() => pc.createAnswer())
                .then(answer => pc.setLocalDescription(answer))
                .then(() => {
                    const answerSDP = JSON.stringify(pc.localDescription);
                    document.getElementById('mySDPArea').textContent = answerSDP;
                    mySDP = answerSDP;
                    status('Ожидаем финализацию...');
                    log('📡 Ответ создан. Отправьте ваш код собеседнику.');
                })
                .catch(e => log('Ошибка: ' + e.message));
            document.getElementById('answerInputArea').style.display = 'none';
        } catch (e) {
            alert('Неверный формат кода. Скопируйте целиком.');
        }
    }

    function copySDP() {
        const text = document.getElementById('mySDPArea').textContent;
        if (!text || text === 'Нажмите "Создать комнату"') return alert('Сначала создайте комнату или ответьте на подключение');
        navigator.clipboard.writeText(text).then(() => {
            alert('✅ Код скопирован в буфер обмена');
        }).catch(() => {
            // fallback
            const area = document.createElement('textarea');
            area.value = text;
            document.body.appendChild(area);
            area.select();
            document.execCommand('copy');
            document.body.removeChild(area);
            alert('✅ Код скопирован');
        });
    }

    function sendMessage() {
        const input = document.getElementById('msgInput');
        const text = input.value.trim();
        if (!text) return;
        if (!channelReady || !dc || dc.readyState !== 'open') {
            alert('Соединение не установлено или канал закрыт');
            return;
        }
        dc.send(text);
        log('📤 ' + text, 'own');
        input.value = '';
    }

    function sendFile() {
        if (!channelReady || !dc || dc.readyState !== 'open') {
            alert('Соединение не установлено');
            return;
        }
        document.getElementById('fileInput').click();
    }

    function handleFile(event) {
        const file = event.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = e => {
            const buffer = e.target.result;
            if (dc && dc.readyState === 'open') {
                dc.send(buffer);
                log('📤 Отправлен файл: ' + file.name + ' (' + file.size + ' байт)', 'own');
            }
        };
        reader.readAsArrayBuffer(file);
        event.target.value = '';
    }

    // Автоматическая обработка входящего SDP (если вставили в поле)
    window.addEventListener('load', () => {
        status('⚪ Готов. Создайте комнату или введите код собеседника.');
    });
</script>
</body>
</html>