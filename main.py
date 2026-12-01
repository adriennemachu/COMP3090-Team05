#!/usr/bin/env python3
"""
AI Database Design Agent
========================

Part 1: Analyze requirements → E-R model → relational schema → Oracle DDL
        (Demo Mode works with no API key.)

Part 2: 3NF violation detection and 3NF decomposition from functional dependencies.

Usage examples:
  python main.py demo
  python main.py design --demo
  python main.py analyze-3nf --example supplier
  python main.py decompose-3nf --example supplier
  python main.py decompose-3nf --attrs "A,B,C,D" --fds "A->B;B->C;C->D"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent.demo_scenarios import UNIVERSITY_LIBRARY_REQUIREMENTS
from agent.models import FunctionalDependency
from agent.normalization import (
    analyze_3nf,
    decompose_to_3nf,
    verify_decomposition_is_3nf,
)
from agent.pipeline import design_from_requirements, run_demo


EXAMPLES = {
    "supplier": {
        "name": "SupplierParts",
        "attributes": ["Sno", "Sname", "City", "Status", "Pno", "Qty"],
        # Classic transitive dependency: Sno→City→Status (and Sno→Sname)
        # Also partial dependency of Qty on (Sno,Pno) only — Status/City/Sname depend on Sno alone.
        "fds": [
            "Sno -> Sname,City,Status",
            "City -> Status",
            "Sno,Pno -> Qty",
        ],
        "description": (
            "Classic supplier-parts relation with partial and transitive dependencies "
            "(not in 2NF/3NF)."
        ),
    },
    "student": {
        "name": "StudentCourse",
        "attributes": ["StudentID", "StudentName", "AdvisorID", "AdvisorName", "CourseID", "Grade"],
        "fds": [
            "StudentID -> StudentName,AdvisorID",
            "AdvisorID -> AdvisorName",
            "StudentID,CourseID -> Grade",
        ],
        "description": "Student-course with transitive AdvisorID → AdvisorName.",
    },
    "already3nf": {
        "name": "Employee",
        "attributes": ["EmpID", "EmpName", "DeptID"],
        "fds": [
            "EmpID -> EmpName,DeptID",
        ],
        "description": "Simple employee relation already in 3NF.",
    },
}


def _parse_fds(fd_args: list[str]) -> list[FunctionalDependency]:
    fds: list[FunctionalDependency] = []
    for chunk in fd_args:
        for part in chunk.split(";"):
            part = part.strip()
            if part:
                fds.append(FunctionalDependency.parse(part))
    return fds


def cmd_demo(args: argparse.Namespace) -> int:
    print("=" * 72)
    print("AI Database Design Agent — Demo Mode")
    print("=" * 72)
    print("Using the instructor-supplied university library example.")
    print("No LLM API key required.\n")
    result = run_demo(output_dir=args.output)
    print(f"Mode: {result.mode}")
    print(f"E-R model: {result.er_model.name}")
    print("\nGenerated files:")
    for label, path in result.output_files.items():
        print(f"  [{label}] {path}")
    print("\nDemo run completed successfully.")
    return 0


def cmd_design(args: argparse.Namespace) -> int:
    requirements = args.requirements
    if args.requirements_file:
        requirements = Path(args.requirements_file).read_text(encoding="utf-8")
    if not requirements:
        requirements = UNIVERSITY_LIBRARY_REQUIREMENTS

    result = design_from_requirements(
        requirements,
        scenario=args.scenario,
        force_demo=args.demo or not args.live,
        output_dir=args.output,
    )
    print(f"Design complete ({result.mode}).")
    for label, path in result.output_files.items():
        print(f"  [{label}] {path}")
    return 0


def cmd_analyze_3nf(args: argparse.Namespace) -> int:
    name, attrs, fds, desc = _resolve_example_or_custom(args)
    print("=" * 72)
    print("Part 2 / Step 1 — Identify 3NF Violations")
    print("=" * 72)
    if desc:
        print(f"Example: {desc}\n")
    analysis = analyze_3nf(name, attrs, fds)
    text = analysis.summary()
    print(text)

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}_3nf_analysis.txt"
    path.write_text(text + "\n", encoding="utf-8")
    print(f"\nSaved: {path}")
    return 0


def cmd_decompose_3nf(args: argparse.Namespace) -> int:
    name, attrs, fds, desc = _resolve_example_or_custom(args)
    print("=" * 72)
    print("Part 2 / Step 2 — 3NF Decomposition")
    print("=" * 72)
    if desc:
        print(f"Example: {desc}\n")

    # Show violations first
    before = analyze_3nf(name, attrs, fds)
    print("--- Before decomposition ---")
    print(before.summary())
    print()

    result = decompose_to_3nf(name, attrs, fds)
    text = result.summary()
    print("--- After decomposition ---")
    print(text)

    problems = verify_decomposition_is_3nf(result)
    print()
    if problems:
        print("Verification WARNING — residual 3NF issues:")
        for p in problems:
            print(f"  • {p}")
        verify_line = "Verification: FAILED"
    else:
        print("Verification: every decomposed relation satisfies 3NF.")
        verify_line = "Verification: every decomposed relation satisfies 3NF."
    print(
        "FD preservation: "
        + ("original minimal cover is preserved." if result.preserved_fds else "NOT preserved.")
    )

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}_3nf_decomposition.txt"
    payload = (
        before.summary()
        + "\n\n"
        + text
        + "\n\n"
        + verify_line
        + "\n"
        + (
            "FD preservation: YES\n"
            if result.preserved_fds
            else "FD preservation: NO\n"
        )
    )
    path.write_text(payload, encoding="utf-8")
    print(f"\nSaved: {path}")
    return 0 if not problems and result.preserved_fds else 1


def _resolve_example_or_custom(args: argparse.Namespace):
    if args.example:
        ex = EXAMPLES[args.example]
        fds = _parse_fds(ex["fds"])
        return ex["name"], ex["attributes"], fds, ex["description"]
    if not args.attrs or not args.fds:
        raise SystemExit(
            "Provide --example NAME, or both --attrs and --fds "
            '(e.g. --attrs "A,B,C" --fds "A->B;B->C").'
        )
    attrs = [a.strip() for a in args.attrs.split(",") if a.strip()]
    fds = _parse_fds(args.fds)
    name = args.name or "CustomRelation"
    return name, attrs, fds, None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AI Database Design Agent (Demo Mode + 3NF tools)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_output(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "-o",
            "--output",
            default="output",
            help="Directory for generated files (default: output/)",
        )

    p_demo = sub.add_parser("demo", help="Run the instructor Demo Mode example (Part 1)")
    add_output(p_demo)
    p_demo.set_defaults(func=cmd_demo)

    p_design = sub.add_parser("design", help="Run the full design pipeline")
    add_output(p_design)
    p_design.add_argument("--requirements", default="", help="Inline requirements text")
    p_design.add_argument("--requirements-file", help="Path to a requirements .txt file")
    p_design.add_argument("--scenario", default="university_library")
    p_design.add_argument("--demo", action="store_true", help="Force Demo Mode")
    p_design.add_argument("--live", action="store_true", help="Attempt live LLM (needs API key)")
    p_design.set_defaults(func=cmd_design)

    def add_fd_args(p: argparse.ArgumentParser) -> None:
        add_output(p)
        p.add_argument(
            "--example",
            choices=sorted(EXAMPLES.keys()),
            help="Built-in worked example",
        )
        p.add_argument("--name", help="Relation name for custom input")
        p.add_argument("--attrs", help="Comma-separated attributes")
        p.add_argument(
            "--fds",
            nargs="+",
            help='Functional dependencies, e.g. "A->B" "B->C" or "A->B;B->C"',
        )

    p_an = sub.add_parser("analyze-3nf", help="Detect 3NF violations (Part 2 Step 1)")
    add_fd_args(p_an)
    p_an.set_defaults(func=cmd_analyze_3nf)

    p_de = sub.add_parser("decompose-3nf", help="Decompose to 3NF (Part 2 Step 2)")
    add_fd_args(p_de)
    p_de.set_defaults(func=cmd_decompose_3nf)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
