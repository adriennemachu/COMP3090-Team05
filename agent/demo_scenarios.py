"""Built-in Demo Mode scenarios — no LLM API key required."""

from __future__ import annotations

from .models import Attribute, Entity, ERModel, Relationship

UNIVERSITY_LIBRARY_REQUIREMENTS = """
Design a database for a university library system.

Requirements:
- The library stores information about books. Each book has an ISBN, title,
  publication year, and publisher name.
- Authors write books. Each author has an author ID, name, and nationality.
  A book may have multiple authors, and an author may write multiple books.
- Members borrow books. Each member has a member ID, name, email, and
  membership date.
- Each loan records which member borrowed which book copy, the loan date,
  and the due date. A book may be borrowed by many members over time, and
  a member may borrow many books.
- Each book belongs to one category (category ID and category name).
""".strip()


def university_library_er_model() -> ERModel:
    """Canonical Demo Mode E-R model matching the university library example."""
    book = Entity(
        name="Book",
        attributes=[
            Attribute("ISBN", "VARCHAR2(20)", is_key=True),
            Attribute("Title", "VARCHAR2(200)"),
            Attribute("PubYear", "NUMBER(4)"),
            Attribute("Publisher", "VARCHAR2(100)"),
        ],
        primary_key=["ISBN"],
    )
    author = Entity(
        name="Author",
        attributes=[
            Attribute("AuthorID", "NUMBER", is_key=True),
            Attribute("Name", "VARCHAR2(100)"),
            Attribute("Nationality", "VARCHAR2(50)"),
        ],
        primary_key=["AuthorID"],
    )
    member = Entity(
        name="Member",
        attributes=[
            Attribute("MemberID", "NUMBER", is_key=True),
            Attribute("Name", "VARCHAR2(100)"),
            Attribute("Email", "VARCHAR2(150)"),
            Attribute("MembershipDate", "DATE"),
        ],
        primary_key=["MemberID"],
    )
    category = Entity(
        name="Category",
        attributes=[
            Attribute("CategoryID", "NUMBER", is_key=True),
            Attribute("CategoryName", "VARCHAR2(100)"),
        ],
        primary_key=["CategoryID"],
    )

    writes = Relationship(
        name="Writes",
        entities=["Author", "Book"],
        cardinality="N:M",
        description="Authors write books (many-to-many).",
    )
    borrows = Relationship(
        name="Borrows",
        entities=["Member", "Book"],
        cardinality="N:M",
        attributes=[
            Attribute("LoanDate", "DATE"),
            Attribute("DueDate", "DATE"),
        ],
        description="Members borrow books; loan attributes on the relationship.",
    )
    belongs_to = Relationship(
        name="BelongsTo",
        entities=["Book", "Category"],
        cardinality="N:1",
        description="Each book belongs to one category.",
    )

    return ERModel(
        name="UniversityLibrary",
        entities=[book, author, member, category],
        relationships=[writes, borrows, belongs_to],
        notes="Demo Mode scenario: university library (no LLM call).",
    )


DEMO_SCENARIOS = {
    "university_library": {
        "requirements": UNIVERSITY_LIBRARY_REQUIREMENTS,
        "er_factory": university_library_er_model,
    }
}
