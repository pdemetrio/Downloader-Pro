# 🎬 Downloader Pro

Baixe vídeos e áudios do **YouTube**, **Instagram** e **TikTok** com interface gráfica moderna, feita em Python com PyQt6.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![PyQt6](https://img.shields.io/badge/Interface-PyQt6-green)
![yt-dlp](https://img.shields.io/badge/Motor-yt--dlp-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Funcionalidades

- ✅ Download de vídeos do YouTube, Instagram e TikTok
- 🎵 Extração de áudio (MP3, WAV, FLAC, M4A, AAC)
- 📋 Download de playlists completas
- 🖼️ Preview de miniatura antes de baixar
- 📁 Arrastar e soltar links ou arquivos `.txt`
- 🍪 Autenticação via cookies (para conteúdo privado)
- 📊 Barra de progresso com velocidade e ETA
- 🕑 Histórico dos últimos 50 downloads

---

## 🖥️ Pré-requisitos

- Python 3.10 ou superior
- FFmpeg instalado e no PATH

### Instalar FFmpeg

**Windows:** Baixe em https://ffmpeg.org/download.html e adicione ao PATH  
**Linux:** `sudo apt install ffmpeg`  
**macOS:** `brew install ffmpeg`

---

## 📦 Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/downloader-pro.git
cd downloader-pro

# 2. (Recomendado) Crie um ambiente virtual
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Linux/macOS

# 3. Instale as dependências
pip install PyQt6 yt-dlp requests

# 4. Copie o arquivo de configurações de exemplo
copy configuracoes.example.json configuracoes.json   # Windows
cp configuracoes.example.json configuracoes.json     # Linux/macOS

# 5. Execute o programa
python powerdownloadapp.py
```

---

## 🍪 Autenticação (Instagram / TikTok)

Para baixar vídeos de contas privadas ou que exijam login, você precisa fornecer seus cookies de autenticação.

**Como exportar os cookies:**
1. Instale a extensão **"Get cookies.txt LOCALLY"** no Chrome ou Firefox
2. Faça login no Instagram ou TikTok no navegador
3. Clique na extensão e exporte o arquivo `cookies.txt`
4. No app, clique em **"Selecionar cookies.txt"** e selecione o arquivo

> ⚠️ **NUNCA compartilhe seu arquivo `cookies.txt`** — ele dá acesso total à sua conta.  
> O arquivo já está no `.gitignore` e não será enviado ao GitHub.

---

## 📁 Estrutura do Projeto

```
downloader-pro/
├── powerdownloadapp.py        # Interface gráfica principal (PyQt6)
├── downloader_threads.py      # Threads de download (yt-dlp)
├── configuracoes.example.json # Modelo de configurações (copie para configuracoes.json)
├── requirements.txt           # Dependências do projeto
├── .gitignore                 # Arquivos ignorados pelo Git
└── README.md                  # Este arquivo
```

---

## 🔧 Dependências

| Biblioteca | Uso |
|---|---|
| `PyQt6` | Interface gráfica |
| `yt-dlp` | Motor de download |
| `requests` | Busca de miniaturas |
| `FFmpeg` | Conversão de formatos |

---

## ⚠️ Aviso Legal

Este projeto foi desenvolvido para uso **pessoal e educacional**. Respeite os **Termos de Serviço** das plataformas (YouTube, Instagram, TikTok) e as **leis de direitos autorais** do seu país. Não baixe conteúdo sem autorização do criador.

---

## 📄 Licença

MIT License — veja o arquivo [LICENSE](LICENSE) para detalhes.
