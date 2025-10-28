from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QTabWidget,
    QWidget,
    QFormLayout,
    QComboBox,
    QLineEdit,
    QSpinBox,
    QCheckBox,
    QDialogButtonBox,
)

from app.config import AppSettings
from app.services.model_loader import ModelListLoader


PROVIDERS = [
    ("gemini", "Google Gemini"),
    ("openai", "OpenAI"),
    ("openrouter", "OpenRouter"),
]


class SettingsDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Einstellungen")
        self._settings = AppSettings()
        self._models: dict[str, list[str]] = {"openai": [], "gemini": [], "openrouter": []}

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

        self._init_tab_generator()
        self._init_tab_scorer()
        self._init_tab_revisor()
        self._init_tab_general()

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        # Async Modelle laden
        self._loader = ModelListLoader()
        self._loader.loaded.connect(self._on_models_loaded)
        self._loader.start()

    def _init_tab_generator(self) -> None:
        tab = QWidget(self)
        form = QFormLayout(tab)

        self.cb_gen_provider = QComboBox(tab)
        for code, label in PROVIDERS:
            self.cb_gen_provider.addItem(label, code)
        self.cb_gen_provider.setCurrentIndex(self.cb_gen_provider.findData(self._settings.get_generator_provider()))

        self.cb_gen_model = QComboBox(tab)
        self.cb_gen_model.setEditable(True)
        self.cb_gen_model.setInsertPolicy(QComboBox.NoInsert)
        self.cb_gen_model.setEditText(self._settings.get_generator_model())

        self.sb_gen_timeout = QSpinBox(tab)
        self.sb_gen_timeout.setRange(5, 300)
        self.sb_gen_timeout.setValue(self._settings.get_generator_timeout())

        form.addRow("Provider", self.cb_gen_provider)
        form.addRow("Modell", self.cb_gen_model)
        form.addRow("Timeout (s)", self.sb_gen_timeout)

        self.tabs.addTab(tab, "Generator")

    def _init_tab_scorer(self) -> None:
        tab = QWidget(self)
        form = QFormLayout(tab)

        self.cb_scorer_provider = QComboBox(tab)
        for code, label in PROVIDERS:
            self.cb_scorer_provider.addItem(label, code)
        self.cb_scorer_provider.setCurrentIndex(self.cb_scorer_provider.findData(self._settings.get_scorer_provider()))

        self.cb_scorer_model = QComboBox(tab)
        self.cb_scorer_model.setEditable(True)
        self.cb_scorer_model.setInsertPolicy(QComboBox.NoInsert)
        self.cb_scorer_model.setEditText(self._settings.get_scorer_model())

        self.sb_scorer_timeout = QSpinBox(tab)
        self.sb_scorer_timeout.setRange(5, 180)
        self.sb_scorer_timeout.setValue(self._settings.get_scorer_timeout())

        form.addRow("Provider", self.cb_scorer_provider)
        form.addRow("Modell", self.cb_scorer_model)
        form.addRow("Timeout (s)", self.sb_scorer_timeout)

        self.tabs.addTab(tab, "Bewertung")

    def _init_tab_revisor(self) -> None:
        tab = QWidget(self)
        form = QFormLayout(tab)

        self.cb_rev_use_sep = QCheckBox("Separaten Überarbeitungs-Provider verwenden", tab)
        self.cb_rev_use_sep.setChecked(self._settings.get_revisor_use_separate())

        self.cb_rev_provider = QComboBox(tab)
        for code, label in PROVIDERS:
            self.cb_rev_provider.addItem(label, code)
        self.cb_rev_provider.setCurrentIndex(self.cb_rev_provider.findData(self._settings.get_revisor_provider()))
        self.cb_rev_provider.setEnabled(self.cb_rev_use_sep.isChecked())
        self.cb_rev_use_sep.toggled.connect(self.cb_rev_provider.setEnabled)

        self.cb_rev_model = QComboBox(tab)
        self.cb_rev_model.setEditable(True)
        self.cb_rev_model.setInsertPolicy(QComboBox.NoInsert)
        self.cb_rev_model.setEditText(self._settings.get_revisor_model())
        self.cb_rev_model.setEnabled(self.cb_rev_use_sep.isChecked())
        self.cb_rev_use_sep.toggled.connect(self.cb_rev_model.setEnabled)

        self.sb_rev_timeout = QSpinBox(tab)
        self.sb_rev_timeout.setRange(5, 300)
        self.sb_rev_timeout.setValue(self._settings.get_revisor_timeout())
        self.sb_rev_timeout.setEnabled(self.cb_rev_use_sep.isChecked())
        self.cb_rev_use_sep.toggled.connect(self.sb_rev_timeout.setEnabled)

        form.addRow("Separat?", self.cb_rev_use_sep)
        form.addRow("Provider", self.cb_rev_provider)
        form.addRow("Modell", self.cb_rev_model)
        form.addRow("Timeout (s)", self.sb_rev_timeout)

        self.tabs.addTab(tab, "Überarbeitung")

    def _init_tab_general(self) -> None:
        tab = QWidget(self)
        form = QFormLayout(tab)

        self.cb_default_min_score = QComboBox(tab)
        for i in range(0, 11):
            self.cb_default_min_score.addItem(str(i), i)
        self.cb_default_min_score.setCurrentIndex(self._settings.get_default_min_score())

        self.cb_default_max_revs = QComboBox(tab)
        for i in range(0, 4):
            self.cb_default_max_revs.addItem(str(i), i)
        self.cb_default_max_revs.setCurrentIndex(self._settings.get_default_max_revisions())

        self.sb_max_parallel = QSpinBox(tab)
        self.sb_max_parallel.setRange(1, 10)
        self.sb_max_parallel.setValue(self._settings.get_max_parallel())

        form.addRow("Standard Mindest-Score", self.cb_default_min_score)
        form.addRow("Standard Max. Überarb.", self.cb_default_max_revs)
        form.addRow("Parallelität", self.sb_max_parallel)

        self.tabs.addTab(tab, "Allgemein")

    def _on_save(self) -> None:
        # Generator
        self._settings.set_generator_provider(self.cb_gen_provider.currentData())
        self._settings.set_generator_model(self.cb_gen_model.currentText().strip())
        self._settings.set_generator_timeout(self.sb_gen_timeout.value())
        # Scorer
        self._settings.set_scorer_provider(self.cb_scorer_provider.currentData())
        self._settings.set_scorer_model(self.cb_scorer_model.currentText().strip())
        self._settings.set_scorer_timeout(self.sb_scorer_timeout.value())
        # Revisor
        self._settings.set_revisor_use_separate(self.cb_rev_use_sep.isChecked())
        self._settings.set_revisor_provider(self.cb_rev_provider.currentData())
        self._settings.set_revisor_model(self.cb_rev_model.currentText().strip())
        self._settings.set_revisor_timeout(self.sb_rev_timeout.value())
        # Allgemein
        self._settings.set_default_min_score(self.cb_default_min_score.currentData())
        self._settings.set_default_max_revisions(self.cb_default_max_revs.currentData())
        self._settings.set_max_parallel(self.sb_max_parallel.value())

        self.accept()

    def _on_models_loaded(self, provider: str, models: list[str]) -> None:
        self._models[provider] = models
        # Befülle passende Combos, wenn Provider aktuell ausgewählt ist
        def load_into(combo: QComboBox, current: str) -> None:
            combo.blockSignals(True)
            existing = set(combo.itemText(i) for i in range(combo.count()))
            for m in models:
                if m not in existing:
                    combo.addItem(m)
            # Behalte bestehenden Text
            combo.setEditText(current)
            combo.blockSignals(False)

        # Generator
        if self.cb_gen_provider.currentData() == provider:
            load_into(self.cb_gen_model, self._settings.get_generator_model())
        # Scorer
        if self.cb_scorer_provider.currentData() == provider:
            load_into(self.cb_scorer_model, self._settings.get_scorer_model())
        # Revisor
        if self.cb_rev_provider.currentData() == provider:
            load_into(self.cb_rev_model, self._settings.get_revisor_model())


