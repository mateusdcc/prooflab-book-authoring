---
name: prooflab-book-author
description: Create, review, and validate ProofLab proposition books for the GitHub marketplace. Use when designing a new book, adding its definitions or exercises, choosing prerequisites, adding worked proofs, or preparing a book for publication.
---

# Author a ProofLab book

1. Establish what a reader can already prove, what they should learn, and the minimum set of prerequisite books. Decide whether the sequence needs Lean core or the project's Mathlib runtime. Inspect those books and the current ProofLab keyword and method reference before drafting.
2. Read [Book format and release requirements](references/book-format.md). For a fresh book, copy [the starter](assets/starter/) into the book repository and replace the sample files. Keep immutable entry IDs and list dependencies by marketplace book ID.
3. Arrange definitions and verified reusable facts before the exercises that use them. Read [Writing a proposition sequence](references/pedagogy.md) for exercise design and review. Write each solution while drafting so statements, hypotheses, and exposed rules can be checked against the actual kernel.
4. Validate using the packaged checker wrapper. Use explicit proof evidence and pinned local copies of all prerequisites. A structural pass is useful while drafting. A book is ready only after the ProofLab kernel checks every definition and a complete proof of every exercise.

```sh
python3 scripts/validate_book.py /path/to/book --structure-only

python3 scripts/validate_book.py /path/to/book \
  --checker /path/to/prooflab-check \
  --dependency /path/to/prerequisite \
  --solutions /path/to/private-solutions.toml
```

Resolve the path to `scripts/validate_book.py` relative to this installed skill. Repeat `--dependency` for each prerequisite in the closure and `--solutions` for additional local evidence files. Pass `--catalog /path/to/catalog.json` to check that local book IDs are listed in the desired catalog.

Use the user's chosen repository, audience, and publication permissions. A catalog entry should point to a verified commit. Obtain any additional authorization required to publish or update a remote. If the kernel cannot express a required proof step, verify the gap with a minimal example and report it or implement a narrowly scoped language extension in the app repository when authorized.
