"""Shared data models for E-R, relational, and normalization structures."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet, Iterable, List, Optional, Set, Tuple


AttrSet = FrozenSet[str]


def frozenset_attrs(attrs: Iterable[str]) -> AttrSet:
    return frozenset(a.strip() for a in attrs if a and a.strip())


@dataclass(frozen=True)
class Attribute:
    name: str
    datatype: str = "VARCHAR2(100)"
    is_key: bool = False
    description: str = ""


@dataclass
class Entity:
    name: str
    attributes: List[Attribute] = field(default_factory=list)
    primary_key: List[str] = field(default_factory=list)


@dataclass
class Relationship:
    name: str
    entities: List[str]
    cardinality: str  # e.g. "1:N", "N:M", "1:1"
    attributes: List[Attribute] = field(default_factory=list)
    description: str = ""


@dataclass
class ERModel:
    name: str
    entities: List[Entity] = field(default_factory=list)
    relationships: List[Relationship] = field(default_factory=list)
    notes: str = ""


@dataclass
class Column:
    name: str
    datatype: str = "VARCHAR2(100)"
    nullable: bool = True
    is_pk: bool = False
    is_fk: bool = False
    references: Optional[Tuple[str, str]] = None  # (table, column)


@dataclass
class Table:
    name: str
    columns: List[Column] = field(default_factory=list)
    primary_key: List[str] = field(default_factory=list)


@dataclass
class RelationalSchema:
    name: str
    tables: List[Table] = field(default_factory=list)


@dataclass(frozen=True)
class FunctionalDependency:
    """Represents X → Y where X and Y are attribute sets."""

    determinant: AttrSet
    dependent: AttrSet

    def __post_init__(self) -> None:
        object.__setattr__(self, "determinant", frozenset_attrs(self.determinant))
        object.__setattr__(self, "dependent", frozenset_attrs(self.dependent))

    def __str__(self) -> str:
        left = ", ".join(sorted(self.determinant))
        right = ", ".join(sorted(self.dependent))
        return f"{{{left}}} → {{{right}}}"

    @classmethod
    def parse(cls, text: str) -> "FunctionalDependency":
        """Parse strings like 'A,B -> C,D' or 'A→B'."""
        raw = text.strip()
        for sep in ("→", "->", "=>"):
            if sep in raw:
                left, right = raw.split(sep, 1)
                break
        else:
            raise ValueError(f"Cannot parse FD: {text!r}")
        left_attrs = [a.strip() for a in left.replace("{", "").replace("}", "").split(",") if a.strip()]
        right_attrs = [a.strip() for a in right.replace("{", "").replace("}", "").split(",") if a.strip()]
        return cls(frozenset(left_attrs), frozenset(right_attrs))


@dataclass
class Relation:
    """A relation schema R(attrs) with optional candidate keys and FDs."""

    name: str
    attributes: AttrSet
    fds: List[FunctionalDependency] = field(default_factory=list)
    candidate_keys: List[AttrSet] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.attributes = frozenset_attrs(self.attributes)
        self.candidate_keys = [frozenset_attrs(k) for k in self.candidate_keys]
