"""TuneHarbor window (PySide6)."""
from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QToolButton,
    QVBoxLayout, QWidget,
)

from . import __version__
from . import core
from .core import (ENGINE_LABELS, GUI_ENGINES, NEEDS_FFMPEG, SERVICES, Item, ToolError)

# --------------------------------------------------------------------------
# Themes
# --------------------------------------------------------------------------
PALETTES = {
    "dark": dict(bg="#13151a", surface="#1b1e25", surface2="#242832", text="#e7e9ee",
                 muted="#8e96a6", accent="#2dd4bf", accent_text="#06201c", border="#2d323e",
                 ok="#4ade80", bad="#f87171", sel="#2a3a3d"),
    "light": dict(bg="#f3f4f7", surface="#ffffff", surface2="#eaecf1", text="#1a1d24",
                  muted="#667085", accent="#0d9488", accent_text="#ffffff", border="#d3d8e1",
                  ok="#15803d", bad="#b91c1c", sel="#d7efec"),
}


def stylesheet(p: dict) -> str:
    return f"""
    QWidget {{ background: {p['bg']}; color: {p['text']}; font-size: 13px; }}
    QMainWindow, QTabWidget::pane {{ background: {p['bg']}; }}
    QTabWidget::pane {{ border: 1px solid {p['border']}; border-radius: 8px; top: -1px; }}
    QTabBar::tab {{ background: transparent; color: {p['muted']}; padding: 9px 18px;
                    border: none; border-bottom: 2px solid transparent; font-weight: 600; }}
    QTabBar::tab:selected {{ color: {p['text']}; border-bottom: 2px solid {p['accent']}; }}
    QTabBar::tab:hover {{ color: {p['text']}; }}
    QLabel#title {{ font-size: 22px; font-weight: 700; }}
    QLabel#muted, QLabel#note {{ color: {p['muted']}; }}
    QLabel#note {{ font-size: 12px; }}
    QLineEdit, QComboBox, QPlainTextEdit {{
        background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 6px;
        padding: 7px 9px; selection-background-color: {p['accent']}; selection-color: {p['accent_text']}; }}
    QLineEdit:focus, QComboBox:focus {{ border: 1px solid {p['accent']}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{ background: {p['surface']}; border: 1px solid {p['border']};
        selection-background-color: {p['accent']}; selection-color: {p['accent_text']}; outline: none; }}
    QComboBox:disabled, QLineEdit:disabled {{ color: {p['muted']}; }}
    QPushButton, QToolButton {{ background: {p['surface2']}; border: 1px solid {p['border']};
        border-radius: 6px; padding: 7px 14px; }}
    QPushButton:hover, QToolButton:hover {{ border-color: {p['accent']}; }}
    QPushButton:disabled {{ color: {p['muted']}; }}
    QPushButton#primary {{ background: {p['accent']}; color: {p['accent_text']}; border: none;
        font-weight: 700; padding: 8px 20px; }}
    QPushButton#primary:hover {{ border: none; }}
    QPushButton#primary:disabled {{ background: {p['surface2']}; color: {p['muted']}; }}
    QTableWidget {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px;
        gridline-color: transparent; alternate-background-color: {p['surface']}; outline: none; }}
    QTableWidget::item {{ padding: 5px 8px; border-bottom: 1px solid {p['border']}; }}
    QTableWidget::item:selected {{ background: {p['sel']}; color: {p['text']}; }}
    QHeaderView::section {{ background: {p['surface2']}; color: {p['muted']}; border: none;
        padding: 7px 8px; font-weight: 600; }}
    QProgressBar {{ background: {p['surface2']}; border: none; border-radius: 5px; height: 10px;
        text-align: center; color: transparent; }}
    QProgressBar::chunk {{ background: {p['accent']}; border-radius: 5px; }}
    QScrollBar:vertical {{ background: transparent; width: 11px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {p['border']}; border-radius: 5px; min-height: 28px; }}
    QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 0; }}
    QScrollBar::handle:horizontal {{ background: {p['border']}; border-radius: 5px; min-width: 28px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {p['border']};
        border-radius: 4px; background: {p['surface']}; }}
    QCheckBox::indicator:checked {{ background: {p['accent']}; border-color: {p['accent']}; }}
    QToolTip {{ background: {p['surface2']}; color: {p['text']}; border: 1px solid {p['border']}; }}
    QMenu {{ background: {p['surface']}; border: 1px solid {p['border']}; }}
    QMenu::item:selected {{ background: {p['accent']}; color: {p['accent_text']}; }}
    """


# --------------------------------------------------------------------------
# Worker threads
# --------------------------------------------------------------------------
class QueueWorker(QThread):
    line = Signal(str)
    item_update = Signal(int, str, int, str)   # row, status, percent, message
    handoff = Signal(str, list)                # engine id, [rows]
    overall = Signal(int, int)                 # done, total

    def __init__(self, rows: list[int], items: list[Item], settings: dict, tools: dict, out_dir: str):
        super().__init__()
        self.rows, self.items, self.settings = rows, items, settings
        self.tools, self.out_dir = tools, out_dir
        self.runner = core.Runner()

    def stop(self) -> None:
        self.runner.stop()

    def run(self) -> None:
        total = len(self.rows)
        done = 0
        gui_groups: dict[str, list[int]] = {}
        for row in self.rows:
            if self.runner.stopped:
                break
            it = self.items[row]
            if it.engine in GUI_ENGINES:
                gui_groups.setdefault(it.engine, []).append(row)
                continue
            self.item_update.emit(row, "Downloading", 0, "")
            self.line.emit(f"▶ [{ENGINE_LABELS[it.engine]}] {it.url}")
            try:
                plan = core.build_plan(it, self.settings, self.tools, self.out_dir)
            except ToolError as e:
                self.item_update.emit(row, "Failed", 0, str(e))
                self.line.emit(f"✖ {e}")
                done += 1
                self.overall.emit(done, total)
                continue
            state = {"err": ""}

            def on_line(text: str, row=row, state=state) -> None:
                self.line.emit(text)
                m = core.PCT_RE.search(text)
                if m:
                    try:
                        self.item_update.emit(row, "Downloading", min(100, int(float(m.group(1)))), "")
                    except ValueError:
                        pass
                low = text.lower()
                if "error" in low or "traceback" in low or "failed" in low:
                    state["err"] = text.strip()[:160]

            try:
                rc = self.runner.run(plan, on_line)
            except OSError as e:
                rc, state["err"] = 1, str(e)
            if self.runner.stopped:
                self.item_update.emit(row, "Stopped", 0, "")
                break
            if rc == 0:
                self.item_update.emit(row, "Done", 100, "")
                self.line.emit("✔ finished")
            else:
                self.item_update.emit(row, "Failed", 0, state["err"] or f"exit code {rc}")
                self.line.emit(f"✖ exit code {rc}")
            done += 1
            self.overall.emit(done, total)
        if not self.runner.stopped:
            for eng, rows in gui_groups.items():
                self.handoff.emit(eng, rows)
                done += len(rows)
                self.overall.emit(done, total)


class ToolsWorker(QThread):
    line = Signal(str)
    row = Signal(str, str, str, str)     # tool id, installed, latest, state
    progress = Signal(int)
    manual = Signal(str, str, str)       # tool id, message, url

    def __init__(self, mode: str, ids: list[str], tools: dict):
        super().__init__()
        self.mode, self.ids, self.tools = mode, ids, tools

    def run(self) -> None:
        for tid in self.ids:
            tool = self.tools[tid]
            if self.mode == "check":
                inst = core.installed_version(tool)
                try:
                    latest = core.latest_version(tool)
                except Exception as e:  # network trouble
                    self.line.emit(f"Could not check {tool['name']}: {e}")
                    self.row.emit(tid, inst, "", "Installed" if inst else "Not installed")
                    continue
                self.row.emit(tid, inst, latest, core.update_state(tool, inst, latest))
            else:
                try:
                    core.install_or_update(tool, self.line.emit, self.progress.emit)
                except ToolError as e:
                    self.line.emit(f"✖ {tool['name']}: {e}")
                    self.manual.emit(tid, str(e), e.open_url or "")
                except Exception as e:
                    self.line.emit(f"✖ {tool['name']}: {e}")
                inst = core.installed_version(tool)
                self.row.emit(tid, inst, inst, "Up to date" if inst else "Not installed")


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
QUEUE_COLS = ["Service", "Link", "Engine", "Quality", "Status"]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"TuneHarbor {__version__}")
        self.resize(1040, 760)
        self.settings = core.load_settings()
        self.settings.setdefault("quality", {})
        self.tools = core.load_tools()
        self.items: list[Item] = []
        self.qworker: QueueWorker | None = None
        self.tworker: ToolsWorker | None = None
        self._after_install = None
        self.latest: dict[str, str] = {}

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(10)

        head = QHBoxLayout()
        box = QVBoxLayout()
        t = QLabel("TuneHarbor")
        t.setObjectName("title")
        sub = QLabel("One place for your music downloaders – paste links, queue them, download.")
        sub.setObjectName("muted")
        box.addWidget(t)
        box.addWidget(sub)
        head.addLayout(box, 1)
        self.theme_btn = QPushButton()
        self.theme_btn.clicked.connect(self.toggle_theme)
        head.addWidget(self.theme_btn, 0, Qt.AlignTop)
        root.addLayout(head)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self.tabs.addTab(self._build_download_tab(), "Download")
        self.tabs.addTab(self._build_tools_tab(), "Tools && updates")
        self.tabs.addTab(self._build_settings_tab(), "Settings")

        self.apply_theme()
        self.refresh_tools_table()
        self.refresh_options()
        if self.settings.get("auto_check_updates", True):
            self.check_updates()

    # ---- Download tab ------------------------------------------------------
    def _build_download_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(14, 14, 14, 12)
        v.setSpacing(10)

        r1 = QHBoxLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Paste a link (track, album, playlist or video) and press Enter…")
        self.url_edit.setClearButtonEnabled(True)
        self.url_edit.textChanged.connect(self.on_url_changed)
        self.url_edit.returnPressed.connect(self.add_from_entry)
        paste = QPushButton("Paste links")
        paste.setToolTip("Adds every link found on the clipboard")
        paste.clicked.connect(self.paste_clipboard)
        add = QPushButton("Add to queue")
        add.clicked.connect(self.add_from_entry)
        r1.addWidget(self.url_edit, 1)
        r1.addWidget(paste)
        r1.addWidget(add)
        v.addLayout(r1)

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.addWidget(QLabel("Service"), 0, 0)
        g.addWidget(QLabel("Downloader"), 0, 1)
        g.addWidget(QLabel("Quality"), 0, 2)
        self.service_cb = QComboBox()
        self.service_cb.addItem("Auto-detect from link", None)
        for sid, s in SERVICES.items():
            self.service_cb.addItem(s.name, sid)
        self.service_cb.currentIndexChanged.connect(self.refresh_options)
        self.engine_cb = QComboBox()
        self.engine_cb.currentIndexChanged.connect(self.on_engine_changed)
        self.quality_cb = QComboBox()
        self.quality_cb.currentIndexChanged.connect(self.on_quality_changed)
        self.engine_cb.setPlaceholderText("Chosen after you paste a link")
        self.quality_cb.setPlaceholderText("Chosen after you paste a link")
        g.addWidget(self.service_cb, 1, 0)
        g.addWidget(self.engine_cb, 1, 1)
        g.addWidget(self.quality_cb, 1, 2)
        g.setColumnStretch(0, 2)
        g.setColumnStretch(1, 2)
        g.setColumnStretch(2, 4)
        v.addLayout(g)
        self.note = QLabel("")
        self.note.setObjectName("note")
        self.note.setWordWrap(True)
        v.addWidget(self.note)

        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Save to"))
        self.out_edit = QLineEdit(self.settings["output_dir"])
        self.out_edit.editingFinished.connect(self.on_out_changed)
        b = QPushButton("Browse…")
        b.clicked.connect(self.browse_out)
        o = QPushButton("Open folder")
        o.clicked.connect(lambda: self.open_path(self.out_edit.text()))
        r3.addWidget(self.out_edit, 1)
        r3.addWidget(b)
        r3.addWidget(o)
        v.addLayout(r3)

        self.table = QTableWidget(0, len(QUEUE_COLS))
        self.table.setHorizontalHeaderLabels(QUEUE_COLS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.queue_menu)
        QShortcut(QKeySequence.Paste, self.table, activated=self.paste_clipboard,
                  context=Qt.WidgetShortcut)
        QShortcut(QKeySequence.Delete, self.table, activated=self.remove_selected,
                  context=Qt.WidgetShortcut)
        v.addWidget(self.table, 1)

        r4 = QHBoxLayout()
        for text, fn in (("Remove selected", self.remove_selected),
                         ("Clear finished", self.clear_finished),
                         ("Clear all", self.clear_all)):
            btn = QPushButton(text)
            btn.clicked.connect(fn)
            r4.addWidget(btn)
        r4.addStretch(1)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_queue)
        self.go_btn = QPushButton("Download all")
        self.go_btn.setObjectName("primary")
        self.go_btn.clicked.connect(self.start_queue)
        r4.addWidget(self.stop_btn)
        r4.addWidget(self.go_btn)
        v.addLayout(r4)

        r5 = QHBoxLayout()
        self.overall_bar = QProgressBar()
        self.overall_bar.setRange(0, 100)
        self.overall_bar.setTextVisible(False)
        self.status_lbl = QLabel("Queue is empty")
        self.status_lbl.setObjectName("muted")
        self.log_toggle = QToolButton()
        self.log_toggle.setText("Show log")
        self.log_toggle.setCheckable(True)
        self.log_toggle.toggled.connect(self.toggle_log)
        self.status_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        r5.addWidget(self.overall_bar, 2)
        r5.addWidget(self.status_lbl, 3)
        r5.addWidget(self.log_toggle)
        v.addLayout(r5)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        self.log.setMinimumHeight(140)
        self.log.setStyleSheet("font-family: Consolas, 'Cascadia Mono', monospace; font-size: 12px;")
        self.log.hide()
        v.addWidget(self.log)
        return w

    # ---- Tools tab ---------------------------------------------------------
    def _build_tools_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(14, 14, 14, 12)
        v.setSpacing(10)
        info = QLabel(
            "Every downloader lives in its own folder inside <b>tools</b>. To swap one by hand, "
            "replace the files in that folder (the app finds the program automatically). "
            "Updating keeps the previous version in a <i>previous</i> sub-folder.")
        info.setWordWrap(True)
        info.setObjectName("muted")
        v.addWidget(info)

        self.tool_table = QTableWidget(0, 5)
        self.tool_table.setHorizontalHeaderLabels(["Tool", "Used for", "Installed", "Latest", "Status"])
        self.tool_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tool_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tool_table.verticalHeader().hide()
        self.tool_table.setShowGrid(False)
        hh = self.tool_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        for c in (2, 3, 4):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        v.addWidget(self.tool_table, 1)
        self.tool_table.itemSelectionChanged.connect(self.show_tool_note)
        self.tool_note = QLabel("")
        self.tool_note.setObjectName("note")
        self.tool_note.setWordWrap(True)
        v.addWidget(self.tool_note)

        r = QHBoxLayout()
        self.check_btn = QPushButton("Check for updates")
        self.check_btn.clicked.connect(self.check_updates)
        self.inst_sel_btn = QPushButton("Install / update selected")
        self.inst_sel_btn.clicked.connect(self.install_selected)
        self.inst_all_btn = QPushButton("Install / update everything")
        self.inst_all_btn.setObjectName("primary")
        self.inst_all_btn.clicked.connect(self.install_all)
        r.addWidget(self.check_btn)
        r.addWidget(self.inst_sel_btn)
        r.addWidget(self.inst_all_btn)
        r.addStretch(1)
        v.addLayout(r)

        r2 = QHBoxLayout()
        for text, fn in (("Open tools folder", lambda: self.open_path(str(core.TOOLS_DIR))),
                         ("Open selected folder", self.open_selected_folder),
                         ("Open console (log in / set up)", self.open_console),
                         ("Project page", self.open_repo)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            r2.addWidget(b)
        r2.addStretch(1)
        v.addLayout(r2)
        self.tool_bar = QProgressBar()
        self.tool_bar.setRange(0, 100)
        self.tool_bar.setTextVisible(False)
        v.addWidget(self.tool_bar)
        return w

    # ---- Settings tab ------------------------------------------------------
    def _build_settings_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(14, 14, 14, 12)
        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)
        self.cookie_cb = QComboBox()
        self.cookie_cb.addItems(["(none)", "chrome", "edge", "firefox", "brave", "opera", "vivaldi"])
        cur = self.settings.get("cookies_browser", "")
        self.cookie_cb.setCurrentText(cur if cur else "(none)")
        self.cookie_cb.currentTextChanged.connect(self.on_settings_changed)
        form.addRow("yt-dlp: use cookies from", self.cookie_cb)
        self.token_edit = QLineEdit(self.settings.get("scdl_auth_token", ""))
        self.token_edit.setEchoMode(QLineEdit.Password)
        self.token_edit.setPlaceholderText("Optional – SoundCloud OAuth token for Go+ quality / private likes")
        self.token_edit.editingFinished.connect(self.on_settings_changed)
        form.addRow("scdl: SoundCloud auth token", self.token_edit)
        self.auto_chk = QCheckBox("Check for downloader updates when TuneHarbor starts")
        self.auto_chk.setChecked(self.settings.get("auto_check_updates", True))
        self.auto_chk.toggled.connect(self.on_settings_changed)
        form.addRow("", self.auto_chk)
        v.addLayout(form)
        legal = QLabel(
            "TuneHarbor only starts the downloaders you install; it does not bypass anything itself. "
            "Use it for content you own or have the right to download, with your own subscriptions "
            "and logins, and follow each service's terms.")
        legal.setWordWrap(True)
        legal.setObjectName("note")
        v.addSpacing(10)
        v.addWidget(legal)
        v.addStretch(1)
        return w

    # ---- Theme -------------------------------------------------------------
    def apply_theme(self) -> None:
        theme = self.settings.get("theme", "dark")
        self.pal = PALETTES[theme]
        QApplication.instance().setStyleSheet(stylesheet(self.pal))
        self.theme_btn.setText("☀  Light mode" if theme == "dark" else "🌙  Dark mode")
        self.recolor_queue()

    def toggle_theme(self) -> None:
        self.settings["theme"] = "light" if self.settings.get("theme") == "dark" else "dark"
        core.save_settings(self.settings)
        self.apply_theme()

    # ---- Options (service / engine / quality) -------------------------------
    def tool_ready(self, tid: str) -> bool:
        return core.find_executable(self.tools[tid]) is not None

    def current_service(self) -> str | None:
        sid = self.service_cb.currentData()
        return sid or core.detect_service(self.url_edit.text())

    def engine_for(self, svc: str) -> str:
        eng = self.settings.get("engines", {}).get(svc)
        return eng if eng in SERVICES[svc].engines else SERVICES[svc].engines[0]

    def quality_for(self, engine: str, svc: str) -> str:
        opts = [q for q, _ in core.qualities_for(engine, svc)]
        saved = self.settings.get("quality", {}).get(engine)
        return saved if saved in opts else opts[0]

    def on_url_changed(self, _t: str = "") -> None:
        if self.service_cb.currentData() is None:
            self.refresh_options()

    def refresh_options(self) -> None:
        svc = self.current_service()
        self.engine_cb.blockSignals(True)
        self.engine_cb.clear()
        if svc is None:
            self.engine_cb.setEnabled(False)
            self.engine_cb.blockSignals(False)
            self.quality_cb.blockSignals(True)
            self.quality_cb.clear()
            self.quality_cb.setEnabled(False)
            self.quality_cb.blockSignals(False)
            self.note.setText("Paste a link and the service is detected automatically "
                              "(or pick one above)." if not self.url_edit.text().strip()
                              else "Couldn't tell which service this link is from – pick it above.")
            return
        self.engine_cb.setEnabled(True)
        want = self.engine_for(svc)
        for eid in SERVICES[svc].engines:
            label = ENGINE_LABELS[eid] + ("" if self.tool_ready(eid) else "  – not installed")
            self.engine_cb.addItem(label, eid)
        self.engine_cb.setCurrentIndex(max(0, self.engine_cb.findData(want)))
        self.engine_cb.blockSignals(False)
        self.fill_quality()

    def fill_quality(self) -> None:
        svc = self.current_service()
        eng = self.engine_cb.currentData()
        self.quality_cb.blockSignals(True)
        self.quality_cb.clear()
        if not svc or not eng:
            self.quality_cb.blockSignals(False)
            return
        for qid, label in core.qualities_for(eng, svc):
            self.quality_cb.addItem(label, qid)
        self.quality_cb.setEnabled(eng not in GUI_ENGINES)
        self.quality_cb.setCurrentIndex(max(0, self.quality_cb.findData(self.quality_for(eng, svc))))
        self.quality_cb.blockSignals(False)
        self.note.setText(core.quality_note(eng, svc))

    def on_engine_changed(self) -> None:
        svc, eng = self.current_service(), self.engine_cb.currentData()
        if svc and eng:
            self.settings.setdefault("engines", {})[svc] = eng
            core.save_settings(self.settings)
            self.fill_quality()

    def on_quality_changed(self) -> None:
        eng, q = self.engine_cb.currentData(), self.quality_cb.currentData()
        if eng and q:
            self.settings.setdefault("quality", {})[eng] = q
            core.save_settings(self.settings)

    # ---- Queue -------------------------------------------------------------
    def add_urls(self, urls: list[str]) -> int:
        added = 0
        forced = self.service_cb.currentData()
        existing = {i.url for i in self.items}
        for u in urls:
            if u in existing:
                continue
            svc = forced or core.detect_service(u)
            if svc is None:
                self.status_lbl.setText(f"Skipped (unknown service): {u[:60]}")
                continue
            if svc == self.current_service() and self.engine_cb.currentData():
                eng, q = self.engine_cb.currentData(), self.quality_cb.currentData()
            else:
                eng = self.engine_for(svc)
                q = self.quality_for(eng, svc)
            it = Item(u, svc, eng, q)
            self.items.append(it)
            existing.add(u)
            self.append_row(it)
            added += 1
        self.update_status_label()
        return added

    def append_row(self, it: Item) -> None:
        r = self.table.rowCount()
        self.table.insertRow(r)
        vals = [SERVICES[it.service].name, it.url, ENGINE_LABELS[it.engine].replace(" (opens app)", ""),
                core.short_quality(it.engine, it.service, it.quality), it.status]
        for c, val in enumerate(vals):
            cell = QTableWidgetItem(val)
            cell.setToolTip(val if c != 4 else "")
            self.table.setItem(r, c, cell)
        self.recolor_row(r)

    def recolor_row(self, r: int) -> None:
        st = self.items[r].status
        color = {"Done": self.pal["ok"], "Failed": self.pal["bad"],
                 "Downloading": self.pal["accent"]}.get(st, self.pal["muted"])
        cell = self.table.item(r, 4)
        if cell:
            cell.setForeground(QColor(color))

    def recolor_queue(self) -> None:
        if hasattr(self, "table"):
            for r in range(self.table.rowCount()):
                self.recolor_row(r)

    def add_from_entry(self) -> None:
        text = self.url_edit.text().strip()
        urls = core.extract_urls(text)
        if not urls:
            self.status_lbl.setText("That doesn't look like a link (it should start with http).")
            return
        self.add_urls(urls)
        self.url_edit.clear()

    def paste_clipboard(self) -> None:
        text = QGuiApplication.clipboard().text()
        urls = core.extract_urls(text)
        if not urls:
            self.status_lbl.setText("No links found on the clipboard.")
            return
        n = self.add_urls(urls)
        self.status_lbl.setText(f"Added {n} link(s) from the clipboard")

    def selected_rows(self) -> list[int]:
        return sorted({i.row() for i in self.table.selectedIndexes()})

    def remove_rows(self, rows: list[int]) -> None:
        if self.qworker and self.qworker.isRunning():
            return
        for r in reversed(rows):
            self.table.removeRow(r)
            del self.items[r]
        self.update_status_label()

    def remove_selected(self) -> None:
        self.remove_rows(self.selected_rows())

    def clear_finished(self) -> None:
        self.remove_rows([i for i, it in enumerate(self.items) if it.status == "Done"])

    def clear_all(self) -> None:
        self.remove_rows(list(range(len(self.items))))

    def queue_menu(self, pos) -> None:
        m = QMenu(self)
        a1 = m.addAction("Remove selected")
        a2 = m.addAction("Retry selected")
        act = m.exec(self.table.viewport().mapToGlobal(pos))
        if act == a1:
            self.remove_selected()
        elif act == a2:
            for r in self.selected_rows():
                self.set_item(r, "Queued", 0, "")

    def set_item(self, r: int, status: str, pct: int, msg: str) -> None:
        it = self.items[r]
        it.status, it.progress, it.message = status, pct, msg
        text = status
        if status == "Downloading" and pct:
            text = f"Downloading {pct}%"
        if status == "Failed" and msg:
            text = f"Failed – {msg}"
        cell = self.table.item(r, 4)
        cell.setText(text)
        cell.setToolTip(msg)
        self.recolor_row(r)

    def update_status_label(self) -> None:
        n = len(self.items)
        waiting = sum(1 for i in self.items if i.status in ("Queued", "Failed", "Stopped"))
        self.status_lbl.setText("Queue is empty" if n == 0 else f"{n} in queue · {waiting} waiting")

    # ---- Output folder -----------------------------------------------------
    def browse_out(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose download folder", self.out_edit.text())
        if d:
            self.out_edit.setText(d)
            self.on_out_changed()

    def on_out_changed(self) -> None:
        self.settings["output_dir"] = self.out_edit.text().strip() or str(core.DEFAULT_OUT)
        core.save_settings(self.settings)

    def open_path(self, p: str) -> None:
        Path(p).mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    # ---- Running the queue -------------------------------------------------
    def toggle_log(self, on: bool) -> None:
        self.log.setVisible(on)
        self.log_toggle.setText("Hide log" if on else "Show log")

    def append_log(self, text: str) -> None:
        self.log.appendPlainText(text)

    def pending_rows(self) -> list[int]:
        return [i for i, it in enumerate(self.items) if it.status in ("Queued", "Failed", "Stopped")]

    def start_queue(self) -> None:
        rows = self.pending_rows()
        if not rows:
            self.status_lbl.setText("Nothing to download – add some links first.")
            return
        self.on_out_changed()
        if any(self.items[r].engine == "hiro" for r in rows) and self.tool_ready("hiro") \
                and not core.hiro_signed_in(self.tools["hiro"]):
            ans = QMessageBox.question(
                self, "Sign in to Apple Music",
                "Hiro isn't signed in yet. Sign in now? (A console window will open; "
                "press Download all again when you're done.)")
            if ans == QMessageBox.Yes:
                self.hiro_sign_in("hiro")
            return
        if any(self.items[r].engine == "lucidadl" for r in rows) and self.tool_ready("lucidadl") \
                and not core.lucida_setup_done(self.tools["lucidadl"]):
            ans = QMessageBox.question(
                self, "One-time setup for lucidadl",
                "lucidadl hasn't been set up yet (it installs the browser access it needs, once).\n\n"
                "Yes = open the setup console now (press Download all again afterwards).\n"
                "No = try the download anyway.")
            if ans == QMessageBox.Yes:
                self.lucida_setup("lucidadl")
                return
        needed: list[str] = []
        for r in rows:
            e = self.items[r].engine
            if not self.tool_ready(e) and e not in needed:
                needed.append(e)
            if e in NEEDS_FFMPEG and core.ffmpeg_dir() is None and "ffmpeg" not in needed:
                needed.append("ffmpeg")
        if needed:
            names = ", ".join(self.tools[t]["name"] for t in needed)
            ans = QMessageBox.question(
                self, "Install missing tools?",
                f"These tools aren't installed yet: {names}.\n\nDownload and install them now?")
            if ans != QMessageBox.Yes:
                return
            self._after_install = self.start_queue
            self.run_tools("install", needed)
            return
        self._launch_queue(rows)

    def _launch_queue(self, rows: list[int]) -> None:
        for r in rows:
            self.set_item(r, "Queued", 0, "")
        self.overall_bar.setValue(0)
        self.qworker = QueueWorker(rows, self.items, self.settings, self.tools, self.out_edit.text())
        self.qworker.line.connect(self.append_log)
        self.qworker.item_update.connect(self.set_item)
        self.qworker.handoff.connect(self.on_handoff)
        self.qworker.overall.connect(lambda d, t: self.overall_bar.setValue(int(d * 100 / max(1, t))))
        self.qworker.finished.connect(self.queue_finished)
        self.go_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_lbl.setText("Downloading…")
        self.qworker.start()

    def stop_queue(self) -> None:
        if self.qworker:
            self.qworker.stop()
            self.status_lbl.setText("Stopping…")

    def queue_finished(self) -> None:
        self.go_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        done = sum(1 for i in self.items if i.status == "Done")
        failed = sum(1 for i in self.items if i.status == "Failed")
        self.status_lbl.setText(f"Finished – {done} done" + (f", {failed} failed (see log)" if failed else ""))

    def on_handoff(self, engine: str, rows: list[int]) -> None:
        urls = "\n".join(self.items[r].url for r in rows)
        QGuiApplication.clipboard().setText(urls)
        try:
            plan = core.build_plan(self.items[rows[0]], self.settings, self.tools, self.out_edit.text())
            core.launch_gui(plan)
            for r in rows:
                self.set_item(r, "Opened app", 100, "")
            self.append_log(f"Opened {ENGINE_LABELS[engine]}; {len(rows)} link(s) are on the clipboard – "
                            f"paste them there and set the save folder to {self.out_edit.text()}")
        except (ToolError, OSError) as e:
            for r in rows:
                self.set_item(r, "Failed", 0, str(e))

    # ---- Tools tab logic ---------------------------------------------------
    def refresh_tools_table(self) -> None:
        self.tool_table.setRowCount(0)
        for tid, t in self.tools.items():
            r = self.tool_table.rowCount()
            self.tool_table.insertRow(r)
            inst = core.installed_version(t)
            latest = self.latest.get(tid, "")
            state = core.update_state(t, inst, latest) if inst or latest else "Not installed"
            vals = [t["name"], t["used_for"], inst or "–", latest or "–", state]
            for c, val in enumerate(vals):
                cell = QTableWidgetItem(val)
                cell.setData(Qt.UserRole, tid)
                self.tool_table.setItem(r, c, cell)
            self.color_tool_row(r, state)

    def color_tool_row(self, r: int, state: str) -> None:
        col = {"Up to date": "ok", "Update available": "accent", "Not installed": "bad"}.get(state, "muted")
        self.tool_table.item(r, 4).setForeground(QColor(self.pal[col]))

    def tool_row_of(self, tid: str) -> int:
        for r in range(self.tool_table.rowCount()):
            if self.tool_table.item(r, 0).data(Qt.UserRole) == tid:
                return r
        return -1

    def selected_tool(self) -> str | None:
        rows = {i.row() for i in self.tool_table.selectedIndexes()}
        return self.tool_table.item(min(rows), 0).data(Qt.UserRole) if rows else None

    def show_tool_note(self) -> None:
        tid = self.selected_tool()
        self.tool_note.setText(self.tools[tid].get("note", "") if tid else "")

    def run_tools(self, mode: str, ids: list[str]) -> None:
        if self.tworker and self.tworker.isRunning():
            return
        self.tworker = ToolsWorker(mode, ids, self.tools)
        self.tworker.line.connect(self.append_log)
        self.tworker.row.connect(self.on_tool_row)
        self.tworker.progress.connect(self.tool_bar.setValue)
        self.tworker.manual.connect(self.on_manual)
        self.tworker.finished.connect(self.tools_finished)
        for b in (self.check_btn, self.inst_sel_btn, self.inst_all_btn, self.go_btn):
            b.setEnabled(False)
        self.status_lbl.setText("Working on tools… (see log)")
        if mode == "install":
            self.log_toggle.setChecked(True)
        self.tworker.start()

    def on_tool_row(self, tid: str, inst: str, latest: str, state: str) -> None:
        self.latest[tid] = latest
        r = self.tool_row_of(tid)
        if r < 0:
            return
        self.tool_table.item(r, 2).setText(inst or "–")
        self.tool_table.item(r, 3).setText(latest or "–")
        self.tool_table.item(r, 4).setText(state)
        self.color_tool_row(r, state)

    def tools_finished(self) -> None:
        for b in (self.check_btn, self.inst_sel_btn, self.inst_all_btn, self.go_btn):
            b.setEnabled(True)
        self.tool_bar.setValue(0)
        self.refresh_options()
        self.update_status_label()
        cb, self._after_install = self._after_install, None
        if cb:
            cb()

    def on_manual(self, tid: str, msg: str, url: str) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("Manual step needed")
        box.setText(msg)
        open_btn = box.addButton("Open page", QMessageBox.AcceptRole) if url else None
        folder_btn = box.addButton("Open its folder", QMessageBox.ActionRole)
        box.addButton("Close", QMessageBox.RejectRole)
        box.exec()
        if open_btn and box.clickedButton() is open_btn:
            webbrowser.open(url)
        elif box.clickedButton() is folder_btn:
            self.open_path(self.tools[tid]["dir"])

    def check_updates(self) -> None:
        self.run_tools("check", list(self.tools))

    def install_selected(self) -> None:
        tid = self.selected_tool()
        if tid:
            self.run_tools("install", [tid])

    def install_all(self) -> None:
        ids = []
        for tid, t in self.tools.items():
            inst = core.installed_version(t)
            state = core.update_state(t, inst, self.latest.get(tid, ""))
            if state in ("Not installed", "Update available"):
                ids.append(tid)
        if not ids:
            ids = list(self.tools)
        self.run_tools("install", ids)

    def open_selected_folder(self) -> None:
        tid = self.selected_tool()
        self.open_path(self.tools[tid]["dir"] if tid else str(core.TOOLS_DIR))

    def open_repo(self) -> None:
        tid = self.selected_tool()
        if tid:
            webbrowser.open(f"https://github.com/{self.tools[tid]['repo']}")

    def open_console(self) -> None:
        tid = self.selected_tool()
        if not tid:
            return
        if self.tools[tid].get("login"):
            self.hiro_sign_in(tid)
            return
        if self.tools[tid].get("setup"):
            self.lucida_setup(tid)
            return
        exe = core.find_executable(self.tools[tid])
        if exe is None:
            QMessageBox.information(self, "Not installed", "Install this tool first.")
            return
        cmdline = core.console_cmdline(self.tools[tid])
        if cmdline:
            if core.IS_WIN:
                subprocess.Popen(f'cmd /k "{cmdline}"', cwd=str(exe.parent),
                                 creationflags=subprocess.CREATE_NEW_CONSOLE)
                self.status_lbl.setText("Log in in the window that opened, close it, then press Download all.")
            else:
                QMessageBox.information(self, "Console", f"Run in a terminal:\n{cmdline}")
            return
        if core.IS_WIN:
            subprocess.Popen(["cmd", "/k", str(exe)], cwd=str(exe.parent),
                             creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            QMessageBox.information(self, "Console", f"Run in a terminal:\n{exe}")

    def lucida_setup(self, tid: str = "lucidadl") -> bool:
        """Open a console that runs lucidadl's one-time 'lucida setup'."""
        tool = self.tools[tid]
        try:
            cmdline = core.lucida_setup_cmdline(tool)
        except ToolError as e:
            QMessageBox.warning(self, "Set up lucidadl", str(e))
            return False
        if core.IS_WIN:
            subprocess.Popen(f'cmd /k "{cmdline}"', cwd=str(Path(tool["dir"])),
                             creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status_lbl.setText("Finish the setup in the console window, then press Download all.")
        else:
            QMessageBox.information(self, "Set up lucidadl", f"Run in a terminal:\n{cmdline}")
        return True

    def hiro_sign_in(self, tid: str = "hiro") -> bool:
        """Open a console where the user signs in to Apple Music through Hiro."""
        tool = self.tools[tid]
        if core.find_executable(tool) is None:
            QMessageBox.information(self, "Not installed",
                                    "Install Hiro first (select it, then 'Install / update selected').")
            return False
        first_time = not core.hiro_signed_in(tool)
        email, ok = QInputDialog.getText(
            self, "Sign in to Apple Music",
            "Apple ID email.\n\nA console window opens where you type your password and, if asked, "
            "the 6-digit code Apple sends to your other device. Your password is never stored by "
            "TuneHarbor.\n\nThe first sign-in registers this PC as a device on your Apple account "
            "(accounts have a limited number of device slots), so you only need to do it once.",
            QLineEdit.Normal, self.settings.get("hiro_email", ""))
        email = email.strip()
        if not ok or not email:
            return False
        self.settings["hiro_email"] = email
        core.save_settings(self.settings)
        try:
            cmdline = core.hiro_login_cmdline(tool, email)
        except ToolError as e:
            QMessageBox.warning(self, "Sign in", str(e))
            return False
        if core.IS_WIN:
            subprocess.Popen(f'cmd /k "{cmdline}"', cwd=str(Path(tool["dir"])),
                             creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status_lbl.setText("Finish signing in in the console window, then press Download all.")
        else:
            QMessageBox.information(self, "Sign in", f"Run in a terminal:\n{cmdline}")
        return True

    # ---- Settings ----------------------------------------------------------
    def on_settings_changed(self, *_a) -> None:
        c = self.cookie_cb.currentText()
        self.settings["cookies_browser"] = "" if c == "(none)" else c
        self.settings["scdl_auth_token"] = self.token_edit.text().strip()
        self.settings["auto_check_updates"] = self.auto_chk.isChecked()
        core.save_settings(self.settings)

    def closeEvent(self, e) -> None:
        if self.qworker and self.qworker.isRunning():
            self.qworker.stop()
            self.qworker.wait(3000)
        super().closeEvent(e)


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("TuneHarbor")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
