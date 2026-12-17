"""Shared, serializable data models for the seating solver (Python 3.11)."""
from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class Guest:
    guest_id: str
    name: str
    group: str = ""
    elderly: bool = False
    wheelchair: bool = False
    keep_apart: list[str] = field(default_factory=list)
    preferred_location: str = ""

    @property
    def id(self) -> str:
        return self.guest_id

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class Table:
    table_id: str
    name: str
    capacity: int
    warm: bool = False
    accessible: bool = False
    location: str = ""

    @property
    def id(self) -> str:
        return self.table_id

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class Event:
    event_id: str
    name: str
    guests: list[Guest] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.event_id

    def to_dict(self) -> dict:
        return asdict(self)
