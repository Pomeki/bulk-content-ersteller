from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QSpinBox,
    QLineEdit,
    QPlainTextEdit,
    QComboBox,
    QPushButton,
    QFileDialog,
    QProgressBar,
    QTextEdit,
    QMessageBox,
    QDialog,
)

from app.ui.dialogs.settings_dialog import SettingsDialog
from app.config import AppSettings
from app.services.generator import GenerationRunner, Task
from app.services.providers.gemini_provider import GeminiProvider
from app.services.providers.openai_provider import OpenAITextProvider
from app.services.providers.openrouter_provider import OpenRouterTextProvider
from app.services.scoring.gemini_scorer import GeminiScoringProvider
from app.services.scoring.openai_scorer import OpenAIScoringProvider
from app.services.scoring.openrouter_scorer import OpenRouterScoringProvider


class MainWindow(QMainWindow):
    request_start = Signal()
    request_cancel = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Bulk Content Ersteller")
        self.resize(QSize(1000, 720))

        self._settings = AppSettings()
        self._build_menu()
        self._build_ui()
        self._load_defaults()

    def _build_menu(self) -> None:
        menubar = self.menuBar()
        settings_menu = menubar.addMenu("Einstellungen")

        open_settings = QAction("Einstellungen…", self)
        open_settings.triggered.connect(self._open_settings)
        settings_menu.addAction(open_settings)

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)

        # Formular
        form = QFormLayout()

        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 10000)
        self.spin_count.setValue(5)

        self.edit_keyword = QLineEdit()
        self.edit_keyword.setPlaceholderText("Keyword…")

        self.edit_prompt = QPlainTextEdit()
        self.edit_prompt.setPlaceholderText("Prompt… z.B. Schreibe einen Produkttext zu {keyword} – Variante {index}.")
        self.edit_prompt.setMaximumBlockCount(20000)

        self.combo_min_score = QComboBox()
        for i in range(0, 11):
            self.combo_min_score.addItem(str(i), i)
        self.combo_min_score.setCurrentIndex(7)

        self.combo_max_revisions = QComboBox()
        for i in range(0, 4):
            self.combo_max_revisions.addItem(str(i), i)
        self.combo_max_revisions.setCurrentIndex(2)

        out_layout = QHBoxLayout()
        self.edit_outdir = QLineEdit()
        self.btn_browse = QPushButton("Durchsuchen…")
        self.btn_browse.clicked.connect(self._select_output_dir)
        out_layout.addWidget(self.edit_outdir)
        out_layout.addWidget(self.btn_browse)

        form.addRow("Stückzahl", self.spin_count)
        form.addRow("Keyword", self.edit_keyword)
        form.addRow("Prompt", self.edit_prompt)
        form.addRow("Mindest-Score", self.combo_min_score)
        form.addRow("Max. Überarbeitungen", self.combo_max_revisions)
        form.addRow("Ausgabeordner", out_layout)

        main_layout.addLayout(form)

        # Aktionen
        actions = QHBoxLayout()
        self.btn_generate = QPushButton("Generieren")
        self.btn_generate.clicked.connect(self._on_generate)
        self.btn_cancel = QPushButton("Abbrechen")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._on_cancel)
        actions.addWidget(self.btn_generate)
        actions.addWidget(self.btn_cancel)
        main_layout.addLayout(actions)

        # Progress & Log
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        main_layout.addWidget(self.progress)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        main_layout.addWidget(self.log)

    def _load_defaults(self) -> None:
        # Lade Standardwerte aus Einstellungen
        out_dir = self._settings.get_output_dir()
        if out_dir:
            self.edit_outdir.setText(out_dir)

        min_score = self._settings.get_default_min_score()
        self.combo_min_score.setCurrentIndex(min_score if 0 <= min_score <= 10 else 7)

        max_revs = self._settings.get_default_max_revisions()
        self.combo_max_revisions.setCurrentIndex(max_revs if 0 <= max_revs <= 3 else 2)

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self)
        if dlg.exec() == QDialog.Accepted:
            # evtl. Defaultwerte aktualisieren
            self._load_defaults()
            self._append_log("Einstellungen gespeichert.")

    def _select_output_dir(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Ausgabeordner wählen")
        if directory:
            self.edit_outdir.setText(directory)
            self._settings.set_output_dir(directory)

    def _on_generate(self) -> None:
        if not self._validate_inputs():
            return
        self._append_log("Starte Generierung…")
        self._start_generation()

    def _on_cancel(self) -> None:
        self.request_cancel.emit()
        self._append_log("Abbruch angefordert.")

    def _validate_inputs(self) -> bool:
        # Reset vorherige Fehlerzustände
        for w in (self.edit_keyword, self.edit_prompt, self.edit_outdir):
            w.setProperty("error", False)
            w.setToolTip("")
            w.style().unpolish(w)
            w.style().polish(w)

        if not self.edit_keyword.text().strip():
            self._flag_error(self.edit_keyword, "Bitte ein Keyword angeben.")
            return False
        if not self.edit_prompt.toPlainText().strip():
            self._flag_error(self.edit_prompt, "Bitte einen Prompt angeben.")
            return False
        out_dir = self.edit_outdir.text().strip()
        if not out_dir:
            self._flag_error(self.edit_outdir, "Bitte einen Ausgabeordner wählen.")
            return False
        if not Path(out_dir).exists():
            self._flag_error(self.edit_outdir, "Der Ausgabeordner existiert nicht.")
            return False
        return True

    def _append_log(self, message: str) -> None:
        self.log.append(message)

    def _flag_error(self, widget, tooltip: str) -> None:
        widget.setProperty("error", True)
        widget.setToolTip(tooltip)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        QMessageBox.warning(self, "Fehler", tooltip)

    # --- Generation wiring ---
    def _create_text_provider(self, code: str):
        if code == "gemini":
            return GeminiProvider()
        if code == "openai":
            return OpenAITextProvider()
        if code == "openrouter":
            return OpenRouterTextProvider()
        raise ValueError(f"Unbekannter Provider: {code}")

    def _create_scorer(self, code: str):
        if code == "gemini":
            return GeminiScoringProvider()
        if code == "openai":
            return OpenAIScoringProvider()
        if code == "openrouter":
            return OpenRouterScoringProvider()
        raise ValueError(f"Unbekannter Scoring-Provider: {code}")

    def _start_generation(self) -> None:
        count = self.spin_count.value()
        keyword = self.edit_keyword.text().strip()
        prompt = self.edit_prompt.toPlainText().strip()
        out_dir = Path(self.edit_outdir.text().strip())

        min_score = self.combo_min_score.currentData()
        max_revs = self.combo_max_revisions.currentData()

        settings = self._settings
        gen_provider = self._create_text_provider(settings.get_generator_provider())
        gen_model = settings.get_generator_model()

        if settings.get_revisor_use_separate():
            rev_provider = self._create_text_provider(settings.get_revisor_provider())
            rev_model = settings.get_revisor_model()
        else:
            rev_provider = gen_provider
            rev_model = gen_model

        scorer = self._create_scorer(settings.get_scorer_provider())
        scorer_model = settings.get_scorer_model()

        tasks = [Task(index=i + 1, keyword=keyword, prompt=prompt) for i in range(count)]

        self.btn_generate.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.progress.setRange(0, count)
        self.progress.setValue(0)

        self.runner = GenerationRunner(out_dir=out_dir, max_parallel=settings.get_max_parallel())
        self.runner.progress.connect(lambda cur, total: self.progress.setValue(cur))
        self.runner.message.connect(self._append_log)
        self.runner.error.connect(lambda msg: QMessageBox.critical(self, "Fehler", msg))
        self.runner.finished.connect(self._on_finished)
        self.request_cancel.connect(self.runner.cancel)

        self.runner.run(
            tasks=tasks,
            generator=gen_provider,
            scorer=scorer,
            reviser=rev_provider,
            min_score=min_score,
            max_revisions=max_revs,
            generator_model=gen_model,
            scorer_model=scorer_model,
            reviser_model=rev_model,
        )

    def _on_finished(self) -> None:
        self._append_log("Fertig.")
        self.btn_generate.setEnabled(True)
        self.btn_cancel.setEnabled(False)


