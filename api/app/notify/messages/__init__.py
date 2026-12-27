"""The kinds of email. Each module here is one kind, named as the module is, and has a `KIND` and
a `NOTICE`, which is how the bell lists it, or None when it never does (REQ-23 AC4). A module
whose name starts with `_` is shared by them and is no kind."""

import importlib
import pkgutil
from types import ModuleType

from app.notify.email import Kind
from app.notify.messages._notice import Notice

_MODULES: dict[str, ModuleType] = {
    module.name: importlib.import_module(f"{__name__}.{module.name}")
    for module in pkgutil.iter_modules(__path__)
    if not module.name.startswith("_")
}

KINDS: dict[str, Kind] = {name: module.KIND for name, module in _MODULES.items()}
NOTICES: dict[str, Notice | None] = {
    name: module.NOTICE for name, module in _MODULES.items()
}
