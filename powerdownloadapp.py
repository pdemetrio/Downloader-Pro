import sys
import os
import json
import shutil
from PyQt6.QtGui import QIcon, QDropEvent, QDragEnterEvent
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QFileDialog, QComboBox, QProgressBar, QCheckBox, QListWidget,
    QGroupBox, QMessageBox, QSplitter
)
from PyQt6.QtCore import Qt, QTimer
from downloader_threads import ThumbnailThread, DownloaderThread

HISTORY_FILE = "historico_downloads.json"
SETTINGS_FILE = "configuracoes.json"

# --- Text Edit Customizado para Arrastar e Soltar (Drag & Drop) ---
class URLTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setPlaceholderText("Cole os links aqui ou arraste um arquivo .txt / links...")
        
    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls() or e.mimeData().hasText():
            e.accept()
        else:
            e.ignore()

    def dropEvent(self, e: QDropEvent):
        if e.mimeData().hasUrls():
            urls = [u.toLocalFile() for u in e.mimeData().urls()]
            for u in urls:
                if u.endswith('.txt'):
                    try:
                        with open(u, 'r', encoding='utf-8') as f:
                            self.append(f.read())
                    except Exception:
                        pass
                else:
                    self.append(u)
        elif e.mimeData().hasText():
            self.append(e.mimeData().text())

# --- Interface Principal ---
class VideoDownloaderApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Downloader Pro - Completo")
        self.resize(900, 750)
        
        self.current_worker = None
        self.thumb_worker = None
        self.manual_cookie_path = "" 
        self.folder_path = os.path.join(os.path.expanduser("~"), "Downloads")
        
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.trigger_thumbnail_search)

        self.check_ffmpeg()
        self.init_ui()
        self.load_settings()
        self.load_history()

    def check_ffmpeg(self):
        if not shutil.which("ffmpeg"):
            QMessageBox.warning(self, "FFmpeg Ausente", 
                "⚠ O FFmpeg não foi encontrado.\nInstale para garantir downloads em alta qualidade e conversão para MP3 etc.")

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)

        # 1. Links
        input_group = QGroupBox("Links (Pode arrastar arquivo texto aqui!)")
        input_layout = QVBoxLayout()
        self.url_input = URLTextEdit()
        self.url_input.setMaximumHeight(80)
        self.url_input.textChanged.connect(self.on_text_changed)
        input_layout.addWidget(self.url_input)
        
        self.download_playlist = QCheckBox("Baixar Playlist Completa (se for um link de playlist)")
        input_layout.addWidget(self.download_playlist)
        
        input_group.setLayout(input_layout)
        main_layout.addWidget(input_group)

        # 2. Configurações e Preview
        settings_preview_layout = QHBoxLayout()
        
        # Configurações
        settings_group = QGroupBox("Opções")
        settings_layout = QVBoxLayout()

        # Qualidade e Formato
        q_layout = QHBoxLayout()
        self.quality_box = QComboBox()
        self.quality_box.addItems(["Melhor", "1080p", "720p", "480p"])
        q_layout.addWidget(QLabel("Qualidade:"))
        q_layout.addWidget(self.quality_box)

        self.format_box = QComboBox()
        self.format_box.addItems(["MP4", "MKV", "WEBM"]) # Padrão Video
        q_layout.addWidget(QLabel("Formato:"))
        q_layout.addWidget(self.format_box)
        settings_layout.addLayout(q_layout)

        self.audio_only = QCheckBox("Apenas Áudio")
        self.audio_only.toggled.connect(self.toggle_audio_mode)
        settings_layout.addWidget(self.audio_only)

        # Autenticação
        cookie_group = QGroupBox("Autenticação (TikTok/Instagram)")
        cookie_layout = QVBoxLayout()
        
        self.use_auto_cookies = QCheckBox("Tentar pegar do Navegador (Auto)")
        cookie_layout.addWidget(self.use_auto_cookies)
        
        self.cookie_btn = QPushButton("Selecionar 'cookies.txt'")
        self.cookie_btn.clicked.connect(self.select_cookie_file)
        cookie_layout.addWidget(self.cookie_btn)
        
        self.cookie_label = QLabel("Nenhum arquivo selecionado")
        self.cookie_label.setStyleSheet("color: gray; font-size: 10px;")
        cookie_layout.addWidget(self.cookie_label)
        
        cookie_group.setLayout(cookie_layout)
        settings_layout.addWidget(cookie_group)

        # Pasta
        self.folder_label = QLabel(f"📂 {self.folder_path}")
        self.folder_label.setWordWrap(True)
        settings_layout.addWidget(self.folder_label)

        btn_folder = QHBoxLayout()
        self.btn_sel_folder = QPushButton("Mudar Pasta")
        self.btn_sel_folder.clicked.connect(self.select_folder)
        self.btn_open_folder = QPushButton("Abrir")
        self.btn_open_folder.clicked.connect(self.open_dest_folder)
        btn_folder.addWidget(self.btn_sel_folder)
        btn_folder.addWidget(self.btn_open_folder)
        settings_layout.addLayout(btn_folder)

        settings_group.setLayout(settings_layout)
        settings_preview_layout.addWidget(settings_group, 1)

        # Preview
        preview_group = QGroupBox("Miniatura")
        preview_layout = QVBoxLayout()
        self.thumbnail_label = QLabel("Prévia")
        self.thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail_label.setStyleSheet("background: #eee; border: 1px dashed #999;")
        self.thumbnail_label.setMinimumSize(240, 135)
        preview_layout.addWidget(self.thumbnail_label)
        preview_group.setLayout(preview_layout)
        settings_preview_layout.addWidget(preview_group, 1)

        main_layout.addLayout(settings_preview_layout)

        # 3. Botões e Barra Progresso
        btn_action_layout = QHBoxLayout()
        self.download_btn = QPushButton("BAIXAR AGORA")
        self.download_btn.setMinimumHeight(45)
        self.download_btn.setStyleSheet("background-color: #28a745; color: white; font-weight: bold; font-size: 14px; border-radius: 4px;")
        self.download_btn.clicked.connect(self.start_download)
        
        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.setMinimumHeight(45)
        self.cancel_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold; font-size: 14px; border-radius: 4px;")
        self.cancel_btn.clicked.connect(self.cancel_download)
        self.cancel_btn.setEnabled(False)
        
        btn_action_layout.addWidget(self.download_btn, 3)
        btn_action_layout.addWidget(self.cancel_btn, 1)
        main_layout.addLayout(btn_action_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.progress_bar)

        self.eta_label = QLabel("Aguardando inicio...")
        self.eta_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.eta_label.setStyleSheet("color: #666; font-size: 11px;")
        main_layout.addWidget(self.eta_label)

        # 4. Logs e Historico
        log_split = QSplitter(Qt.Orientation.Horizontal)
        
        log_w = QWidget()
        log_l = QVBoxLayout(log_w)
        log_l.setContentsMargins(0,0,0,0)
        log_l.addWidget(QLabel("Log:"))
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        log_l.addWidget(self.log_area)
        
        hist_w = QWidget()
        hist_l = QVBoxLayout(hist_w)
        hist_l.setContentsMargins(0,0,0,0)
        
        hist_header = QHBoxLayout()
        hist_header.addWidget(QLabel("Histórico:"))
        hist_header.addStretch()
        self.btn_clear_history = QPushButton("Limpar")
        self.btn_clear_history.setStyleSheet("padding: 2px 10px;")
        self.btn_clear_history.clicked.connect(self.clear_history)
        hist_header.addWidget(self.btn_clear_history)
        hist_l.addLayout(hist_header)
        
        self.history_list = QListWidget()
        hist_l.addWidget(self.history_list)

        log_split.addWidget(log_w)
        log_split.addWidget(hist_w)
        main_layout.addWidget(log_split, 1)

        self.setLayout(main_layout)

    # --- Funções ---
    def toggle_audio_mode(self):
        is_audio = self.audio_only.isChecked()
        self.quality_box.setDisabled(is_audio)
        
        # Atualiza a caixa de formatos de acordo
        self.format_box.clear()
        if is_audio:
            self.format_box.addItems(["MP3", "WAV", "FLAC", "M4A", "AAC"])
        else:
            self.format_box.addItems(["MP4", "MKV", "WEBM"])

    def on_text_changed(self):
        self.search_timer.start(800)

    def trigger_thumbnail_search(self):
        text = self.url_input.toPlainText().strip()
        lines = text.splitlines()
        if not lines: return
        url = lines[0]
        if not url.startswith("http"): return

        self.thumbnail_label.setText("Buscando...")
        if self.thumb_worker and self.thumb_worker.isRunning():
            self.thumb_worker.terminate()
        
        self.thumb_worker = ThumbnailThread(url)
        self.thumb_worker.loaded.connect(lambda p: self.thumbnail_label.setPixmap(p.scaled(self.thumbnail_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))
        self.thumb_worker.error.connect(lambda: self.thumbnail_label.setText("Erro na img"))
        self.thumb_worker.start()

    def select_cookie_file(self):
        file, _ = QFileDialog.getOpenFileName(self, "Selecionar cookies.txt", "", "Text Files (*.txt);;All Files (*)")
        if file:
            self.manual_cookie_path = file
            self.cookie_label.setText(f"Arquivo: {os.path.basename(file)}")
            self.use_auto_cookies.setChecked(False)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Selecionar Pasta")
        if folder:
            self.folder_path = folder
            self.folder_label.setText(f"📂 {folder}")

    def open_dest_folder(self):
        if os.path.exists(self.folder_path):
            os.startfile(self.folder_path)

    def start_download(self):
        urls = [u for u in self.url_input.toPlainText().splitlines() if u.strip()]
        if not urls: return

        self.save_settings() # Salva o perfil do user para a proxima vez

        self.download_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.eta_label.setText("Iniciando motor de download...")
        self.log_area.append("="*30)

        self.current_worker = DownloaderThread(
            urls=urls, 
            folder=self.folder_path, 
            quality=self.quality_box.currentText(),
            audio_only=self.audio_only.isChecked(),
            use_auto_cookies=self.use_auto_cookies.isChecked(),
            cookie_file=self.manual_cookie_path,
            download_playlist=self.download_playlist.isChecked(),
            format_type=self.format_box.currentText()
        )
        
        self.current_worker.progress.connect(self.progress_bar.setValue)
        self.current_worker.log.connect(self.log_area.append)
        self.current_worker.speed_eta.connect(self.eta_label.setText)
        self.current_worker.finished_one.connect(lambda m, t: (self.log_area.append(f"<font color='green'>{m}</font>"), self.add_to_history(t)))
        self.current_worker.error.connect(lambda e: self.log_area.append(f"<font color='red'>{e}</font>"))
        self.current_worker.finished_all.connect(self.on_finished_all)
        self.current_worker.start()

    def cancel_download(self):
        if self.current_worker and self.current_worker.isRunning():
            self.current_worker.cancel()
            self.cancel_btn.setEnabled(False)
            self.eta_label.setText("Cancelando...")
            self.log_area.append("Enviando sinal de cancelamento...")

    def on_finished_all(self):
        self.download_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.eta_label.setText("Ocioso.")
        self.log_area.append("🏁 Concluído / Interrompido.")

    # --- Historico ---
    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    for i in json.load(f): self.history_list.addItem(i)
            except: pass

    def clear_history(self):
        reply = QMessageBox.question(
            self, 'Limpar Histórico', 'Tem certeza que deseja limpar o histórico?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.history_list.clear()
            if os.path.exists(HISTORY_FILE):
                try: os.remove(HISTORY_FILE)
                except: pass
            self.log_area.append("<font color='orange'>🗑 Histórico limpo com sucesso.</font>")

    def add_to_history(self, title):
        items = [self.history_list.item(i).text() for i in range(self.history_list.count())]
        if title not in items:
            self.history_list.addItem(title)
            items.append(title)
            if len(items) > 50: items = items[-50:]
            try:
                with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                    json.dump(items, f, ensure_ascii=False, indent=2)
            except: pass

    # --- Configurações (Perfil do Usuário) ---
    def save_settings(self):
        config = {
            "quality": self.quality_box.currentText(),
            "audio_only": self.audio_only.isChecked(),
            "use_auto_cookies": self.use_auto_cookies.isChecked(),
            "manual_cookie_path": self.manual_cookie_path,
            "folder_path": self.folder_path,
            "download_playlist": self.download_playlist.isChecked()
        }
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except: pass

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    
                    self.audio_only.setChecked(config.get("audio_only", False))
                    self.use_auto_cookies.setChecked(config.get("use_auto_cookies", False))
                    self.download_playlist.setChecked(config.get("download_playlist", False))
                    
                    qual = config.get("quality", "Melhor")
                    idx = self.quality_box.findText(qual)
                    if idx >= 0: self.quality_box.setCurrentIndex(idx)

                    cp = config.get("manual_cookie_path", "")
                    if cp and os.path.exists(cp):
                        self.manual_cookie_path = cp
                        self.cookie_label.setText(f"Arquivo: {os.path.basename(cp)}")
                    
                    fp = config.get("folder_path", "")
                    if fp and os.path.exists(fp):
                        self.folder_path = fp
                        self.folder_label.setText(f"📂 {fp}")
            except: pass

    def closeEvent(self, event):
        self.save_settings()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = VideoDownloaderApp()
    win.show()
    sys.exit(app.exec())