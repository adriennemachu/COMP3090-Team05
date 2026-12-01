# AI Database Design Agent

Optional extra-credit project: install/run an AI-assisted database design agent (Part 1) and extend it with Third Normal Form (3NF) analysis and decomposition (Part 2).

## Team Members

- Adrienne Machu

## GitHub

https://github.com/adriennemachu/COMP3090-Team05

## Confirmation (Part 1)

We successfully installed and ran the agent in **Demo Mode** (no LLM API key required) using the supplied university library example. The run produced:

- E-R model / Mermaid E-R diagram
- Relational schema
- Oracle SQL DDL statements

Generated artifacts are in `output/` and screenshots/transcripts are in `evidence/`.

## Requirements

- Python **3.11+** (tested with Python 3.12)
- No third-party packages required for Demo Mode or 3NF tools
- Optional: `openai` + `OPENAI_API_KEY` only if you enable live LLM mode (`design --live`)

```bash
python3 --version
# Optional virtual environment:
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Part 1 — Install and Run (Demo Mode)

```bash
# From the project root:
python3 main.py demo -o output
```

This uses the built-in university library scenario and writes files under `output/`:

| File | Description |
|------|-------------|
| `UniversityLibrary_requirements.txt` | Requirements used for the run |
| `UniversityLibrary_er_model.txt` | Textual E-R model |
| `UniversityLibrary_er_diagram.mmd` | Mermaid E-R diagram |
| `UniversityLibrary_relational_schema.txt` | Relational schema |
| `UniversityLibrary_oracle_ddl.sql` | Oracle SQL DDL |
| `UniversityLibrary_full_report.txt` | Combined execution report |

You can also drive the pipeline from a requirements file:

```bash
python3 main.py design --demo --requirements-file examples/university_library.txt -o output
```

## Part 2 — 3NF Functionality

### What was added

| File | Role |
|------|------|
| `agent/normalization.py` | Closure, minimal cover, 3NF violation detection, 3NF synthesis/decomposition, FD-preservation checks |
| `main.py` (`analyze-3nf`, `decompose-3nf`) | CLI for Part 2 Steps 1–2 |
| `tests/test_3nf.py` | Unit tests proving violation detection, 3NF result, and FD preservation |

### Step 1 — Identify 3NF violations (1 pt)

A relation is **not** in 3NF when some non-trivial FD `X → A` has a non-superkey determinant `X` and a non-prime dependent `A`.

```bash
python3 main.py analyze-3nf --example supplier -o output
python3 main.py analyze-3nf --example student -o output
```

Custom input:

```bash
python3 main.py analyze-3nf \
  --name MyRel --attrs "A,B,C,D" --fds "A->B;B->C;A,D->D" -o output
```

### Step 2 — 3NF decomposition (1 pt)

Implements the standard **3NF synthesis** algorithm:

1. Compute a minimal cover `Fc`
2. Create a relation for each FD in `Fc` (group by identical LHS)
3. Add a candidate-key schema if none of the relations contains a key
4. Drop schemas that are proper subsets of others
5. Verify each result relation is in 3NF and that `Fc` is preserved

```bash
python3 main.py decompose-3nf --example supplier -o output
python3 main.py decompose-3nf --example student -o output
python3 main.py decompose-3nf --example already3nf -o output
```

### Run the tests

```bash
python3 -m unittest tests.test_3nf -v
```

The tests demonstrate that:

- Violations are detected on classic non-3NF examples (supplier-parts, student-course)
- Already-3NF relations are accepted
- Decompositions satisfy 3NF
- Original functional dependencies (minimal cover) are preserved
- Demo Mode still produces E-R, schema, and Oracle DDL outputs

## Project Layout

```
main.py                 # CLI entry point
agent/
  models.py             # Shared data structures
  demo_scenarios.py     # Demo Mode university library scenario
  er_diagram.py         # E-R text + Mermaid export
  relational_mapper.py  # E-R → relational mapping
  ddl_generator.py      # Oracle SQL DDL generation
  pipeline.py           # End-to-end design pipeline
  normalization.py      # Part 2: 3NF analysis + decomposition
examples/
  university_library.txt
tests/
  test_3nf.py
output/                 # Generated design + 3NF reports
evidence/               # Screenshots / execution transcripts
```

## Submission Contents

This repository (and the submission ZIP) includes:

- Complete Python source
- This README
- Execution evidence under `evidence/`
- Generated output files under `output/`
- 3NF implementation and tests

Do **not** place API keys or credentials in this project.

## Notes

- Demo Mode is deterministic and sufficient for Part 1 grading.
- Live LLM mode is optional and not required for credit.
- Mermaid diagrams (`.mmd`) can be previewed in GitHub, VS Code Mermaid extensions, or [mermaid.live](https://mermaid.live).
- This package implements the assignment’s Demo Mode design pipeline (E-R → relational schema → Oracle DDL) plus the Part 2 3NF extension. If your course Canvas module also provides a separate instructor ZIP with a different layout, keep that ZIP’s Demo Mode behavior intact and copy `agent/normalization.py`, the `analyze-3nf` / `decompose-3nf` CLI commands, and `tests/test_3nf.py` into it.
