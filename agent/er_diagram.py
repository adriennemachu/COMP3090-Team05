"""Export E-R models as Mermaid ER diagrams and human-readable text."""

from __future__ import annotations

from pathlib import Path

from .models import ERModel


def er_model_to_text(model: ERModel) -> str:
    lines = [
        f"E-R Model: {model.name}",
        "=" * (10 + len(model.name)),
        "",
        "ENTITIES",
        "--------",
    ]
    for ent in model.entities:
        pk = ", ".join(ent.primary_key) if ent.primary_key else "(none)"
        lines.append(f"* {ent.name}  [PK: {pk}]")
        for attr in ent.attributes:
            marker = " (PK)" if attr.is_key or attr.name in ent.primary_key else ""
            lines.append(f"    - {attr.name}: {attr.datatype}{marker}")
        lines.append("")

    lines.extend(["RELATIONSHIPS", "-------------"])
    for rel in model.relationships:
        ents = " — ".join(rel.entities)
        lines.append(f"* {rel.name} ({rel.cardinality}): {ents}")
        if rel.description:
            lines.append(f"    {rel.description}")
        for attr in rel.attributes:
            lines.append(f"    - {attr.name}: {attr.datatype}")
        lines.append("")

    if model.notes:
        lines.extend(["NOTES", "-----", model.notes, ""])
    return "\n".join(lines)


def er_model_to_mermaid(model: ERModel) -> str:
    """Generate a Mermaid erDiagram from the conceptual model."""
    lines = ["erDiagram"]
    for ent in model.entities:
        lines.append(f"    {ent.name} {{")
        for attr in ent.attributes:
            dtype = attr.datatype.split("(")[0].lower()
            pk = " PK" if attr.is_key or attr.name in ent.primary_key else ""
            lines.append(f"        {dtype} {attr.name}{pk}")
        lines.append("    }")

    for rel in model.relationships:
        if len(rel.entities) < 2:
            continue
        left, right = rel.entities[0], rel.entities[1]
        card = rel.cardinality.upper().replace(" ", "")
        if card in ("1:1", "1-1"):
            connector = "||--||"
        elif card in ("1:N", "1:M", "1-N", "1-M"):
            connector = "||--o{"
        elif card in ("N:1", "M:1", "N-1", "M-1"):
            connector = "}o--||"
        else:  # N:M
            connector = "}o--o{"
        lines.append(f'    {left} {connector} {right} : "{rel.name}"')
    return "\n".join(lines) + "\n"


def save_er_outputs(model: ERModel, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    text_path = output_dir / f"{model.name}_er_model.txt"
    mmd_path = output_dir / f"{model.name}_er_diagram.mmd"
    text_path.write_text(er_model_to_text(model), encoding="utf-8")
    mmd_path.write_text(er_model_to_mermaid(model), encoding="utf-8")
    return {"er_text": text_path, "er_mermaid": mmd_path}
