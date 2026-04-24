import os
import requests
import yt_dlp
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QPixmap

class ThumbnailThread(QThread):
    loaded = pyqtSignal(QPixmap)
    error = pyqtSignal()

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            ydl_opts = {'quiet': True, 'skip_download': True, 'no_warnings': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                thumb_url = info.get("thumbnail")
                if thumb_url:
                    img_data = requests.get(thumb_url, timeout=5).content
                    pixmap = QPixmap()
                    pixmap.loadFromData(img_data)
                    self.loaded.emit(pixmap)
                else:
                    self.error.emit()
        except Exception:
            self.error.emit()

class DownloaderThread(QThread):
    progress = pyqtSignal(int)
    log = pyqtSignal(str)
    finished_one = pyqtSignal(str, str)
    finished_all = pyqtSignal()
    error = pyqtSignal(str)
    speed_eta = pyqtSignal(str)

    def __init__(self, urls, folder, quality, audio_only, use_auto_cookies, cookie_file, download_playlist, format_type):
        super().__init__()
        self.urls = urls
        self.folder = folder
        self.quality = quality
        self.audio_only = audio_only
        self.use_auto_cookies = use_auto_cookies
        self.cookie_file = cookie_file 
        self.download_playlist = download_playlist
        self.format_type = format_type
        self.is_running = True

    def cancel(self):
        self.is_running = False

    def _format_bytes(self, bytes_num):
        if bytes_num is None:
            return "0 B"
        if type(bytes_num) is str:
            return bytes_num
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_num < 1024.0:
                return f"{bytes_num:.2f} {unit}"
            bytes_num /= 1024.0
        return f"{bytes_num:.2f} PB"

    def run(self):
        self.log.emit("🚀 Iniciando motor de download...")
        
        ydl_opts = {
            'outtmpl': os.path.join(self.folder, '%(title)s.%(ext)s'),
            'progress_hooks': [self.my_hook],
            'noplaylist': not self.download_playlist,
            'quiet': True,
            'no_warnings': True,
        }

        # --- COOKIES ---
        if self.cookie_file and os.path.exists(self.cookie_file):
            self.log.emit(f"🍪 Usando arquivo de cookies manual: {os.path.basename(self.cookie_file)}")
            ydl_opts['cookiefile'] = self.cookie_file
        
        elif self.use_auto_cookies:
            self.log.emit("🍪 Tentando extrair cookies automaticamente...")
            browsers = ['chrome', 'edge', 'firefox', 'opera']
            cookie_loaded = False
            
            for browser in browsers:
                try:
                    test_opts = {'cookiesfrombrowser': (browser,), 'quiet': True, 'extract_flat': True}
                    with yt_dlp.YoutubeDL(test_opts) as ydl:
                        pass 
                    
                    ydl_opts['cookiesfrombrowser'] = (browser,)
                    self.log.emit(f"✅ Cookies capturados do {browser.title()}")
                    cookie_loaded = True
                    break
                except Exception:
                    continue
            
            if not cookie_loaded:
                self.log.emit("⚠ Falha na captura automática (Navegador aberto?). Tente arquivo cookies.txt.")

        # --- AUDIO/VIDEO CONFIGURATION ---
        if self.audio_only:
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': self.format_type.lower(),
                    'preferredquality': '192',
                }],
            })
        else:
            if self.quality == "Melhor":
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            else:
                res = self.quality.replace("p", "")
                ydl_opts['format'] = f"bv*[height<={res}]+ba/b[height<={res}] / best"
            
            # Force target format container
            ydl_opts['merge_output_format'] = self.format_type.lower()

        # --- DOWNLOAD LOOP ---
        for url in self.urls:
            if not self.is_running: 
                break
            url = url.strip()
            if not url: continue

            try:
                self.log.emit(f"📥 Baixando: {url}")
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    if info:
                        title = info.get('title', 'Sem título')
                        self.finished_one.emit(f"✅ Sucesso: {title}", title)
            except Exception as e:
                err_msg = str(e)
                if err_msg == "Cancelado pelo usuário":
                    self.log.emit("🛑 Download cancelado.")
                    break
                if "cookie" in err_msg.lower() or "database" in err_msg.lower():
                     self.error.emit("❌ ERRO DE COOKIES: O Chrome/Edge está bloqueando o arquivo.")
                elif "Login" in err_msg:
                     self.error.emit("❌ ERRO DE LOGIN: TikTok/Insta exige autenticação.")
                elif "403" in err_msg or "Forbidden" in err_msg:
                     self.error.emit("❌ ERRO 403 (Proibido): Frequente no YouTube. Pode ser necessário atualizar o yt-dlp com 'pip install -U yt-dlp' ou tentar depois.")
                else:
                    self.error.emit(f"❌ Erro: {err_msg}")

        self.finished_all.emit()

    def my_hook(self, d):
        if not self.is_running:
            raise Exception("Cancelado pelo usuário")
            
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            downloaded = d.get('downloaded_bytes', 0)
            
            if total:
                percent = int(downloaded / total * 100)
                self.progress.emit(percent)
                
            speed = d.get('speed')
            eta = d.get('eta')
            
            speed_str = self._format_bytes(speed) + "/s" if speed else "Processando..."
            eta_str = f"{eta}s" if eta else "Calculando..."
            
            msg = f"Velocidade: {speed_str} | Tempo restante: {eta_str}"
            self.speed_eta.emit(msg)
            
        elif d['status'] == 'finished':
            self.progress.emit(100)
            self.speed_eta.emit("Processando conversão/finalização...")
            self.log.emit("⚙ Processando arquivo (aguarde o FFmpeg se aplicável)...")
