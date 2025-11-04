from PyQt6 import uic
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *
from settings import DrawSettings
from storage import FigureStorage
from canvas_widget import Canvas
import factory
from PyQt6.QtWidgets import QFileDialog, QMessageBox

class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("main.ui", self)
        self.setWindowTitle("Paint")

        self.settings = DrawSettings()
        self.storage = FigureStorage(self.settings)

        # settings -> UI
        self.settings.penColorChanged.connect(
            lambda c: self.outlinecolor.setStyleSheet(f"background-color: {c.name()}"))
        self.settings.brushColorChanged.connect(
            lambda c: self.innercolor.setStyleSheet(f"background-color: {c.name()}"))
        self.settings.penWidthChanged.connect(self.pen_width.setValue)
        self.settings.toolChanged.connect(lambda name: getattr(self, name).setChecked(True)
                                          if hasattr(self, name) and name else None)
        self.settings.radiusChanged.connect(self.spinBox_radius.setValue)
        self.settings.broadcast()

        # UI -> settings
        self.pen_width.valueChanged.connect(lambda v: setattr(self.settings, "pen_width", v))
        self.pushButton_outlinecolor.clicked.connect(
            lambda: setattr(self.settings, "pen_color",
                            QColorDialog.getColor(self.settings.pen_color, self)))
        self.pushButton_innercolor.clicked.connect(
            lambda: setattr(self.settings, "brush_color",
                            QColorDialog.getColor(self.settings.brush_color, self)))
        self.spinBox_radius.valueChanged.connect(lambda v: setattr(self.settings, "radius", v))
        self.Group_pushButton.clicked.connect(
            lambda btn: self.storage.create_group(self.settings))
        self.UnGroup_pushButton.clicked.connect(
            lambda btn: self.storage.destroy_group())
        for name in factory.list_tools():
            btn = getattr(self, name, None)
            if btn:
                btn.clicked.connect(lambda checked, n=name: setattr(self.settings, "tool", n))
        save_action = getattr(self, "actionSave", None)
        load_action = getattr(self, "actionLoad", None)
        if save_action:
            save_action.triggered.connect(self._on_save)
        if load_action:
            load_action.triggered.connect(self._on_load)
        

        # ---- Подменяем placeholder на Canvas (учёт QGridLayout) ----
        placeholder = getattr(self, "canvas", None)
        self.canvas = Canvas(self.settings, self.storage, parent=self.centralwidget)

        if placeholder is not None and placeholder is not self.canvas:
            lay = placeholder.parentWidget().layout() if placeholder.parentWidget() else None
            if lay:
                idx = lay.indexOf(placeholder)

                # взять позицию, убрать старый, вставить новый в те же координаты
                r, c, rs, cs = lay.getItemPosition(idx)
                lay.removeWidget(placeholder)
                placeholder.setParent(None)
                lay.addWidget(self.canvas, r, c, rs, cs)


        self.show()

    
    # --- добавлено: диалоги сохранения/загрузки ---
    def _on_save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить", filter="JSON Files (*.json);;All Files (*)")
        if not path:
            return
        try:
            factory.save(self.storage.get_all(), path)
            QMessageBox.information(self, "Сохранено", f"Фигуры сохранены в {path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить: {e}")

    def _on_load(self):
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить", filter="JSON Files (*.json);;All Files (*)")
        if not path:
            return
        try:
            figs = factory.load(path)
            self.storage.clear_all()
            for f in figs:
                self.storage.add(f)
            QMessageBox.information(self, "Загружено", f"Фигуры загружены из {path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить: {e}")
