# main_window.py
"""
Main window interface for the IDO Cloud Dial Searcher application, handling
layout, hardware-environment inputs, marketplace search, preview rendering,
and zip/package downloads.
"""

import requests
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QSplitter, QTextEdit, QGridLayout, QGroupBox, QFileDialog, QMessageBox,
    QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont

from config import IMAGE_BASE_URL, AUTH_TOKEN
from api_worker import DialSearchWorker, DialDetailWorker


# ---------------------------------------------------------------------------
# Professional-look application stylesheet (Qt Style Sheets / QSS)
# ---------------------------------------------------------------------------
APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #f4f6f9;
    color: #1f2733;
    font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}

QGroupBox {
    background-color: #ffffff;
    border: 1px solid #dde2ea;
    border-radius: 8px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
    color: #2c3a4f;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #3a6df0;
}

QLabel#sectionLabel {
    font-weight: 600;
    color: #2c3a4f;
}

QLineEdit, QComboBox {
    background-color: #ffffff;
    border: 1px solid #c9d2e0;
    border-radius: 6px;
    padding: 6px 8px;
    selection-background-color: #3a6df0;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #3a6df0;
}

QPushButton {
    background-color: #3a6df0;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #2f5bd1;
}

QPushButton:pressed {
    background-color: #2549a8;
}

QPushButton:disabled {
    background-color: #b9c3d6;
    color: #eef1f6;
}

QPushButton#downloadButton {
    background-color: #1f8a52;
}

QPushButton#downloadButton:hover {
    background-color: #197744;
}

QPushButton#downloadButton:disabled {
    background-color: #b9c3d6;
}

QListWidget {
    background-color: #ffffff;
    border: 1px solid #dde2ea;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}

QListWidget::item {
    padding: 8px;
    border-radius: 4px;
}

QListWidget::item:selected {
    background-color: #e8edfc;
    color: #1f2733;
}

QListWidget::item:hover {
    background-color: #f1f4fb;
}

QSplitter::handle {
    background-color: #dde2ea;
    width: 2px;
}

QTextEdit#inspector {
    font-family: "Cascadia Code", "Consolas", monospace;
    background-color: #161b22;
    color: #7ee787;
    border: 1px solid #0d1117;
    border-radius: 8px;
    padding: 8px;
}

QFrame#previewFrame {
    background-color: #ffffff;
    border: 1px solid #dde2ea;
    border-radius: 8px;
}

QLabel#previewImage {
    border: none;
    background-color: #fbfcfe;
    border-radius: 6px;
}
"""


class FileDownloadWorker(QThread):
    """Background worker to download the actual dial package file asynchronously."""

    download_completed = pyqtSignal(str)
    download_failed = pyqtSignal(str)

    def __init__(self, url, save_path, auth_token):
        super().__init__()
        self.url = url
        self.save_path = save_path
        self.auth_token = auth_token

    def run(self):
        try:
            headers = {"Authorization": self.auth_token}
            response = requests.get(self.url, headers=headers, stream=True, timeout=15)
            if response.status_code == 200:
                with open(self.save_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                self.download_completed.emit(self.save_path)
            else:
                self.download_failed.emit(f"Server returned status code: {response.status_code}")
        except Exception as e:
            self.download_failed.emit(str(e))


class DialSearcherApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IDO Cloud Dial Searcher & Inspector")
        self.resize(1080, 820)
        self.setStyleSheet(APP_STYLESHEET)

        self.current_dial_id = None
        self.current_target_file = ""
        self.current_dial_name = "dial_package"
        self.active_threads = []

        self.init_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header / title bar
        title_label = QLabel("IDO Cloud Dial Searcher")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #1f2733;")
        subtitle_label = QLabel("Search the watch-face marketplace, preview dials, and download packages.")
        download_label = QLabel("To download a dial, look for URLs like life-content.idoocloud.com/dial/ or life-content.idoocloud.com/otaFace/ in the raw inspector output.")
        subtitle_label.setStyleSheet("color: #6b7588;")
        download_label.setStyleSheet("color: #6b7588; font-size: 11px;")
        main_layout.addWidget(title_label)
        main_layout.addWidget(subtitle_label)
        main_layout.addWidget(download_label)

        # 1. Dynamic Token Input Row
        token_group = QGroupBox("Authentication")
        token_layout = QHBoxLayout(token_group)
        token_label = QLabel("Authorization Token:")
        token_label.setObjectName("sectionLabel")
        token_layout.addWidget(token_label)
        self.token_input = QLineEdit()
        self.token_input.setText(AUTH_TOKEN)
        self.token_input.setPlaceholderText("Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzUxMiJ9...")
        token_layout.addWidget(self.token_input)
        main_layout.addWidget(token_group)

        # 2. Hardware Environment Parameters Configuration Group
        hw_group = QGroupBox("Target Device Environment Configuration")
        hw_grid = QGridLayout(hw_group)
        hw_grid.setHorizontalSpacing(14)
        hw_grid.setVerticalSpacing(10)

        hw_grid.addWidget(QLabel("Device ID:"), 0, 0)
        self.device_id_input = QLineEdit()
        hw_grid.addWidget(self.device_id_input, 0, 1)

        hw_grid.addWidget(QLabel("OTA Version:"), 1, 0)
        self.ota_version_input = QLineEdit()
        hw_grid.addWidget(self.ota_version_input, 1, 1)

        hw_grid.addWidget(QLabel("App Face Framework:"), 1, 2)
        self.app_face_input = QLineEdit()
        hw_grid.addWidget(self.app_face_input, 1, 3)

        hw_grid.addWidget(QLabel("Support Face Framework:"), 1, 4)
        self.support_face_input = QLineEdit()
        hw_grid.addWidget(self.support_face_input, 1, 5)

        hw_grid.addWidget(QLabel("Dial ID (optional):"), 2, 0)
        self.dial_id_input = QLineEdit()
        self.dial_id_input.setPlaceholderText("Leave blank for search mode")
        hw_grid.addWidget(self.dial_id_input, 2, 1)

        main_layout.addWidget(hw_group)

        # 3. Search Action Filter Row
        control_layout = QHBoxLayout()
        search_label = QLabel("Search Keyword Tag:")
        search_label.setObjectName("sectionLabel")
        control_layout.addWidget(search_label)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("e.g. Minimalist, Green, Sports (leave blank for all)...")
        self.search_input.returnPressed.connect(self.perform_search)
        control_layout.addWidget(self.search_input)

        self.search_btn = QPushButton("Search Marketplace")
        self.search_btn.clicked.connect(self.perform_search)
        control_layout.addWidget(self.search_btn)
        main_layout.addLayout(control_layout)

        # 4. Split Main Display Panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.results_list = QListWidget()
        self.results_list.itemSelectionChanged.connect(self.display_preview)
        splitter.addWidget(self.results_list)

        preview_container = QFrame()
        preview_container.setObjectName("previewFrame")
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(12, 12, 12, 12)
        preview_layout.setSpacing(10)

        self.preview_image = QLabel("Select a dial to load preview")
        self.preview_image.setObjectName("previewImage")
        self.preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_image.setMinimumSize(280, 280)
        preview_layout.addWidget(self.preview_image)

        self.details_label = QLabel("")
        self.details_label.setWordWrap(True)
        self.details_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        preview_layout.addWidget(self.details_label)

        preview_layout.addStretch(1)

        splitter.addWidget(preview_container)
        splitter.setSizes([420, 660])
        main_layout.addWidget(splitter, stretch=1)

        # 5. Raw Data Stream Debugger Terminal
        inspector_label = QLabel("Raw Server Response Inspector")
        inspector_label.setObjectName("sectionLabel")
        main_layout.addWidget(inspector_label)
        self.inspector_text = QTextEdit()
        self.inspector_text.setObjectName("inspector")
        self.inspector_text.setReadOnly(True)
        self.inspector_text.setFixedHeight(140)
        main_layout.addWidget(self.inspector_text)

    # ------------------------------------------------------------------
    # Thread bookkeeping
    # ------------------------------------------------------------------
    def _cleanup_threads(self):
        alive = []
        for t in self.active_threads:
            if t.isRunning():
                alive.append(t)
            else:
                t.deleteLater()
        self.active_threads = alive

    def _collect_hw_config(self):
        return {
            "deviceId": self.device_id_input.text().strip(),
            "otaVersion": self.ota_version_input.text().strip(),
            "appFaceVersion": self.app_face_input.text().strip(),
            "supportFaceVersion": self.support_face_input.text().strip(),
        }

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def perform_search(self):
        keyword = self.search_input.text().strip()
        current_token = self.token_input.text().strip()
        gui_hw_config = self._collect_hw_config()
        dial_id = self.dial_id_input.text().strip()

        # UI Visual Feedback States
        self.search_btn.setEnabled(False)
        self.results_list.clear()
        self.preview_image.setText("Querying IDO Cloud...")
        self.details_label.clear()
        self.inspector_text.setText("Reassembling system payload and forwarding parameters...")

        if dial_id:
            # DETAIL MODE - a specific Dial ID was supplied directly.
            self.worker = DialDetailWorker(dial_id, current_token, gui_hw_config)
            self.worker.detail_completed.connect(self.on_search_success_from_detail)
            self.worker.detail_failed.connect(self.on_search_failure)
        else:
            # SEARCH MODE - query the marketplace listing endpoint.
            self.worker = DialSearchWorker("", keyword, current_token, gui_hw_config)
            self.worker.search_completed.connect(self.on_search_success)
            self.worker.search_failed.connect(self.on_search_failure)

        self.active_threads.append(self.worker)
        self.worker.start()

    def on_search_success_from_detail(self, detail):
        self.search_btn.setEnabled(True)
        self.inspector_text.setText(str(detail))
        # Wrap single result dict into list for downstream compliance.
        self.on_search_success([detail], str(detail))

    def on_search_success(self, dial_list, raw_json):
        self.search_btn.setEnabled(True)
        self.inspector_text.setText(raw_json)
        self.preview_image.setText("Select an item from the list")

        if not dial_list:
            self.preview_image.setText("No active dials returned for this target configuration mapping.")
            self._cleanup_threads()
            return

        seen_ids = set()
        for dial in dial_list:
            dial_id = dial.get("id")
            if dial_id in seen_ids:
                continue
            seen_ids.add(dial_id)

            dial_name = dial.get("name") or dial.get("title") or "Unnamed Dial"
            cat_tag = dial.get("_category", "General")
            display_string = f"[{cat_tag}] {dial_name}"

            item = QListWidgetItem(display_string)
            item.setData(Qt.ItemDataRole.UserRole, dial)
            self.results_list.addItem(item)

        self._cleanup_threads()

    def on_search_failure(self, error_msg):
        self.search_btn.setEnabled(True)
        self.preview_image.setText("Error fetching data")
        self.inspector_text.setText(error_msg)
        self._cleanup_threads()

    # ------------------------------------------------------------------
    # Preview
    # ------------------------------------------------------------------
    def display_preview(self):
        selected_items = self.results_list.selectedItems()
        if not selected_items:
            return

        dial_data = selected_items[0].data(Qt.ItemDataRole.UserRole)
        img_filename = dial_data.get("imageUrl") or dial_data.get("preview") or dial_data.get("picUrl") or ""

        if img_filename.startswith("http"):
            full_img_url = img_filename
        else:
            base = IMAGE_BASE_URL.rstrip('/')
            path = img_filename.lstrip('/')
            full_img_url = f"{base}/{path}"

        target_file = (
            dial_data.get("linkUrl")
            or ""
        )
        ota_name = dial_data.get("otaFaceName") or "N/A"
        dial_id = dial_data.get("id", "N/A")

        self.current_dial_id = dial_id
        self.current_target_file = target_file
        self.current_dial_name = dial_data.get("name") or str(dial_id)

        if not target_file and ota_name != "N/A":
            self.current_target_file = f"[Hidden Package Key] Query detail layer for Dial ID: {dial_id}"

        details = f"<b>Name:</b> {self.current_dial_name}<br>" \
                  f"<b>Internal OTA Code:</b> <font color='#b8860b'>{ota_name}</font><br>" \
                  f"<b>Package File Target:</b> <font color='#2a6ebb'>{self.current_target_file}</font><br>" \
                  f"<b>Dial ID:</b> {dial_id}<br><br>" \
                  f"<b>Description:</b> {dial_data.get('description', 'No description tags metadata available.')}"
        self.details_label.setText(details)

        if img_filename:
            try:
                headers = {"Authorization": self.token_input.text().strip()}
                img_data = requests.get(full_img_url, headers=headers, timeout=5).content
                pixmap = QPixmap()
                pixmap.loadFromData(img_data)

                if not pixmap.isNull():
                    self.preview_image.setPixmap(
                        pixmap.scaled(280, 280, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    )
                else:
                    self.preview_image.setText("[Failed to read raw image structure bytes]")
            except Exception as e:
                self.preview_image.setText(f"[Unable to download asset: {str(e)}]")
        else:
            self.preview_image.setText("[No preview image key found in dictionary object]")

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------

    def on_detail_layer_failure(self, error_msg):
        self.inspector_text.setText(f"Detail Resolution Failed:\n{error_msg}")
        QMessageBox.critical(self, "API Error", f"Failed to retrieve dial details:\n{error_msg}")
        self._cleanup_threads()

    def process_file_download(self, download_url):
        """Opens a file dialog to save the resolved package binary / zip."""
        safe_name = "".join([c for c in self.current_dial_name if c.isalnum() or c in (' ', '_', '-')]).strip()
        default_filename = f"{safe_name if safe_name else 'dial'}_{self.current_dial_id}.zip"

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save Watchface Package", default_filename, "Zip Archives (*.zip);;All Files (*)"
        )

        if not save_path:
            return

        self.inspector_text.setText(f"Downloading package asset asynchronously from:\n{download_url}")

        self.file_worker = FileDownloadWorker(download_url, save_path, self.token_input.text().strip())
        self.active_threads.append(self.file_worker)
        self.file_worker.download_completed.connect(self.on_download_complete)
        self.file_worker.download_failed.connect(self.on_download_failed)
        self.file_worker.start()

    def on_download_complete(self, saved_file):
        self.inspector_text.setText(f"Package successfully written to storage:\n{saved_file}")
        QMessageBox.information(self, "Success", f"Dial file successfully downloaded to:\n{saved_file}")
        self._cleanup_threads()

    def on_download_failed(self, error_msg):
        self.inspector_text.setText(f"Download thread runtime exception encountered:\n{error_msg}")
        QMessageBox.critical(self, "Download Error", f"Failed to download the dial file asset:\n{error_msg}")
        self._cleanup_threads()