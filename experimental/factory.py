import json
import importlib
from pathlib import Path
from typing import Any
import figures

# (9) единый реестр инструментов
TOOLS = {
    "point": figures.Point,
    "line": figures.Line,
    "rectangle": figures.Rectangle,
    "square": figures.Square,
    "circle": figures.Circle,
    "ellipse": figures.Ellipse,
    "triangle": figures.Triangle,
    "hand": figures.Hand,  # заглушка для инструмента "рука" (перемещение)
}


_registry: dict[str, type] = dict(TOOLS)  # стартовый реестр

def create(tool_name: str, x: int = None, y: int = None, *args: Any, ess=None, **kwargs: Any):
    cls = _registry.get(tool_name)
    if cls is None:
        raise ValueError(f"Unknown tool: {tool_name}")
    # if tool_name == "hand":
    #     return cls()
    return cls(x, y, *args, ess=ess, **kwargs)

def register(name: str, cls: type):
    _registry[name] = cls

def unregister(name: str):
    _registry.pop(name, None)

def list_tools():
    return list(_registry.keys())

# ---- Сериализация ----
def save(figures: list, path: str):
    data = []
    for f in figures:
        ser = getattr(f, "to_dict", None)
        if not callable(ser):
            raise RuntimeError(f"Figure {f!r} must implement to_dict()")
        item = ser()
        item["_type"] = f.__class__.__name__
        data.append(item)
    tmp = Path(path + ".tmp")
    # ensure parent folder exists (useful if path is on Desktop/other non-existing dir)
    if tmp.parent and not tmp.parent.exists():
        tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # перенести временный файл на место назначение (tmp -> path)
    tmp.replace(Path(path))

def load(path: str):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    result = []
    for item in data:
        t = item.pop("_type", None)
        if t is None:
            raise RuntimeError("Missing _type in serialized item")
        cls = _find_class_by_name(t)
        if cls is None:
            raise RuntimeError(f"No registered class for type {t}")
        ctor = getattr(cls, "from_dict", None)
        if not callable(ctor):
            raise RuntimeError(f"{cls} must implement from_dict(dict) -> instance")
        result.append(ctor(item))
    return result

def _find_class_by_name(name: str) -> figures.Figure:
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