import json
import importlib
from pathlib import Path
from typing import Any

# Не импортируем figures на уровне модуля — чтобы избежать цикличного импорта.
_registry: dict[str, type] | None = None

def _ensure_registry():
    """Инициализация реестра при первом обращении (ленивая загрузка figures)."""
    global _registry
    if _registry is None:
        import figures  # локальный импорт — избегаем циклической зависимости
        TOOLS = {
            "point": figures.Point,
            "line": figures.Line,
            "rectangle": figures.Rectangle,
            "square": figures.Square,
            "circle": figures.Circle,
            "ellipse": figures.Ellipse,
            "triangle": figures.Triangle,
            "hand": figures.Hand,  # заглушка для инструмента "рука" (перемещение)
            'FigureGroup': figures.FigureGroup,
        }
        _registry = dict(TOOLS)

def create(tool_name: str, x: int = None, y: int = None, *args: Any, ess=None, **kwargs: Any):
    _ensure_registry()
    cls = _registry.get(tool_name)
    if cls is None:
        raise ValueError(f"Unknown tool: {tool_name}")
    return cls(x, y, *args, ess=ess, **kwargs)

def register(name: str, cls: type):
    _ensure_registry()
    _registry[name] = cls

def unregister(name: str):
    _ensure_registry()
    _registry.pop(name, None)

def list_tools():
    _ensure_registry()
    return list(_registry.keys())

def save(figures_list: list, path: str) -> None:
    _ensure_registry()
    data = []
    for f in figures_list:
        # пропускаем незаконченные фигуры
        if getattr(f, "finished", True) is False:
            continue

        ser = getattr(f, "to_dict", None)
        if not callable(ser):
            raise RuntimeError(f"Figure {f!r} must implement to_dict()")

        item = {**ser(), "_type": f.__class__.__name__}
        data.append(item)

    tmp = Path(path + ".tmp")
    if tmp.parent and not tmp.parent.exists():
        tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    tmp.replace(Path(path))

def load(path: str) -> list:
    _ensure_registry()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    result = []
    for item in data:
        t = item.pop("_type", None)
        if t is None:
            raise RuntimeError("Missing _type in serialized item")
        
        cls = _find_class_by_name(t)
        if cls is None:
            raise RuntimeError(f"No registered class for type {t}")
        
        cls_func = getattr(cls, "from_dict", None)
        if not callable(cls_func):
            raise RuntimeError(f"{cls} must implement from_dict(dict) -> instance")
        inst = cls.from_dict(item)
        result.append(inst)
    return result


def _find_class_by_name(name: str):
    _ensure_registry()
    # ищем по имени класса в реестре
    for cls in _registry.values():
        if cls.__name__ == name:
            return cls
    return None


# # ---- Простая загрузка плагинов из папки "plugins" ----
# def load_plugins(folder: str):
#     p = Path(folder)
#     if not p.exists():
#         return
#     # предполагаем, что папка присутствует в sys.path / пакет
#     for py in p.glob("*.py"):
#         module_name = py.stem
#         try:
#             importlib.import_module(f"plugins.{module_name}")
#         except Exception:
#             # лучше логировать, но не падать
#             pass