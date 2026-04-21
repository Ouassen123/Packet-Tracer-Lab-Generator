from __future__ import annotations

import json
from pathlib import Path

from .services import LabCompilerService
from .prompt_parser import parse_prompt
from .workers import ExportWorker, PreviewWorker


def _qt():
    try:
        from PyQt6.QtCore import QThread, Qt
        from PyQt6.QtGui import QDesktopServices
        from PyQt6.QtCore import QUrl
        from PyQt6.QtWidgets import (
            QAbstractItemView,
            QApplication,
            QCheckBox,
            QComboBox,
            QFileDialog,
            QFormLayout,
            QGridLayout,
            QGroupBox,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QPushButton,
            QProgressBar,
            QSplitter,
            QSpinBox,
            QTabWidget,
            QTableWidget,
            QTableWidgetItem,
            QTextEdit,
            QTreeWidget,
            QTreeWidgetItem,
            QVBoxLayout,
            QWidget,
        )
    except Exception:
        try:
            from PyQt5.QtCore import QThread, QUrl, Qt
            from PyQt5.QtGui import QDesktopServices
            from PyQt5.QtWidgets import (
                QAbstractItemView,
                QApplication,
                QCheckBox,
                QComboBox,
                QFileDialog,
                QFormLayout,
                QGridLayout,
                QGroupBox,
                QHBoxLayout,
                QLabel,
                QLineEdit,
                QMainWindow,
                QPushButton,
                QProgressBar,
                QSplitter,
                QSpinBox,
                QTabWidget,
                QTableWidget,
                QTableWidgetItem,
                QTextEdit,
                QTreeWidget,
                QTreeWidgetItem,
                QVBoxLayout,
                QWidget,
            )
        except Exception as e:
            raise RuntimeError(
                "PyQt is not installed. Install PyQt6 (recommended) or PyQt5 to use the desktop UI."
            ) from e

    return (
        QThread,
        Qt,
        QApplication,
        QDesktopServices,
        QUrl,
        QAbstractItemView,
        QCheckBox,
        QComboBox,
        QFileDialog,
        QFormLayout,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QPushButton,
        QProgressBar,
        QSplitter,
        QSpinBox,
        QTabWidget,
        QTableWidget,
        QTableWidgetItem,
        QTextEdit,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )


(
    QThread,
    Qt,
    QApplication,
    QDesktopServices,
    QUrl,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QProgressBar,
    QSplitter,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
) = _qt()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Packet Tracer Lab Generator")

        if hasattr(Qt, "ItemDataRole"):
            self._user_role = int(Qt.ItemDataRole.UserRole)
        else:
            self._user_role = int(Qt.UserRole)

        self._service = LabCompilerService()
        self._thread: QThread | None = None

        self._family = QComboBox()
        self._family.addItems(["small_office", "hq_branch_wan"])

        self._seed = QSpinBox()
        self._seed.setRange(0, 2_000_000_000)
        self._seed.setValue(7)

        self._vlan_count = QSpinBox()
        self._vlan_count.setRange(1, 9)
        self._vlan_count.setValue(2)

        self._pcs_per_vlan = QSpinBox()
        self._pcs_per_vlan.setRange(0, 23)
        self._pcs_per_vlan.setValue(4)

        self._branches = QSpinBox()
        self._branches.setRange(1, 5)
        self._branches.setValue(2)

        self._cable_access = QComboBox()
        self._cable_trunk = QComboBox()
        self._cable_wan = QComboBox()
        for cb in (self._cable_access, self._cable_trunk, self._cable_wan):
            cb.addItems(["straight-through", "crossover", "fiber", "serial"])
        self._cable_access.setCurrentText("straight-through")
        self._cable_trunk.setCurrentText("straight-through")
        self._cable_wan.setCurrentText("straight-through")

        self._btn_preset_typical = QPushButton("Preset: Typical PT")
        self._btn_preset_wan_serial = QPushButton("Preset: WAN serial")

        self._lab_preset = QComboBox()
        self._lab_preset.addItems(
            [
                "(none)",
                "Small Office (Beginner)",
                "HQ + 1 Branch (Beginner WAN)",
            ]
        )
        self._btn_apply_lab_preset = QPushButton("Apply")

        self._out_dir = QLineEdit()
        self._out_dir.setText(str(Path.cwd() / "out" / "bundle-ui"))

        self._overwrite = QCheckBox("Overwrite output folder")
        self._overwrite.setChecked(True)

        self._btn_browse = QPushButton("Browse")
        self._btn_preview = QPushButton("Preview")
        self._btn_export = QPushButton("Export Bundle")
        self._btn_open_folder = QPushButton("Open Bundle Folder")
        self._btn_open_folder.setEnabled(False)
        self._btn_open_diagram = QPushButton("Open diagram.svg")
        self._btn_open_diagram.setEnabled(False)
        self._btn_open_start_here = QPushButton("Open START-HERE.txt")
        self._btn_open_start_here.setEnabled(False)
        self._btn_open_troubleshooting = QPushButton("Open TROUBLESHOOTING.txt")
        self._btn_open_troubleshooting.setEnabled(False)

        self._status = QLabel("")
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setVisible(False)

        self._spec_view = QTextEdit()
        self._spec_view.setReadOnly(True)

        self._prompt_input = QTextEdit()
        self._prompt_parsed = QTextEdit()
        self._prompt_parsed.setReadOnly(True)
        self._btn_apply_prompt = QPushButton("Apply prompt")

        prompt_tab = QWidget()
        prompt_layout = QVBoxLayout()
        prompt_layout.addWidget(QLabel("Prompt"))
        prompt_layout.addWidget(self._prompt_input)
        prompt_layout.addWidget(self._btn_apply_prompt)
        prompt_layout.addWidget(QLabel("Parsed"))
        prompt_layout.addWidget(self._prompt_parsed)
        prompt_tab.setLayout(prompt_layout)

        self._summary = QTextEdit()
        self._summary.setReadOnly(True)

        self._errors = QTextEdit()
        self._errors.setReadOnly(True)

        self._validation_tree = QTreeWidget()
        self._validation_tree.setHeaderHidden(True)
        self._validation_details = QTextEdit()
        self._validation_details.setReadOnly(True)
        self._btn_copy_commands = QPushButton("Copy commands")
        self._btn_copy_commands.setEnabled(False)
        self._btn_open_expected = QPushButton("Open expected output")
        self._btn_open_expected.setEnabled(False)
        self._btn_open_ping_matrix = QPushButton("Open ping-matrix.csv")
        self._btn_open_ping_matrix.setEnabled(False)

        validation_right = QWidget()
        validation_right_layout = QVBoxLayout()
        validation_right_layout.addWidget(self._validation_details)
        validation_btn_row = QHBoxLayout()
        validation_btn_row.addWidget(self._btn_copy_commands)
        validation_btn_row.addWidget(self._btn_open_expected)
        validation_btn_row.addWidget(self._btn_open_ping_matrix)
        validation_right_layout.addLayout(validation_btn_row)
        validation_right.setLayout(validation_right_layout)

        self._validation_splitter = QSplitter()
        self._validation_splitter.addWidget(self._validation_tree)
        self._validation_splitter.addWidget(validation_right)
        self._validation_splitter.setStretchFactor(0, 1)
        self._validation_splitter.setStretchFactor(1, 2)

        self._manifest_table = QTableWidget(0, 3)
        self._manifest_table.setHorizontalHeaderLabels(["Path", "Bytes", "SHA256"])
        self._manifest_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._manifest_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self._tabs = QTabWidget()
        self._tabs.addTab(prompt_tab, "Prompt")
        self._tabs.addTab(self._spec_view, "Spec")
        self._tabs.addTab(self._summary, "Summary")
        self._tabs.addTab(self._manifest_table, "Manifest")
        self._tabs.addTab(self._validation_splitter, "Validation")
        self._tabs.addTab(self._errors, "Errors")

        form = QFormLayout()
        form.addRow("Family", self._family)

        preset_lab_row = QHBoxLayout()
        preset_lab_row.addWidget(self._lab_preset)
        preset_lab_row.addWidget(self._btn_apply_lab_preset)
        form.addRow("Lab preset", preset_lab_row)

        form.addRow("Seed", self._seed)
        form.addRow("# VLANs", self._vlan_count)
        form.addRow("PCs per VLAN", self._pcs_per_vlan)
        form.addRow("Branches", self._branches)
        form.addRow("Cable (Access)", self._cable_access)
        form.addRow("Cable (Trunk)", self._cable_trunk)
        form.addRow("Cable (WAN)", self._cable_wan)

        preset_row = QHBoxLayout()
        preset_row.addWidget(self._btn_preset_typical)
        preset_row.addWidget(self._btn_preset_wan_serial)
        form.addRow("Cable presets", preset_row)

        out_row = QHBoxLayout()
        out_row.addWidget(self._out_dir)
        out_row.addWidget(self._btn_browse)

        left = QGroupBox("Inputs")
        left_layout = QVBoxLayout()
        left_layout.addLayout(form)
        left_layout.addWidget(QLabel("Output folder"))
        left_layout.addLayout(out_row)
        left_layout.addWidget(self._overwrite)

        btn_row = QHBoxLayout()
        btn_row.addWidget(self._btn_preview)
        btn_row.addWidget(self._btn_export)
        left_layout.addLayout(btn_row)

        left_layout.addWidget(self._btn_open_folder)
        left_layout.addWidget(self._btn_open_diagram)
        left_layout.addWidget(self._btn_open_start_here)
        left_layout.addWidget(self._btn_open_troubleshooting)
        left_layout.addWidget(self._status)
        left_layout.addWidget(self._progress)
        left.setLayout(left_layout)

        root = QWidget()
        grid = QGridLayout()
        grid.addWidget(left, 0, 0)
        grid.addWidget(self._tabs, 0, 1)
        grid.setColumnStretch(1, 1)
        root.setLayout(grid)
        self.setCentralWidget(root)

        self._btn_browse.clicked.connect(self._on_browse)
        self._btn_preview.clicked.connect(self._on_preview)
        self._btn_export.clicked.connect(self._on_export)
        self._btn_open_folder.clicked.connect(self._on_open_folder)
        self._btn_open_diagram.clicked.connect(self._on_open_diagram)
        self._btn_open_start_here.clicked.connect(self._on_open_start_here)
        self._btn_open_troubleshooting.clicked.connect(self._on_open_troubleshooting)
        self._btn_preset_typical.clicked.connect(self._on_preset_typical)
        self._btn_preset_wan_serial.clicked.connect(self._on_preset_wan_serial)
        self._btn_apply_lab_preset.clicked.connect(self._on_apply_lab_preset)
        self._btn_apply_prompt.clicked.connect(self._on_apply_prompt)
        self._validation_tree.currentItemChanged.connect(self._on_validation_item_changed)
        self._btn_copy_commands.clicked.connect(self._on_copy_commands)
        self._btn_open_expected.clicked.connect(self._on_open_expected)
        self._btn_open_ping_matrix.clicked.connect(self._on_open_ping_matrix)
        self._family.currentTextChanged.connect(self._sync_family_controls)
        self._sync_family_controls()

        self._bundle_path: Path | None = None
        self._last_spec: dict | None = None
        self._worker = None
        self._selected_validation_item: dict | None = None

    def _on_apply_prompt(self) -> None:
        p = self._prompt_input.toPlainText()
        parsed = parse_prompt(p)
        self._prompt_parsed.setPlainText(json.dumps(parsed, indent=2, sort_keys=True))

        family = parsed.get("family")
        if isinstance(family, str) and family in ["small_office", "hq_branch_wan"]:
            self._family.setCurrentText(family)

        seed = parsed.get("seed")
        if isinstance(seed, int):
            self._seed.setValue(seed)

        vlan_count = parsed.get("vlan_count")
        if isinstance(vlan_count, int):
            self._vlan_count.setValue(vlan_count)

        pcs_per_vlan = parsed.get("pcs_per_vlan")
        if isinstance(pcs_per_vlan, int):
            self._pcs_per_vlan.setValue(pcs_per_vlan)

        branches = parsed.get("branches")
        if isinstance(branches, int):
            self._branches.setValue(branches)

    def _on_apply_lab_preset(self) -> None:
        preset = str(self._lab_preset.currentText())
        if preset == "Small Office (Beginner)":
            self._family.setCurrentText("small_office")
            self._sync_family_controls()
            self._seed.setValue(7)
            self._vlan_count.setValue(2)
            self._pcs_per_vlan.setValue(4)
            self._on_preset_typical()
            self._status.setText("Preset applied: Small Office (Beginner)")
            return

        if preset == "HQ + 1 Branch (Beginner WAN)":
            self._family.setCurrentText("hq_branch_wan")
            self._sync_family_controls()
            self._seed.setValue(7)
            self._branches.setValue(1)
            self._vlan_count.setValue(2)
            self._pcs_per_vlan.setValue(4)
            self._on_preset_typical()
            self._status.setText("Preset applied: HQ + 1 Branch (Beginner WAN)")
            return

    def _on_preset_typical(self) -> None:
        self._cable_access.setCurrentText("straight-through")
        self._cable_trunk.setCurrentText("straight-through")
        self._cable_wan.setCurrentText("straight-through")

    def _on_preset_wan_serial(self) -> None:
        self._cable_access.setCurrentText("straight-through")
        self._cable_trunk.setCurrentText("straight-through")
        if self._family.currentText() == "hq_branch_wan":
            self._cable_wan.setCurrentText("serial")

    def _sync_family_controls(self) -> None:
        family = self._family.currentText()
        self._branches.setEnabled(family == "hq_branch_wan")
        self._cable_wan.setEnabled(family == "hq_branch_wan")

    def _on_browse(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Select output folder")
        if d:
            self._out_dir.setText(d)

    def _build_spec(self) -> dict:
        family = self._family.currentText()
        seed = int(self._seed.value())
        vlan_count = int(self._vlan_count.value())
        pcs_per_vlan = int(self._pcs_per_vlan.value())
        branches = int(self._branches.value())

        # Cisco 2960 Fa0/1 reserved for trunk, so v0 supports max 23 access ports per site.
        if vlan_count * pcs_per_vlan > 23:
            raise ValueError("Too many PCs for one site (vlan_count * pcs_per_vlan must be <= 23)")

        spec = self._service.build_spec(
            family=family,
            seed=seed,
            vlan_count=vlan_count,
            pcs_per_vlan=pcs_per_vlan,
            branches=branches,
        )

        spec["cables"] = {
            "access": str(self._cable_access.currentText()),
            "trunk": str(self._cable_trunk.currentText()),
            "wan": str(self._cable_wan.currentText()),
        }
        return spec

    def _set_busy(self, busy: bool, msg: str = "") -> None:
        self._btn_preview.setEnabled(not busy)
        self._btn_export.setEnabled(not busy)
        self._btn_browse.setEnabled(not busy)
        self._progress.setVisible(busy)
        self._status.setText(msg)

    def _start_thread(self, worker) -> None:
        self._thread = QThread()
        self._worker = worker
        worker.moveToThread(self._thread)
        self._thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.success.connect(self._on_success)
        worker.failure.connect(self._on_failure)
        worker.success.connect(self._thread.quit)
        worker.failure.connect(self._thread.quit)
        self._thread.finished.connect(worker.deleteLater)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_thread_finished(self) -> None:
        self._worker = None
        self._thread = None

    def _on_preview(self) -> None:
        self._errors.clear()
        self._tabs.setCurrentWidget(self._spec_view)
        try:
            spec = self._build_spec()
        except Exception as e:
            self._on_failure(e)
            return

        self._last_spec = spec
        self._spec_view.setPlainText(json.dumps(spec, indent=2, sort_keys=True))
        worker = PreviewWorker(self._service, spec)
        self._set_busy(True, "Preview running...")
        self._start_thread(worker)

    def _on_export(self) -> None:
        self._errors.clear()
        try:
            spec = self._build_spec()
        except Exception as e:
            self._on_failure(e)
            return

        self._last_spec = spec
        self._spec_view.setPlainText(json.dumps(spec, indent=2, sort_keys=True))
        out_dir = Path(self._out_dir.text()).expanduser().resolve()
        overwrite = bool(self._overwrite.isChecked())
        worker = ExportWorker(self._service, spec, out_dir, overwrite)
        self._set_busy(True, "Export running...")
        self._start_thread(worker)

    def _on_open_folder(self) -> None:
        if not self._bundle_path:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._bundle_path)))

    def _on_open_diagram(self) -> None:
        if not self._bundle_path:
            return
        p = self._bundle_path / "topology" / "diagram.svg"
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _load_validation(self) -> None:
        self._validation_tree.clear()
        self._validation_details.clear()
        self._btn_copy_commands.setEnabled(False)
        self._btn_open_expected.setEnabled(False)
        self._btn_open_ping_matrix.setEnabled(bool(self._bundle_path and (self._bundle_path / "validation" / "ping-matrix.csv").exists()))
        self._selected_validation_item = None

        if not self._bundle_path:
            return

        checklist_path = self._bundle_path / "validation" / "checklist.json"
        if not checklist_path.exists():
            return

        checklist = json.loads(checklist_path.read_text(encoding="utf-8"))
        for section in checklist.get("sections", []):
            sec_title = str(section.get("title", section.get("id", "Section")))
            sec_item = QTreeWidgetItem([sec_title])
            self._validation_tree.addTopLevelItem(sec_item)

            for item in section.get("items", []):
                title = str(item.get("title", item.get("id", "Item")))
                child = QTreeWidgetItem([title])
                child.setData(0, self._user_role, item)
                sec_item.addChild(child)

        self._validation_tree.expandAll()

    def _on_validation_item_changed(self, current, previous) -> None:
        self._selected_validation_item = None
        self._btn_copy_commands.setEnabled(False)
        self._btn_open_expected.setEnabled(False)
        self._validation_details.clear()

        if not current:
            return

        item = current.data(0, self._user_role)
        if not isinstance(item, dict):
            return

        self._selected_validation_item = item

        where = item.get("where_to_run", {}) or {}
        commands = item.get("commands", []) or []
        expected_files = item.get("expected_output_files", []) or []
        common_failures = item.get("common_failures", []) or []
        next_steps = item.get("next_steps", []) or []

        detail = {
            "title": item.get("title"),
            "why_it_matters": item.get("why_it_matters"),
            "where_to_run": where,
            "commands": commands,
            "expected_output_files": expected_files,
            "common_failures": common_failures,
            "next_steps": next_steps,
        }
        self._validation_details.setPlainText(json.dumps(detail, indent=2, sort_keys=True))

        self._btn_copy_commands.setEnabled(bool(commands))
        self._btn_open_expected.setEnabled(bool(expected_files) and bool(self._bundle_path))

    def _on_copy_commands(self) -> None:
        if not self._selected_validation_item:
            return
        commands = self._selected_validation_item.get("commands", []) or []
        if not commands:
            return
        QApplication.clipboard().setText("\n".join(str(c) for c in commands))

    def _on_open_expected(self) -> None:
        if not self._bundle_path or not self._selected_validation_item:
            return
        expected_files = self._selected_validation_item.get("expected_output_files", []) or []
        if not expected_files:
            return

        first = Path(str(expected_files[0]))
        p = self._bundle_path / first
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
            return

        folder = self._bundle_path / "validation" / "expected-outputs"
        if folder.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _on_open_ping_matrix(self) -> None:
        if not self._bundle_path:
            return
        p = self._bundle_path / "validation" / "ping-matrix.csv"
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _on_open_start_here(self) -> None:
        if not self._bundle_path:
            return
        p = self._bundle_path / "docs" / "START-HERE.txt"
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _on_open_troubleshooting(self) -> None:
        if not self._bundle_path:
            return
        p = self._bundle_path / "docs" / "TROUBLESHOOTING.txt"
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _on_progress(self, msg: str) -> None:
        self._status.setText(msg)

    def _on_success(self, payload) -> None:
        self._set_busy(False, "Done")

        if hasattr(payload, "summary_text"):
            self._summary.setPlainText(payload.summary_text)
            self._tabs.setCurrentWidget(self._summary)
            return

        if hasattr(payload, "manifest"):
            self._bundle_path = Path(getattr(payload, "bundle_path"))
            self._btn_open_folder.setEnabled(True)
            self._btn_open_diagram.setEnabled(True)
            self._btn_open_start_here.setEnabled(True)
            self._btn_open_troubleshooting.setEnabled(True)
            self._summary.setPlainText(json.dumps({"bundle_path": str(self._bundle_path)}, indent=2))
            self._render_manifest(getattr(payload, "manifest"))
            self._load_validation()
            self._tabs.setCurrentWidget(self._manifest_table)

    def _on_failure(self, err: object) -> None:
        self._set_busy(False, "Failed")
        self._btn_open_folder.setEnabled(False)
        self._btn_open_diagram.setEnabled(False)
        self._btn_open_start_here.setEnabled(False)
        self._btn_open_troubleshooting.setEnabled(False)
        self._bundle_path = None
        self._load_validation()

        if hasattr(err, "report"):
            report = getattr(err, "report")
            self._errors.setPlainText(json.dumps(report, indent=2, sort_keys=True))
            self._tabs.setCurrentWidget(self._errors)
            return

        self._errors.setPlainText(str(err))
        self._tabs.setCurrentWidget(self._errors)

    def closeEvent(self, event) -> None:
        try:
            if self._thread and self._thread.isRunning():
                self._thread.quit()
                self._thread.wait(2000)
        finally:
            super().closeEvent(event)

    def _render_manifest(self, manifest: dict) -> None:
        files = manifest.get("files", [])
        self._manifest_table.setRowCount(len(files))
        for row, item in enumerate(files):
            path = str(item.get("path", ""))
            b = str(item.get("bytes", ""))
            h = str(item.get("sha256", ""))
            self._manifest_table.setItem(row, 0, QTableWidgetItem(path))
            self._manifest_table.setItem(row, 1, QTableWidgetItem(b))
            self._manifest_table.setItem(row, 2, QTableWidgetItem(h))
        self._manifest_table.resizeColumnsToContents()
