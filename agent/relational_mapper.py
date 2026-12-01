"""Map an E-R model to a relational schema using standard mapping rules."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from .models import Column, ERModel, RelationalSchema, Table


def map_er_to_relational(model: ERModel) -> RelationalSchema:
    """
    Apply classic E-R → relational mapping:
    - Strong entities → tables
    - 1:1 / 1:N → FK on the N (or either) side
    - N:M → relationship table with composite PK of both FKs (+ relationship attrs)
    """
    tables: Dict[str, Table] = {}

    for ent in model.entities:
        cols: List[Column] = []
        for attr in ent.attributes:
            is_pk = attr.is_key or attr.name in ent.primary_key
            cols.append(
                Column(
                    name=attr.name,
                    datatype=attr.datatype,
                    nullable=not is_pk,
                    is_pk=is_pk,
                )
            )
        tables[ent.name] = Table(
            name=ent.name,
            columns=cols,
            primary_key=list(ent.primary_key),
        )

    entity_pk = {e.name: list(e.primary_key) for e in model.entities}
    entity_types = {
        e.name: {a.name: a.datatype for a in e.attributes} for e in model.entities
    }

    for rel in model.relationships:
        if len(rel.entities) < 2:
            continue
        left, right = rel.entities[0], rel.entities[1]
        card = rel.cardinality.upper().replace(" ", "")

        if card in ("N:M", "M:N"):
            # Relationship relation
            rel_cols: List[Column] = []
            pk_parts: List[str] = []
            for ent_name in (left, right):
                for pk_col in entity_pk[ent_name]:
                    fk_name = f"{ent_name}_{pk_col}"
                    dtype = entity_types[ent_name].get(pk_col, "VARCHAR2(100)")
                    rel_cols.append(
                        Column(
                            name=fk_name,
                            datatype=dtype,
                            nullable=False,
                            is_pk=True,
                            is_fk=True,
                            references=(ent_name, pk_col),
                        )
                    )
                    pk_parts.append(fk_name)
            for attr in rel.attributes:
                rel_cols.append(
                    Column(name=attr.name, datatype=attr.datatype, nullable=True)
                )
            tables[rel.name] = Table(name=rel.name, columns=rel_cols, primary_key=pk_parts)

        elif card in ("1:N", "1:M"):
            # FK on N-side (right)
            _add_fk(tables[right], left, entity_pk[left], entity_types[left])
        elif card in ("N:1", "M:1"):
            # FK on N-side (left)
            _add_fk(tables[left], right, entity_pk[right], entity_types[right])
        elif card in ("1:1",):
            # Place FK on the right entity by convention
            _add_fk(tables[right], left, entity_pk[left], entity_types[left], unique=True)
        else:
            # Default treat as N:M
            tables[rel.name] = Table(
                name=rel.name,
                columns=[
                    Column(
                        name=f"{left}_{entity_pk[left][0]}",
                        datatype=entity_types[left].get(entity_pk[left][0], "VARCHAR2(100)"),
                        nullable=False,
                        is_pk=True,
                        is_fk=True,
                        references=(left, entity_pk[left][0]),
                    ),
                    Column(
                        name=f"{right}_{entity_pk[right][0]}",
                        datatype=entity_types[right].get(entity_pk[right][0], "VARCHAR2(100)"),
                        nullable=False,
                        is_pk=True,
                        is_fk=True,
                        references=(right, entity_pk[right][0]),
                    ),
                ],
                primary_key=[
                    f"{left}_{entity_pk[left][0]}",
                    f"{right}_{entity_pk[right][0]}",
                ],
            )

        # Attach relationship attributes onto the FK-bearing table for 1:N
        if card in ("1:N", "1:M", "N:1", "M:1", "1:1") and rel.attributes:
            target = right if card in ("1:N", "1:M", "1:1") else left
            for attr in rel.attributes:
                if not any(c.name == attr.name for c in tables[target].columns):
                    tables[target].columns.append(
                        Column(name=attr.name, datatype=attr.datatype)
                    )

    return RelationalSchema(name=model.name, tables=list(tables.values()))


def _add_fk(
    table: Table,
    ref_entity: str,
    pk_cols: List[str],
    type_map: Dict[str, str],
    unique: bool = False,
) -> None:
    for pk_col in pk_cols:
        fk_name = f"{ref_entity}_{pk_col}"
        if any(c.name == fk_name for c in table.columns):
            continue
        table.columns.append(
            Column(
                name=fk_name,
                datatype=type_map.get(pk_col, "VARCHAR2(100)"),
                nullable=True,
                is_fk=True,
                references=(ref_entity, pk_col),
            )
        )


def schema_to_text(schema: RelationalSchema) -> str:
    lines = [
        f"Relational Schema: {schema.name}",
        "=" * (20 + len(schema.name)),
        "",
    ]
    for table in schema.tables:
        pk = ", ".join(table.primary_key) if table.primary_key else "(none)"
        lines.append(f"{table.name}({', '.join(c.name for c in table.columns)})")
        lines.append(f"  Primary Key: {{{pk}}}")
        fks = [c for c in table.columns if c.is_fk and c.references]
        for c in fks:
            ref_t, ref_c = c.references
            lines.append(f"  Foreign Key: {c.name} → {ref_t}({ref_c})")
        lines.append("")
    return "\n".join(lines)


def save_schema(schema: RelationalSchema, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{schema.name}_relational_schema.txt"
    path.write_text(schema_to_text(schema), encoding="utf-8")
    return path
