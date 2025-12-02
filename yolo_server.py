import os
import sys
import argparse
import glob
import time
import threading
import io
import cv2
import numpy as np
import requests
import subprocess # Para rodar comandos do sistema
import re         # Para encontrar o link no texto
import webbrowser # NOVO: Para abrir o navegador automaticamente
from flask import Flask, Response
from ultralytics import YOLO

# --- CONFIGURAÇÃO DO TELEGRAM E FLASK ---
TELEGRAM_TOKEN = "8033374974:AAGYkGnAuDSGQm04hZApTh5KwHoncNGtofY"
TELEGRAM_CHAT_ID = "6603970896"
ALERT_INTERVAL = 30  # Intervalo em segundos entre alertas

# Inicializa o Flask
app = Flask(__name__)
output_frame = None
lock = threading.Lock()

# Define argumentos de linha de comando
parser = argparse.ArgumentParser()
parser.add_argument('--model', help='Caminho para o arquivo do modelo YOLO', required=True)
parser.add_argument('--source', help='Fonte da imagem (0 para webcam)', required=True)
parser.add_argument('--thresh', help='Limiar de confiança', default=0.5)
parser.add_argument('--resolution', help='Resolução WxH', default=None)
args = parser.parse_args()

model_path = args.model
img_source = args.source
min_thresh = float(args.thresh)
user_res = args.resolution

# Verifica o modelo
if not os.path.exists(model_path):
    print('ERRO: Caminho do modelo inválido.')
    sys.exit(0)

# Carrega o modelo
print("Carregando modelo YOLO...")
model = YOLO(model_path, task='detect')
labels = model.names

# Configura resolução
resize = False
if user_res:
    resize = True
    resW, resH = int(user_res.split('x')[0]), int(user_res.split('x')[1])
else:
    resW, resH = 640, 480 # Padrão para streaming

# Configura a fonte (Webcam ou Vídeo)
source_type = 'unknown'
if img_source.isdigit():
    source_type = 'usb'
    cap = cv2.VideoCapture(int(img_source))
elif os.path.isfile(img_source):
    source_type = 'video'
    cap = cv2.VideoCapture(img_source)
else:
    print("Fonte não suportada. Use arquivo de vídeo ou índice da webcam (ex: '0').")
    sys.exit(0)

if user_res:
    cap.set(3, resW)
    cap.set(4, resH)

bbox_colors = [(164,120,87), (68,148,228), (93,97,209), (178,182,133), (88,159,106)]

# Variáveis globais de controle
last_alert_time = 0

def send_telegram_alert(frame_image):
    """Envia mensagem e foto para o Telegram em background"""
    try:
        _, img_encoded = cv2.imencode('.jpg', frame_image)
        img_bytes = io.BytesIO(img_encoded.tobytes())
        
        url_photo = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
        files = {'photo': ('alert.jpg', img_bytes, 'image/jpeg')}
        data = {'chat_id': TELEGRAM_CHAT_ID, 'caption': '⚠️ ALERTA: Pessoa detectada pelo HorusYolo!'}
        
        requests.post(url_photo, data=data, files=files)
        print("✅ Alerta enviado para o Telegram!")
            
    except Exception as e:
        print(f"Falha na conexão com Telegram: {e}")

def detect_loop():
    """Loop principal de detecção"""
    global output_frame, last_alert_time
    
    while True:
        ret, frame = cap.read()
        if not ret:
            if source_type == 'video':
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            else:
                break

        if resize:
            frame = cv2.resize(frame, (resW, resH))

        results = model(frame, verbose=False, conf=min_thresh)
        detections = results[0].boxes
        person_detected = False

        for i in range(len(detections)):
            xyxy = detections[i].xyxy.cpu().numpy().squeeze().astype(int)
            classidx = int(detections[i].cls.item())
            classname = labels[classidx]
            conf = detections[i].conf.item()

            if classname == 'person' or classidx == 0:
                person_detected = True

            color = bbox_colors[classidx % len(bbox_colors)]
            cv2.rectangle(frame, (xyxy[0], xyxy[1]), (xyxy[2], xyxy[3]), color, 2)
            
            label = f'{classname}: {int(conf*100)}%'
            labelSize, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (xyxy[0], xyxy[1]-20), (xyxy[0]+labelSize[0], xyxy[1]), color, -1)
            cv2.putText(frame, label, (xyxy[0], xyxy[1]-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

        current_time = time.time()
        if person_detected and (current_time - last_alert_time > ALERT_INTERVAL):
            threading.Thread(target=send_telegram_alert, args=(frame.copy(),)).start()
            last_alert_time = current_time

        with lock:
            output_frame = frame.copy()

def generate():
    """Gera o stream de vídeo otimizado"""
    global output_frame
    while True:
        with lock:
            if output_frame is None:
                continue
            # Qualidade 60% para economizar banda
            (flag, encodedImage) = cv2.imencode(".jpg", output_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
            if not flag:
                continue
        yield(b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + 
              bytearray(encodedImage) + b'\r\n')
        time.sleep(0.05)

@app.route("/")
def index():
    html_template = """
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>HorusYolo - Monitoramento</title>
        <style>
            body{background:#121212;color:white;font-family:sans-serif;display:flex;flex-direction:column;align-items:center;margin:0;min-height:100vh;}
            header{width:100%;padding:20px;background:#1f1f1f;display:flex;justify-content:space-between;align-items:center;box-sizing:border-box;}
            .live{color:#ff4444;background:rgba(255,68,68,0.1);padding:5px 12px;border-radius:20px;border:1px solid rgba(255,68,68,0.3);font-weight:bold;}
            .container{padding:20px;width:100%;max-width:800px;text-align:center;}
            img{width:100%;border-radius:10px;border:1px solid #333;box-shadow:0 4px 20px rgba(0,0,0,0.6);}
            .btn{background:#4494e8;color:white;padding:10px 20px;border-radius:8px;text-decoration:none;display:inline-block;margin-top:20px;}
        </style>
    </head>
    <body>
        <header><div>🦅 HorusYolo</div><div class="live">● AO VIVO</div></header>
        <div class="container">
            <img src="/video_feed">
            <a href="https://t.me/HorusYolo_bot" target="_blank" class="btn">🤖 Abrir Bot Telegram</a>
        </div>
    </body>
    </html>
    """
    return html_template

@app.route("/video_feed")
def video_feed():
    return Response(generate(), mimetype = "multipart/x-mixed-replace; boundary=frame")

# --- FUNÇÃO NOVA: Inicia Cloudflare e Abre Navegador ---
def start_cloudflare_tunnel():
    print("🔗 Iniciando Cloudflare Tunnel em segundo plano...")
    try:
        # Roda o comando 'cloudflared' instalado no sistema
        process = subprocess.Popen(
            ["cloudflared", "tunnel", "--url", "http://localhost:5000"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Lê a saída do erro (o Cloudflare imprime o link no stderr) para achar a URL
        for line in iter(process.stderr.readline, ''):
            if ".trycloudflare.com" in line:
                # Usa Regex para limpar e pegar só o link
                url_match = re.search(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', line)
                if url_match:
                    url = url_match.group(0)
                    print("\n" + "="*60)
                    print(f"🚀 SEU LINK PÚBLICO ESTÁ PRONTO:")
                    print(f"👉 {url}")
                    print("="*60 + "\n")
                    # --- ALTERAÇÃO AQUI: PAUSA DE 5 SEGUNDOS ---
                    print("⏳ Aguardando propagação do DNS...")
                    time.sleep(10)
                    
                    # --- AQUI ESTÁ A ALTERAÇÃO: ABRE O NAVEGADOR AUTOMATICAMENTE ---
                    print("🌐 Abrindo navegador...")
                    webbrowser.open(url)
                    break
    except FileNotFoundError:
        print("\n❌ ERRO: O comando 'cloudflared' não foi encontrado.")
        print("Certifique-se de que instalou e reiniciou o terminal.")

if __name__ == '__main__':
    # 1. Inicia Detecção YOLO
    t_detect = threading.Thread(target=detect_loop)
    t_detect.daemon = True
    t_detect.start()
    
    # 2. Inicia Túnel Cloudflare (NOVO)
    t_tunnel = threading.Thread(target=start_cloudflare_tunnel)
    t_tunnel.daemon = True
    t_tunnel.start()

    print(f"🦅 HorusYolo Iniciado! Aguarde a abertura do navegador...")
    
    # 3. Desativa logs do Flask para limpar o terminal
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    
    # 4. Inicia Servidor Web
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

    cap.release()
    cv2.destroyAllWindows()