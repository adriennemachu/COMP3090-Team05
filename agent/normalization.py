"""
Third Normal Form (3NF) analysis and decomposition.

Part 2 of the Database Design Agent extra-credit assignment.

Step 1 — Identify potential 3NF violations given a relation and FDs.
Step 2 — Decompose a relation into 3NF using the standard synthesis
         algorithm (minimal cover → one schema per FD → ensure a key).

References (textbook algorithm):
  Elmasri/Navathe, Silberschatz/Korth/Sudarshan — 3NF synthesis.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .models import AttrSet, FunctionalDependency, Relation, frozenset_attrs


# ---------------------------------------------------------------------------
# Closure & cover helpers
# ---------------------------------------------------------------------------

def attribute_closure(attrs: Iterable[str], fds: Sequence[FunctionalDependency]) -> AttrSet:
    """Compute X+ under F."""
    closure: Set[str] = set(frozenset_attrs(attrs))
    changed = True
    while changed:
        changed = False
        for fd in fds:
            if fd.determinant <= closure and not fd.dependent <= closure:
                closure |= set(fd.dependent)
                changed = True
    return frozenset(closure)


def is_superkey(attrs: Iterable[str], relation_attrs: AttrSet, fds: Sequence[FunctionalDependency]) -> bool:
    return attribute_closure(attrs, fds) >= set(relation_attrs)


def all_candidate_keys(relation_attrs: AttrSet, fds: Sequence[FunctionalDependency]) -> List[AttrSet]:
    """Enumerate candidate keys (smallest superkeys). Exhaustive; fine for small schemas."""
    attrs = sorted(relation_attrs)
    n = len(attrs)
    keys: List[AttrSet] = []
    for r in range(1, n + 1):
        found_at_r = False
        for combo in combinations(attrs, r):
            cand = frozenset(combo)
            if is_superkey(cand, relation_attrs, fds):
                # Skip if a proper subset is already a key
                if any(k < cand for k in keys):
                    continue
                keys.append(cand)
                found_at_r = True
        if found_at_r:
            break
    return keys


def prime_attributes(candidate_keys: Sequence[AttrSet]) -> AttrSet:
    primes: Set[str] = set()
    for k in candidate_keys:
        primes |= set(k)
    return frozenset(primes)


def split_rhs(fds: Sequence[FunctionalDependency]) -> List[FunctionalDependency]:
    """Ensure each FD has a single attribute on the right-hand side."""
    result: List[FunctionalDependency] = []
    for fd in fds:
        for attr in fd.dependent:
            result.append(FunctionalDependency(fd.determinant, frozenset({attr})))
    return result


def fds_equivalent(f1: Sequence[FunctionalDependency], f2: Sequence[FunctionalDependency]) -> bool:
    """True if F1 ≡ F2 (each FD of one is implied by the other)."""
    def covers(source: Sequence[FunctionalDependency], target: Sequence[FunctionalDependency]) -> bool:
        for fd in target:
            if not fd.dependent <= attribute_closure(fd.determinant, source):
                return False
        return True

    return covers(f1, f2) and covers(f2, f1)


def minimal_cover(fds: Sequence[FunctionalDependency]) -> List[FunctionalDependency]:
    """
    Compute a minimal (canonical) cover of F:
      1. Split RHS into singletons
      2. Remove extraneous attributes from LHS
      3. Remove redundant FDs
    """
    # Step 1
    fc = split_rhs(fds)

    # Step 2 — extraneous left-side attributes
    # Attribute A ∈ X is extraneous in X → B w.r.t. F iff B ⊆ (X − {A})+ under F.
    simplified: List[FunctionalDependency] = []
    for fd in fc:
        left = set(fd.determinant)
        for attr in list(left):
            trial = frozenset(left - {attr})
            if not trial:
                continue
            if fd.dependent <= attribute_closure(trial, fc):
                left.discard(attr)
        simplified.append(FunctionalDependency(frozenset(left), fd.dependent))

    # Deduplicate
    unique: Dict[Tuple[AttrSet, str], FunctionalDependency] = {}
    for fd in simplified:
        for a in fd.dependent:
            unique[(fd.determinant, a)] = FunctionalDependency(fd.determinant, frozenset({a}))
    cover = list(unique.values())

    # Step 3 — remove redundant FDs
    changed = True
    while changed:
        changed = False
        for fd in list(cover):
            rest = [f for f in cover if f != fd]
            if fd.dependent <= attribute_closure(fd.determinant, rest):
                cover.remove(fd)
                changed = True
                break

    return cover


# ---------------------------------------------------------------------------
# 3NF violation detection (Part 2, Step 1)
# ---------------------------------------------------------------------------

@dataclass
class NF3Violation:
    fd: FunctionalDependency
    reason: str

    def __str__(self) -> str:
        return f"Violation: {self.fd} — {self.reason}"


@dataclass
class NF3Analysis:
    relation_name: str
    attributes: AttrSet
    candidate_keys: List[AttrSet]
    prime_attrs: AttrSet
    violations: List[NF3Violation] = field(default_factory=list)
    is_3nf: bool = True

    def summary(self) -> str:
        lines = [
            f"3NF Analysis for relation {self.relation_name}",
            f"Attributes: {{{', '.join(sorted(self.attributes))}}}",
            f"Candidate keys: {', '.join('{' + ', '.join(sorted(k)) + '}' for k in self.candidate_keys) or '(none found)'}",
            f"Prime attributes: {{{', '.join(sorted(self.prime_attrs))}}}",
            "",
        ]
        if self.is_3nf:
            lines.append("Result: Relation is in Third Normal Form (3NF).")
        else:
            lines.append(f"Result: NOT in 3NF — {len(self.violations)} violation(s) found:")
            for v in self.violations:
                lines.append(f"  • {v}")
        return "\n".join(lines)


def analyze_3nf(
    relation_name: str,
    attributes: Iterable[str],
    fds: Sequence[FunctionalDependency],
    candidate_keys: Optional[Sequence[AttrSet]] = None,
) -> NF3Analysis:
    """
    A relation is in 3NF iff for every non-trivial FD X → A in F+:
      - X is a superkey, OR
      - A is a prime attribute.

    We check the given FDs (split to singleton RHS); this is sufficient for
    the FDs supplied with the relation in coursework settings.
    """
    attrs = frozenset_attrs(attributes)
    keys = list(candidate_keys) if candidate_keys else all_candidate_keys(attrs, fds)
    primes = prime_attributes(keys)
    violations: List[NF3Violation] = []

    for fd in split_rhs(fds):
        # Trivial FD
        if fd.dependent <= fd.determinant:
            continue
        # Attributes outside the relation are ignored
        if not (fd.determinant | fd.dependent) <= attrs:
            continue
        if is_superkey(fd.determinant, attrs, fds):
            continue
        a = next(iter(fd.dependent))
        if a in primes:
            continue
        violations.append(
            NF3Violation(
                fd=fd,
                reason=(
                    f"determinant {{{', '.join(sorted(fd.determinant))}}} is not a superkey "
                    f"and dependent '{a}' is non-prime (transitive/partial dependency)."
                ),
            )
        )

    return NF3Analysis(
        relation_name=relation_name,
        attributes=attrs,
        candidate_keys=keys,
        prime_attrs=primes,
        violations=violations,
        is_3nf=len(violations) == 0,
    )


# ---------------------------------------------------------------------------
# 3NF decomposition / synthesis (Part 2, Step 2)
# ---------------------------------------------------------------------------

@dataclass
class DecompositionResult:
    original: Relation
    minimal_cover: List[FunctionalDependency]
    relations: List[Relation]
    preserved_fds: bool
    notes: List[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"3NF Decomposition of {self.original.name}",
            f"Original attributes: {{{', '.join(sorted(self.original.attributes))}}}",
            "",
            "Minimal cover Fc:",
        ]
        for fd in self.minimal_cover:
            lines.append(f"  {fd}")
        lines.append("")
        lines.append(f"Decomposed into {len(self.relations)} relation(s):")
        for i, rel in enumerate(self.relations, 1):
            keys = ", ".join("{" + ", ".join(sorted(k)) + "}" for k in rel.candidate_keys) or "?"
            lines.append(
                f"  R{i} = {rel.name}({{{', '.join(sorted(rel.attributes))}}})  "
                f"keys={keys}"
            )
            for fd in rel.fds:
                lines.append(f"       {fd}")
        lines.append("")
        lines.append(
            "Functional dependency preservation: "
            + ("YES — Fc is preserved." if self.preserved_fds else "NO — check cover.")
        )
        for note in self.notes:
            lines.append(f"Note: {note}")
        return "\n".join(lines)


def decompose_to_3nf(
    relation_name: str,
    attributes: Iterable[str],
    fds: Sequence[FunctionalDependency],
) -> DecompositionResult:
    """
    3NF synthesis algorithm:

    1. Compute a minimal cover Fc of F.
    2. For each FD X → A in Fc, create a schema Ri with attributes X ∪ {A}.
    3. If no schema contains a candidate key of R, add one schema with a key.
    4. If any schema is contained in another, remove the redundant one.
    """
    attrs = frozenset_attrs(attributes)
    original = Relation(name=relation_name, attributes=attrs, fds=list(fds))
    notes: List[str] = []

    if not fds:
        keys = [attrs]
        rel = Relation(name=f"{relation_name}_1", attributes=attrs, fds=[], candidate_keys=keys)
        return DecompositionResult(
            original=original,
            minimal_cover=[],
            relations=[rel],
            preserved_fds=True,
            notes=["No FDs provided; relation left as a single schema."],
        )

    fc = minimal_cover(fds)
    original_keys = all_candidate_keys(attrs, fds)

    # Step 2 — one relation per FD (group by identical LHS)
    grouped: Dict[AttrSet, Set[str]] = {}
    grouped_fds: Dict[AttrSet, List[FunctionalDependency]] = {}
    for fd in fc:
        grouped.setdefault(fd.determinant, set()).update(fd.determinant | fd.dependent)
        grouped_fds.setdefault(fd.determinant, []).append(fd)

    schemas: List[AttrSet] = [frozenset(v) for v in grouped.values()]
    schema_fds: List[List[FunctionalDependency]] = list(grouped_fds.values())

    # Step 3 — ensure a candidate key is present
    has_key = any(
        any(k <= schema for k in original_keys) for schema in schemas
    )
    if not has_key and original_keys:
        key = original_keys[0]
        schemas.append(key)
        schema_fds.append([])
        notes.append(
            f"Added key schema {{{', '.join(sorted(key))}}} because no synthesized "
            "relation contained a candidate key of the original relation."
        )

    # Step 4 — remove schemas contained in others
    keep_idx = []
    for i, s in enumerate(schemas):
        if any(i != j and s < t for j, t in enumerate(schemas)):
            notes.append(
                f"Removed redundant schema {{{', '.join(sorted(s))}}} "
                "(proper subset of another schema)."
            )
            continue
        keep_idx.append(i)
    schemas = [schemas[i] for i in keep_idx]
    schema_fds = [schema_fds[i] for i in keep_idx]

    relations: List[Relation] = []
    for i, (schema, local_fds) in enumerate(zip(schemas, schema_fds), 1):
        # Project FDs onto the schema using Fc (those whose attrs ⊆ schema)
        projected = [
            fd for fd in fc if (fd.determinant | fd.dependent) <= schema
        ]
        if not projected:
            projected = local_fds
        local_keys = all_candidate_keys(schema, projected) or [schema]
        relations.append(
            Relation(
                name=f"{relation_name}_R{i}",
                attributes=schema,
                fds=projected,
                candidate_keys=local_keys,
            )
        )

    preserved = fds_equivalent(fc, [fd for rel in relations for fd in rel.fds]) or _cover_preserved(
        fc, relations
    )

    return DecompositionResult(
        original=original,
        minimal_cover=fc,
        relations=relations,
        preserved_fds=preserved,
        notes=notes,
    )


def _cover_preserved(fc: Sequence[FunctionalDependency], relations: Sequence[Relation]) -> bool:
    """
    FD preservation check: each FD in Fc should be enforceable within some
    individual relation of the decomposition (local projection of Fc).
    """
    for fd in fc:
        ok = False
        for rel in relations:
            if (fd.determinant | fd.dependent) <= rel.attributes:
                # Check implication under FDs embedded in this relation
                if fd.dependent <= attribute_closure(fd.determinant, rel.fds):
                    ok = True
                    break
        if not ok:
            # Fall back: check against union of all local FDs
            all_local = [f for r in relations for f in r.fds]
            if not fd.dependent <= attribute_closure(fd.determinant, all_local):
                return False
    return True


def verify_decomposition_is_3nf(result: DecompositionResult) -> List[str]:
    """Return a list of problems; empty list means every subschema is in 3NF."""
    problems: List[str] = []
    for rel in result.relations:
        analysis = analyze_3nf(rel.name, rel.attributes, rel.fds, rel.candidate_keys)
        if not analysis.is_3nf:
            for v in analysis.violations:
                problems.append(f"{rel.name}: {v}")
    return problems
