"""National ID Shield — Arabic RTL GUI (PySide6)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, QThread, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton,
    QRadioButton, QTextEdit, QVBoxLayout, QWidget,
)

from core import APP_NAME_AR, VERSION, Organiser, ScanConfig, undo_last
import updater

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ASSETS = BASE / "assets"

STYLE = """
QMainWindow, QWidget { background:#0f172a; color:#e2e8f0;
  font-family:'Segoe UI','Tahoma',sans-serif; font-size:14px; }
QFrame#card { background:#1e293b; border:1px solid #334155; border-radius:14px; }
QLabel#title { font-size:26px; font-weight:800; color:#f8fafc; }
QLabel#sub { color:#94a3b8; font-size:13px; }
QLabel#statNum { font-size:26px; font-weight:800; }
QLabel#statLbl { color:#94a3b8; font-size:12px; }
QLineEdit { background:#0b1220; border:1px solid #334155; border-radius:9px;
  padding:8px 10px; color:#f1f5f9; }
QPushButton { background:#0d9488; color:white; border:none; border-radius:10px;
  padding:10px 18px; font-weight:700; }
QPushButton:hover { background:#14b8a6; }
QPushButton:disabled { background:#334155; color:#94a3b8; }
QPushButton#danger { background:#dc2626; }
QPushButton#danger:hover { background:#ef4444; }
QPushButton#ghost { background:#1e293b; border:1px solid #475569; color:#e2e8f0; }
QProgressBar { background:#0b1220; border:1px solid #334155; border-radius:9px;
  height:20px; text-align:center; color:#f8fafc; font-weight:700; }
QProgressBar::chunk { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,
  stop:0 #0d9488, stop:1 #f59e0b); border-radius:8px; }
QTextEdit { background:#0b1220; border:1px solid #334155; border-radius:10px;
  color:#cbd5e1; font-size:12px; }
QCheckBox, QRadioButton { spacing:8px; }
"""


class ScanWorker(QThread):
    log = Signal(str)
    progress = Signal(int, int)
    counts = Signal(dict)
    finished_ok = Signal(dict)
    failed = Signal(str)

    def __init__(self, config: ScanConfig):
        super().__init__()
        self.config = config
        self.organiser: Organiser | None = None

    def run(self):
        try:
            self.organiser = Organiser(
                self.config,
                log=self.log.emit,
                progress=lambda d, t, _r: (
                    self.progress.emit(d, t),
                    self.counts.emit(dict(self.organiser.counts)),
                ),
            )
            result = self.organiser.run()
            self.finished_ok.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))

    def stop(self):
        if self.organiser:
            self.organiser.stop_requested = True


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME_AR} v{VERSION}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(980, 760)
        icon = ASSETS / "icon.png"
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))
        self.worker: ScanWorker | None = None
        self._build()
        QTimer.singleShot(1500, self._check_update)
        self.setStyleSheet(STYLE)

    def _check_update(self):
        import threading
        def work():
            info = updater.fetch_latest()
            if info and updater.is_newer(info.get("version", ""), VERSION):
                QTimer.singleShot(0, lambda: self._offer_update(info))
        threading.Thread(target=work, daemon=True).start()

    def _offer_update(self, info):
        answer = QMessageBox.question(
            self, APP_NAME_AR,
            f"فيه تحديث صغير جاهز (نسخة {info['version']}، حجمه حوالي "
            f"{info.get('size_kb', '?')} كيلوبايت بس، مش البرنامج كله).\n"
            "ننزّله ونعيد تشغيل البرنامج؟")
        if answer == QMessageBox.Yes:
            try:
                updater.download_and_install(info)
            except Exception as exc:
                QMessageBox.warning(self, APP_NAME_AR, f"التحديث فشل: {exc}")
                return
            updater.restart()

    # ------------------------------------------------------------- layout
    def _stat_card(self, number: str, label: str, color: str):
        frame = QFrame(objectName="card")
        lay = QVBoxLayout(frame)
        num = QLabel(number, objectName="statNum")
        num.setStyleSheet(f"color:{color}")
        num.setAlignment(Qt.AlignCenter)
        lbl = QLabel(label, objectName="statLbl")
        lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(num)
        lay.addWidget(lbl)
        return frame, num

    def _folder_row(self, label: str, edit: QLineEdit, slot):
        row = QHBoxLayout()
        row.addWidget(QLabel(label))
        row.addWidget(edit, 1)
        btn = QPushButton("اختيار…", objectName="ghost")
        btn.clicked.connect(slot)
        row.addWidget(btn)
        return row

    def _build(self):
        root = QWidget()
        lay = QVBoxLayout(root)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(12)

        banner = ASSETS / "banner.jpg"
        if banner.exists():
            pic = QLabel()
            pix = QPixmap(str(banner)).scaledToWidth(940, Qt.SmoothTransformation)
            pic.setPixmap(pix)
            pic.setAlignment(Qt.AlignCenter)
            lay.addWidget(pic)
        title = QLabel(f"🛡️ {APP_NAME_AR}", objectName="title")
        lay.addWidget(title)
        lay.addWidget(QLabel(
            "بيفحص ملفات PDF والصور بالذكاء الاصطناعي (حتى المصوّرة بالكاميرا أو المقلوبة)، "
            "وبيعزل اللي فيها أرقام قومية مصرية في فولدر لوحده. كل حاجة بتتم على جهازك، "
            "مفيش أي ملف أو رقم بيطلع بره.", objectName="sub"))

        stats = QHBoxLayout()
        self.cards = {}
        for key, label, color in (
            ("confirmed", "🔴 فيه رقم قومي مؤكد", "#f87171"),
            ("probable", "🟡 محتاج مراجعة", "#fbbf24"),
            ("clean", "🟢 نظيف", "#34d399"),
            ("error", "⚠️ أخطاء", "#94a3b8"),
        ):
            frame, num = self._stat_card("0", label, color)
            self.cards[key] = num
            stats.addWidget(frame)
        lay.addLayout(stats)

        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("فولدر الملفات اللي حملتها…")
        lay.addLayout(self._folder_row("📂 فولدر الملفات:", self.input_edit,
                                       self._pick_input))
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("هيتحدد تلقائياً جوه فولدر الملفات")
        lay.addLayout(self._folder_row("📁 فولدر النتيجة:", self.output_edit,
                                       self._pick_output))

        options = QHBoxLayout()
        self.mode_move = QRadioButton("نقل الملفات (عزل فعلي)")
        self.mode_move.setChecked(True)
        self.mode_copy = QRadioButton("نسخ فقط")
        self.mode_report = QRadioButton("تقرير فقط بدون نقل")
        options.addWidget(self.mode_move)
        options.addWidget(self.mode_copy)
        options.addWidget(self.mode_report)
        options.addStretch(1)
        lay.addLayout(options)

        checks = QHBoxLayout()
        self.deep = QCheckBox("فحص عميق (OCR لكل صفحة + كل الاتجاهات — أبطأ وأدق)")
        self.move_clean = QCheckBox("انقل النظيف كمان لفولدر لوحده")
        checks.addWidget(self.deep)
        checks.addWidget(self.move_clean)
        checks.addStretch(1)
        lay.addLayout(checks)

        buttons = QHBoxLayout()
        self.start_btn = QPushButton("▶ ابدأ الفحص والعزل")
        self.start_btn.clicked.connect(self._start)
        self.stop_btn = QPushButton("⏹ إيقاف", objectName="danger")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop)
        self.open_btn = QPushButton("فتح فولدر النتيجة", objectName="ghost")
        self.open_btn.clicked.connect(self._open_output)
        self.undo_btn = QPushButton("↩ تراجع عن آخر نقل", objectName="ghost")
        self.undo_btn.clicked.connect(self._undo)
        buttons.addWidget(self.start_btn)
        buttons.addWidget(self.stop_btn)
        buttons.addWidget(self.open_btn)
        buttons.addWidget(self.undo_btn)
        buttons.addStretch(1)
        lay.addLayout(buttons)

        self.bar = QProgressBar()
        self.bar.setValue(0)
        lay.addWidget(self.bar)

        self.log_view = QTextEdit(readOnly=True)
        lay.addWidget(self.log_view, 1)
        self.setCentralWidget(root)
        self._log("جاهز. اختر فولدر الملفات ودوس ابدأ. "
                  "الفحص بياخد وقته على حسب عدد الملفات، وتقدر توقف وتكمل بعدين.")

    # -------------------------------------------------------------- slots
    def _log(self, msg: str):
        self.log_view.append(msg)

    def _pick_input(self):
        folder = QFileDialog.getExistingDirectory(self, "اختر فولدر الملفات")
        if folder:
            self.input_edit.setText(folder)
            if not self.output_edit.text().strip():
                self.output_edit.setText(
                    str(Path(folder) / "_تصنيف_الأرقام_القومية"))

    def _pick_output(self):
        folder = QFileDialog.getExistingDirectory(self, "اختر فولدر النتيجة")
        if folder:
            self.output_edit.setText(folder)

    def _config(self) -> ScanConfig | None:
        input_dir = Path(self.input_edit.text().strip())
        if not input_dir.is_dir():
            QMessageBox.warning(self, APP_NAME_AR, "اختر فولدر ملفات صحيح الأول.")
            return None
        output_text = self.output_edit.text().strip()
        output_dir = Path(output_text) if output_text else \
            input_dir / "_تصنيف_الأرقام_القومية"
        mode = ("move" if self.mode_move.isChecked()
                else "copy" if self.mode_copy.isChecked() else "report_only")
        return ScanConfig(input_dir=input_dir, output_dir=output_dir, mode=mode,
                          move_clean=self.move_clean.isChecked(),
                          deep=self.deep.isChecked())

    def _start(self):
        config = self._config()
        if config is None:
            return
        if config.mode == "move":
            answer = QMessageBox.question(
                self, APP_NAME_AR,
                "الملفات اللي فيها رقم قومي هتتنقل لفولدر لوحدها.\n"
                "تقدر تتراجع بعدين من زرار «تراجع عن آخر نقل».\n\nنكمل؟")
            if answer != QMessageBox.Yes:
                return
        for num in self.cards.values():
            num.setText("0")
        self.bar.setValue(0)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.worker = ScanWorker(config)
        self.worker.log.connect(self._log)
        self.worker.progress.connect(self._on_progress)
        self.worker.counts.connect(self._on_counts)
        self.worker.finished_ok.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _stop(self):
        if self.worker:
            self.worker.stop()
            self._log("جاري الإيقاف بعد الملف الحالي…")

    def _on_progress(self, done: int, total: int):
        self.bar.setMaximum(max(total, 1))
        self.bar.setValue(done)
        self.bar.setFormat(f"{done} / {total}")

    def _on_counts(self, counts: dict):
        for key, num in self.cards.items():
            num.setText(str(counts.get(key, 0)))

    def _on_finished(self, counts: dict):
        self._on_counts(counts)
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        QMessageBox.information(
            self, APP_NAME_AR,
            f"خلص الفحص ✅\n\n🔴 فيه رقم قومي مؤكد: {counts.get('confirmed', 0)}\n"
            f"🟡 محتاج مراجعة: {counts.get('probable', 0)}\n"
            f"🟢 نظيف: {counts.get('clean', 0)}\n"
            f"⚠️ أخطاء: {counts.get('error', 0)}\n\n"
            "افتح فولدر النتيجة هتلاقي التصنيف والتقرير.")

    def _on_failed(self, message: str):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        QMessageBox.critical(self, APP_NAME_AR, f"حصل خطأ:\n{message}")

    def _open_output(self):
        config = self._config()
        if config is None:
            return
        config.output_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(config.output_dir)  # noqa: S606
        elif sys.platform == "darwin":
            os.system(f'open "{config.output_dir}"')
        else:
            os.system(f'xdg-open "{config.output_dir}"')

    def _undo(self):
        config = self._config()
        if config is None:
            return
        restored = undo_last(config.output_dir, log=self._log)
        QMessageBox.information(self, APP_NAME_AR,
                                f"تمت إعادة {restored} ملف لمكانه الأصلي.")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME_AR)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
