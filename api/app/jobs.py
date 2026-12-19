"""What an area asks of the background: a task to start. `tasks.py` calls the areas, so they name
a task here and do not import it."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Job:
    """A task in `tasks.py`, by its name, and the row IDs it is given."""

    task: str
    ids: dict[str, int] = field(default_factory=dict)
