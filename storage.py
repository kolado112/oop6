from __future__ import annotations
from PyQt6.QtCore import QObject, pyqtSignal
from settings import DrawSettings, DrawEssentials
from figures import FigureGroup, Hand

class FigureStorage(QObject):
    canvas_updated = pyqtSignal()

    def __init__(self, settings: DrawSettings | None = None):
        super().__init__()
        self.__figures = []
        self.settings = settings if isinstance(settings, DrawSettings) else DrawSettings()
        self.settings.penWidthChanged.connect(self._on_pen_width_changed)
        self.settings.brushColorChanged.connect(self._on_brush_color_changed)
        self.settings.penColorChanged.connect(self._on_pen_color_changed)
        self.settings.radiusChanged.connect(self._on_radius_changed)

    def _on_pen_width_changed(self, w: int):
        for f in self.get_selected():
            f.ess.pen_width = w
        self.canvas_updated.emit()

    def _on_brush_color_changed(self, c):
        for f in self.get_selected():
            f.ess.brush_color = c
        self.canvas_updated.emit()

    def _on_pen_color_changed(self, c):
        for f in self.get_selected():
            f.ess.pen_color = c
        self.canvas_updated.emit()

    def _on_radius_changed(self, r: int):
        for f in self.get_selected():
            if hasattr(f, 'radius'):
                try:
                    f.radius = r
                except Exception:
                    pass
        self.canvas_updated.emit()

    # (7) НЕ пишем обратно в settings.* при хоткеях
    def adjust_size_selected(self, delta: int):
        changed = False
        for f in self.get_selected():
            if hasattr(f, 'ess') and isinstance(f.ess, DrawEssentials):
                f.ess.pen_width = max(1, f.ess.pen_width + delta)
                changed = True
            if hasattr(f, 'radius'):
                try:
                    f.radius = max(1, f.radius + delta)
                    changed = True
                except Exception:
                    pass
        if changed:
            self.canvas_updated.emit()

    def add(self, figure):
        incomplete = self.get_incomplete()
        if incomplete and type(incomplete) == type(figure):
            incomplete.continue_drawing_point(figure.points[0][0], figure.points[0][1])
            self.canvas_updated.emit()
            return
        elif incomplete:
            # silently drop unfinished of another type (или можно подсказать пользователю)
            self.delete(incomplete)
        if isinstance(figure, Hand):
            return
        self.__figures.append(figure)
        self.canvas_updated.emit()

    def get_all(self): return self.__figures

    def get_incomplete(self):
        for fig in self.__figures:
            if getattr(fig, "finished", True) is False:
                return fig
        return None

    def get_selected(self):
        return [f for f in self.__figures if getattr(f, "selected", False)]

    def deselect_all(self):
        changed = False
        for f in self.__figures:
            if getattr(f, "selected", False):
                f.selected = False
                changed = True
        if changed:
            self.canvas_updated.emit()

    def delete(self, figure):
        if figure in self.__figures:
            self.__figures.remove(figure)
            self.canvas_updated.emit()

    def delete_selected(self):
        before = len(self.__figures)
        self.__figures = [f for f in self.__figures if not getattr(f, "selected", False)]
        if len(self.__figures) != before:
            self.canvas_updated.emit()

    def clear_all(self):
        self.__figures.clear()
        self.canvas_updated.emit()

    def create_group(self, settings: DrawSettings):
        selected = self.get_selected()
        if len(selected) < 2:
            print("Need at least two figures to create a group.")
            return

        group_figure = FigureGroup(figures=selected, ess=settings)
        for f in selected:
            self.delete(f)
        self.add(group_figure)

    def destroy_group(self):
        selected = self.get_selected()
        if len(selected) != 1:
            print("Must be exactly one selected figure to ungroup.")
            return

        if isinstance(selected[0], FigureGroup):
            for child in selected[0].figures:
                self.add(child)
            self.delete(selected[0])