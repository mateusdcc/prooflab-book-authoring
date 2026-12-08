#!/usr/bin/env python3
"""Validate ProofLab book structure and run the real checker with private evidence."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tomllib

BOOK_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ENTRY_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+\Z")
COMMIT = re.compile(r"[a-f0-9]{40}\Z")
DECK_LIMIT = 1_048_576
PROOF_LIMIT = 65_536


class BookError(Exception):
    """An invalid book, dependency, or verification result."""


@dataclass(frozen=True)
class Book:
    id: str
    title: str
    requires: tuple[str, ...]
    mathlib: bool
    entries: tuple[dict, ...]


def required_text(table: dict, key: str, context: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BookError(f"{context}: {key} must be nonempty text.")
    return value


def require_schema(data: object, path: Path) -> dict:
    if not isinstance(data, dict) or type(data.get("schemaVersion")) is not int or data["schemaVersion"] != 1:
        raise BookError(f"{path}: supported schemaVersion is 1.")
    return data


def parse_book_id(value: object, context: str) -> str:
    if not isinstance(value, str) or len(value) > 64 or not BOOK_ID.fullmatch(value):
        raise BookError(f"{context}: expected a lowercase book ID separated by hyphens.")
    return value


def read_book(root: Path) -> Book:
    manifest_path = root / "book.json"
    manifest = require_schema(json.loads(manifest_path.read_text()), manifest_path)
    book_id = parse_book_id(manifest.get("id"), str(manifest_path))
    title = required_text(manifest, "title", book_id)
    required_text(manifest, "description", book_id)
    deck_value = required_text(manifest, "deck", book_id)
    deck_name = PurePosixPath(deck_value)
    if (
        deck_name.is_absolute()
        or deck_name.suffix != ".toml"
        or "\\" in deck_value
        or any(part in ("", ".", "..") for part in deck_value.split("/"))
    ):
        raise BookError(f"{book_id}: deck must be a relative TOML path in the book.")
    deck_path = (root / deck_name).resolve()
    if not deck_path.is_relative_to(root.resolve()):
        raise BookError(f"{book_id}: the deck path escapes the book directory.")
    if deck_path.stat().st_size > DECK_LIMIT:
        raise BookError(f"{book_id}: deck exceeds the app's 1 MiB size limit.")
    requires = manifest.get("requires")
    if not isinstance(requires, list):
        raise BookError(f"{book_id}: requires must list prerequisite book IDs.")
    dependencies = tuple(parse_book_id(item, f"{book_id} prerequisite") for item in requires)
    if len(set(dependencies)) != len(dependencies):
        raise BookError(f"{book_id}: a prerequisite appears more than once.")
    runtime = manifest.get("runtime")
    if runtime not in (None, "mathlib"):
        raise BookError(f"{book_id}: runtime must be omitted or set to mathlib.")
    with deck_path.open("rb") as source:
        deck = tomllib.load(source)
    required_text(deck, "title", book_id)
    entries = deck.get("entries")
    if not isinstance(entries, list) or not entries:
        raise BookError(f"{book_id}: deck needs at least one [[entries]] table.")
    for entry in entries:
        validate_entry(entry, book_id)
    return Book(book_id, title, dependencies, runtime == "mathlib", tuple(entries))


def validate_entry(entry: object, book_id: str) -> None:
    if not isinstance(entry, dict):
        raise BookError(f"{book_id}: each entry needs its own [[entries]] table.")
    entry_id = required_text(entry, "id", book_id)
    context = f"{book_id}/{entry_id}"
    if not ENTRY_ID.fullmatch(entry_id):
        raise BookError(f"{context}: invalid entry ID.")
    required_text(entry, "title", context)
    required_text(entry, "statement", context)
    for key in ("section", "description", "guidance", "latex", "notation", "usage", "usage_note", "proof"):
        if key in entry and not isinstance(entry[key], str):
            raise BookError(f"{context}: {key} must be text.")
    notes = entry.get("parameter_docs", {})
    if not isinstance(notes, dict) or any(not isinstance(note, str) for note in notes.values()):
        raise BookError(f"{context}: parameter_docs must map names to text.")
    for key in ("worked", "library"):
        if key in entry and type(entry[key]) is not bool:
            raise BookError(f"{context}: {key} must be a boolean.")
    kind = entry.get("kind")
    worked = entry.get("worked", False)
    library = entry.get("library", False)
    proof = entry.get("proof", "").strip()
    if kind == "definition":
        required_text(entry, "signature", context)
        required_text(entry, "value", context)
        if worked or library or proof:
            raise BookError(f"{context}: definitions have no proof role.")
        return
    if kind not in ("theorem", "proposition"):
        raise BookError(f"{context}: use definition, theorem, or proposition as the kind.")
    if "notation" in entry:
        raise BookError(f"{context}: notation belongs on definitions.")
    required_text(entry, "goal", context)
    binders = set()
    for key in ("variables", "hypotheses"):
        group = entry.get(key, [])
        if not isinstance(group, list) or any(not isinstance(binder, dict) for binder in group):
            raise BookError(f"{context}: {key} must contain tables with id and type.")
        for binder in group:
            binder_id = required_text(binder, "id", context)
            required_text(binder, "type", context)
            if not ENTRY_ID.fullmatch(binder_id) or binder_id in binders:
                raise BookError(f"{context}: invalid or repeated binder {binder_id}.")
            binders.add(binder_id)
    if set(notes) - binders:
        raise BookError(f"{context}: parameter_docs names a missing binder.")
    if worked and library:
        raise BookError(f"{context}: choose a worked example or a library fact.")
    if worked or not library:
        required_text(entry, "guidance", context)
    if worked or library:
        required_text(entry, "proof", context)
    elif proof:
        raise BookError(f"{context}: an exercise proof belongs in a separate evidence file.")
    if len(proof.encode()) > PROOF_LIMIT:
        raise BookError(f"{context}: proof exceeds the checker's 64 KiB limit.")


def read_catalog(path: Path) -> set[str]:
    data = require_schema(json.loads(path.read_text()), path)
    entries = data.get("books")
    if not isinstance(entries, list):
        raise BookError(f"{path}: books must be an array of pinned repositories.")
    ids = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise BookError(f"{path}: expected a book link object.")
        book_id = parse_book_id(entry.get("id"), str(path))
        repo = required_text(entry, "repository", book_id)
        commit = required_text(entry, "ref", book_id)
        if not REPOSITORY.fullmatch(repo) or repo.split("/")[1] in (".", ".."):
            raise BookError(f"{book_id}: repository must be a GitHub owner/name.")
        if not COMMIT.fullmatch(commit):
            raise BookError(f"{book_id}: ref must be a 40-character Git commit SHA.")
        if book_id in ids:
            raise BookError(f"{path}: duplicate catalog ID {book_id}.")
        ids.add(book_id)
    return ids


def closure(book_id: str, books: dict[str, Book]) -> list[Book]:
    ordered: list[Book] = []
    active: list[str] = []
    seen: set[str] = set()

    def visit(current: str) -> None:
        if current in active:
            raise BookError("Dependency cycle: " + " → ".join([*active, current]))
        if current in seen:
            return
        if current not in books:
            raise BookError(f"{active[-1]} needs {current}; supply its root with --dependency.")
        active.append(current)
        book = books[current]
        for required in book.requires:
            visit(required)
        active.pop()
        seen.add(current)
        ordered.append(book)

    visit(book_id)
    return ordered


def closure_entries(books: list[Book]) -> list[dict]:
    by_id = {}
    entries = []
    for book in books:
        for entry in book.entries:
            entry_id = entry["id"]
            if entry_id in by_id:
                raise BookError(f"Entry ID {entry_id} appears in both {by_id[entry_id]} and {book.id}.")
            by_id[entry_id] = book.id
            entries.append(entry)
    return entries


def read_solutions(paths: list[Path]) -> dict[str, str]:
    result = {}
    for path in paths:
        with path.open("rb") as source:
            data = tomllib.load(source)
        solutions = data.get("solutions")
        if not isinstance(solutions, dict):
            raise BookError(f"{path}: expected a [solutions] table.")
        for entry_id in solutions:
            proof = required_text(solutions, entry_id, str(path))
            if not ENTRY_ID.fullmatch(entry_id) or entry_id in result:
                raise BookError(f"{path}: invalid or repeated evidence ID {entry_id}.")
            if len(proof.encode()) > PROOF_LIMIT:
                raise BookError(f"{path}: evidence for {entry_id} exceeds 64 KiB.")
            result[entry_id] = proof
    return result


def toml_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int) or (isinstance(value, float) and math.isfinite(value)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(map(toml_value, value)) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{toml_value(key)} = {toml_value(item)}" for key, item in value.items()) + " }"
    raise BookError(f"Unsupported TOML data type {type(value).__name__}.")


def flattened_deck(books: list[Book]) -> str:
    lines = [f"title = {toml_value(books[-1].title)}"]
    if any(book.mathlib for book in books):
        lines.append('runtime = "mathlib"')
    for entry in closure_entries(books):
        lines.append("\n[[entries]]")
        lines.extend(f"{toml_value(key)} = {toml_value(value)}" for key, value in entry.items())
    flattened = "\n".join(lines) + "\n"
    if len(flattened.encode()) > DECK_LIMIT:
        raise BookError(f"{books[-1].id}: merged deck exceeds the app's 1 MiB limit.")
    return flattened


def verify(checker: str, books: dict[str, Book], ordered: list[Book], evidence: dict[str, str]) -> int:
    entries = closure_entries(ordered)
    exercises = {
        entry["id"] for entry in entries
        if entry["kind"] != "definition" and not (entry.get("worked") or entry.get("library"))
    }
    missing = sorted(exercises - evidence.keys())
    unexpected = sorted(evidence.keys() - exercises)
    if missing:
        raise BookError("Missing private solution evidence for " + ", ".join(missing) + ".")
    if unexpected:
        raise BookError("Evidence names unknown or supplied entries: " + ", ".join(unexpected) + ".")
    verified = {}
    for book in ordered:
        scoped_books = closure(book.id, books)
        deck = flattened_deck(scoped_books)
        scope_ids = {entry["id"] for entry in closure_entries(scoped_books)}
        available = {entry_id: proof for entry_id, proof in verified.items() if entry_id in scope_ids}
        for entry in book.entries:
            entry_id = entry["id"]
            proof = evidence.get(entry_id, entry.get("proof", ""))
            request = {"deck": deck, "active": entry_id, "proof": proof, "proofs": available,
                       "use_model": False, "trace_steps": False}
            check = subprocess.run(
                [checker], input=json.dumps(request), capture_output=True, text=True, timeout=45, check=True,
            )
            result = json.loads(check.stdout)
            expected = "definition" if entry["kind"] == "definition" else "verified"
            if result.get("status") != expected:
                lines = [f"{book.id}/{entry_id}: expected {expected}; got {result.get('status')}."]
                for diagnostic in result.get("diagnostics", []):
                    lines.append(f"  Line {diagnostic.get('line', '?')}: {diagnostic.get('message', '')}")
                raise BookError("\n".join(lines))
            if expected == "verified":
                available[entry_id] = proof
                verified[entry_id] = proof
    return len(entries)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", type=Path, help="Book repository root.")
    parser.add_argument("--dependency", type=Path, action="append", default=[], help="Prerequisite root. Repeat as needed.")
    parser.add_argument("--solutions", type=Path, action="append", default=[], help="Local solution evidence TOML. Repeat as needed.")
    parser.add_argument("--catalog", type=Path, help="Validate all used IDs against a pinned catalog file.")
    parser.add_argument("--checker", default="prooflab-check", help="Path to the ProofLab checker executable.")
    parser.add_argument("--structure-only", action="store_true", help="Validate structure without invoking Lean.")
    args = parser.parse_args()
    try:
        books = {}
        root = read_book(args.book)
        books[root.id] = root
        for dependency_path in args.dependency:
            dependency = read_book(dependency_path)
            if dependency.id in books:
                raise BookError(f"Multiple local roots claim book ID {dependency.id}.")
            books[dependency.id] = dependency
        ordered = closure(root.id, books)
        if len(ordered) != len(books):
            extra = sorted(books.keys() - {book.id for book in ordered})
            raise BookError("Unrelated --dependency roots: " + ", ".join(extra) + ".")
        if args.catalog:
            missing = books.keys() - read_catalog(args.catalog)
            if missing:
                raise BookError("Catalog is missing book IDs: " + ", ".join(sorted(missing)) + ".")
        flattened_deck(ordered)
        if args.structure_only:
            print(f"Structure valid: {root.id}, {len(ordered) - 1} prerequisite book(s).")
        else:
            checker = str(Path(args.checker).resolve()) if "/" in args.checker else args.checker
            count = verify(checker, books, ordered, read_solutions(args.solutions))
            print(f"Lean verified {count} entries in {len(ordered)} book(s).")
        return 0
    except (BookError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
