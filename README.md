# 🦅 HorusYolo - Sistema de Monitoramento Inteligente

Este projeto é um sistema de segurança baseado em Visão Computacional que utiliza a IA **YOLOv8** para detectar pessoas em tempo real. O sistema transmite o vídeo via web, envia alertas com fotos para o **Telegram** e gera automaticamente um link público seguro via **Cloudflare Tunnel** para acesso remoto.

## 🚀 Funcionalidades

* **Detecção de Pessoas:** Uso do modelo YOLOv8 Nano (leve e rápido).
* **Acesso Remoto Automático:** Cria um túnel Cloudflare (`.trycloudflare.com`) e abre o navegador automaticamente. 
* **Streaming Web:** Interface Dark Mode responsiva para monitoramento via Flask.
* **Alertas no Telegram:** Envia uma foto da invasão a cada 30 segundos.
* **Otimização de Rede:** Ajuste automático de qualidade de imagem para rodar liso em 4G/5G.

---

## 🛠️ Instalação Rápida

Você tem duas opções para instalar as dependências do projeto:

### Opção 1: Clique Automático (Windows) ⚡
Para facilitar, incluímos um script de instalação.
1.  Procure o arquivo **`instalar_tudo.bat`** na pasta do projeto.
2.  Dê um **duplo clique** nele.
3.  Aguarde a janela preta fechar. Pronto! 

### Opção 2: Via Terminal (Manual) 💻
Se preferir usar o terminal, execute o comando abaixo para instalar tudo de uma vez:

```bash
pip install -r requirements. txt
```

⚠️ **Requisito Importante:** Para o acesso remoto funcionar, você precisa ter o Cloudflared instalado no Windows. Se ainda não tem, rode este comando no PowerShell:

```powershell
winget install --id Cloudflare.cloudflared
```

## 🟢 Como Rodar (O Comando Principal)

Abra o terminal na pasta do projeto e escolha o comando de acordo com sua câmera:

### 📸 Usando a Webcam do Notebook (Padrão)

```bash
python yolo_server.py --model my_model.pt --source 0
```

### 📹 Usando uma Webcam USB Externa

```bash
python yolo_server.py --model my_model.pt --source 1
```

(Se a câmera externa não abrir com 1, tente trocar por 2).

## 📱 Acesso Remoto

Assim que o script iniciar:

1. Ele abrirá o navegador no seu PC automaticamente com o painel de controle.
2. O terminal exibirá um link verde: `https://xxxx-xxxx. trycloudflare.com`. 
3. Copie este link e envie para seu celular para monitorar de qualquer lugar (sem precisar estar no mesmo Wi-Fi).

## 🔧 Configuração

As chaves do Telegram estão configuradas no topo do arquivo `yolo_server.py`. Para alterar o bot ou o destinatário, edite as variáveis:

```python
TELEGRAM_TOKEN = "SEU_TOKEN_AQUI"
TELEGRAM_CHAT_ID = "SEU_ID_AQUI"
```

---

**Desenvolvido por Arthur Confessor para o Projeto de IA - Detecção de Pessoas.**