from PyQt6.QtCore import QRect, Qt, QEvent, QSize
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QWidget, QMessageBox
from settings import DrawSettings
from storage import FigureStorage
import factory

class Canvas(QWidget):
    def __init__(self, settings: DrawSettings, storage: FigureStorage, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: white;")
        # обязательно, чтобы stylesheet фон отрисовывался
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.settings = settings
        self.storage = storage
        self._last_mouse_pos = None
        self.storage.canvas_updated.connect(self.update)

    # Клавиатура
    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.storage.delete_selected()
            event.accept(); return
        if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.storage.adjust_size_selected(1)
            event.accept(); return
        if key in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
            self.storage.adjust_size_selected(-1)
            event.accept(); return
        if key == Qt.Key.Key_Escape:
            self.storage.deselect_all()
            event.accept(); return
        super().keyPressEvent(event)

    # Мышь
    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        if event.buttons() & Qt.MouseButton.LeftButton:
            if self._last_mouse_pos is None:
                self._last_mouse_pos = pos
            dx = pos.x() - self._last_mouse_pos.x()
            dy = pos.y() - self._last_mouse_pos.y()
            self._last_mouse_pos = pos

            moved = False
            for fig in self.storage.get_all():
                if fig.selected:
                    bounds = QRect(0, 0, self.width(), self.height())
                    fig.change_position(dx, dy, bounds)
                    moved = True
            if moved:
                self.update()
                return
        else:
            self._last_mouse_pos = None
            if any(fig.hit_test(pos.x(), pos.y()) for fig in self.storage.get_all()):
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position().toPoint()
        self._last_mouse_pos = pos
        self.setFocus(Qt.FocusReason.MouseFocusReason)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_mouse_pos = None

        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position().toPoint()
        self._last_mouse_pos = pos
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        mods = event.modifiers()

        # выбор
        for fig in reversed(self.storage.get_all()):
            if fig.hit_test(pos.x(), pos.y()):
                if mods & Qt.KeyboardModifier.ControlModifier:
                    fig.selected = not fig.selected
                else:
                    only_this = fig.selected and all((f is fig) or (not f.selected)
                                                     for f in self.storage.get_all())
                    if not only_this:
                        self.storage.deselect_all()
                        fig.selected = True
                self.update()
                return

        if not (mods & Qt.KeyboardModifier.ControlModifier):
            self.storage.deselect_all()

        # создание
        tool_name = self.settings.tool
        if tool_name:
            try:
                figure = factory.create(tool_name, pos.x(), pos.y(), ess=self.settings.ess)
            except ValueError:
                QMessageBox.information(self, "info", f"Unknown tool: {tool_name}")
                return
            except TypeError:
                # если инструмент не требует координат (например Hand) — игнорируем создание
                return
            self.storage.add(figure)

    # Отрисовка
    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        print(f'{__name__} - paintEvent: всего фигур: {len(self.storage.get_all())}')
        for fig in self.storage.get_all():
            fig.draw(painter)
        painter.end()

    # ресайз: запрет уменьшения, если не помещаются
    def resizeEvent(self, event):
        new_size: QSize = event.size()
        w, h = new_size.width(), new_size.height()
        fits = True
        for fig in self.storage.get_all():
            if getattr(fig, "finished", True) is False:
                continue
            if not fig.is_fit_in_bounds(QRect(fig.bounds()), QRect(0, 0, w, h)):
                fits = False
                break
        if not fits:
            # откатываем размер
            self.resize(event.oldSize())
            QMessageBox.information(self, "Размер", "Нельзя уменьшить окно: фигуры не помещаются.")
            return
        self.settings.csize = new_size
        super().resizeEvent(event)
