"""The kinds of email. Each module here is one kind, named as the module is, and has a `KIND`."""

import importlib
import pkgutil

from app.notify.email import Kind

KINDS: dict[str, Kind] = {
    module.name: importlib.import_module(f"{__name__}.{module.name}").KIND
    for module in pkgutil.iter_modules(__path__)
}
