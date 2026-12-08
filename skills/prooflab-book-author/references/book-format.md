# Book format and release requirements

## Manifest and catalog

Place `book.json` at the root of the book repository.

```json
{
  "schemaVersion": 1,
  "id": "formal-logic",
  "title": "Formal Logic",
  "description": "Construct proofs with implication, quantifiers, and equality.",
  "deck": "book.toml",
  "requires": []
}
```

IDs are lowercase, hyphen-separated identifiers. Keep a published ID stable through revisions. `deck` points to a relative TOML path in the same commit. Include `"runtime": "mathlib"` only when the book needs the app's Mathlib runtime. A prerequisite may also require Mathlib, which elevates the whole closure to that runtime. Books contain declarative data and ProofScript. Runtime selection uses the supported profile and its fixed imports. It does not authorize running a book's programs, scripts, dependencies, or custom imports.

The marketplace repository holds links to pinned book commits in its root `catalog.json`.

```json
{
  "schemaVersion": 1,
  "books": [
    {
      "id": "formal-logic",
      "repository": "owner/prooflab-formal-logic",
      "ref": "0123456789abcdef0123456789abcdef01234567"
    }
  ]
}
```

A catalog ID matches the linked book manifest. Update a catalog reference only after validating the target commit against the same dependency revisions a user will install. Each `requires` ID resolves within the same pinned catalog. The app visits prerequisites before their dependants and includes each book once, so a diamond dependency unifies at its shared book. An entry ID must be unique across that closure. Cycles, missing dependencies, and conflicting entry IDs are errors. Prefix generic names with a stable subject identifier to avoid collisions between independently authored books. Use the order in `requires` to express the intended reading order of sibling prerequisites.

A book may assume declarations supplied by its dependencies. Their definitions and proved library facts are available for use. A dependency's exercise theorem is available only after its proof is provided and verified. Mark the specific prerequisites in exercise guidance when a reader may need to complete one first. A book must declare a dependency on each prerequisite it actually assumes, directly or transitively. Avoid relying on a theorem from a neighboring book merely because a particular catalog flattens those books together.

## Deck entries

A deck is TOML with a nonempty `title` and at least one `[[entries]]` table. Each entry has a stable Lean-compatible `id` beginning with a letter, a readable `title`, a `kind`, and a human-readable `statement`. Use `section` for a chapter name. An optional `latex` renders the statement. Its math must agree with the Lean types, quantifiers, hypotheses, and conclusion.

| Kind or role | Fields and behavior |
| --- | --- |
| Definition | `kind = "definition"`, an explicit Lean `signature` and a `value`. Optional `notation` uses numbered placeholders like `$1` and `$2` for arguments. |
| Exercise | `kind = "theorem"` or `"proposition"`, a Lean `goal`, and learner-facing `guidance`. Use `variables` and `hypotheses` arrays of `{id, type}` records to supply ordered, explicitly typed binders. Leave the `proof` field absent or empty. |
| Checked library fact | `library = true` on a theorem or proposition. Include a complete ProofScript `proof`, `goal`, and documentation of its dependencies and arguments. Useful for definition equations and foundational lemmas supplied to readers. |
| Worked example | `worked = true` on a theorem or proposition. Include a complete ProofScript `proof` and `guidance` explaining its steps. |

Use a single role for each entry. A definition should describe inputs and result, especially where notation uses an order different from everyday speech. Theorem documentation can use `parameter_docs` for named binders, `usage` for a short ProofScript invocation, and `usage_note` to explain that example. Use `description` for short mathematical context and `guidance` for the learning sequence.

Lean definitions are available as `prooflab_<id>` inside terms. ProofScript cites definitions, theorems, and local hypotheses with `[id]`. Earlier declarations are visible where the checker permits them. A declaration can reuse an earlier dependency or a previous entry from the same book.

## Validation and solution evidence

Use Python 3.11 or newer and build `prooflab-check` from the matching ProofLab checkout with `cargo build -p prooflab-kernel --bin prooflab-check`. The default runtime uses the user's installed Lean. For Mathlib books, configure the app's matching Mathlib runtime as instructed in the ProofLab checkout. Use the same environment to run the validator and the app.

Write complete exercise solutions in separate local TOML files.

```toml
[solutions]
logic_apply_premise = '''
Apply [hPQ].
Use [hP].
'''
```

Supply solutions with repeated `--solutions` flags. Keep these files in a private authoring location or ignored inside the book checkout. Avoid placing a copy in learner-facing release assets or exercise guidance. The caller can compile and inspect the public deck without reading solution files. The checker wrapper keeps evidence separate and uses it only to prove the exercises and to validate their reuse further along the sequence.

`--structure-only` checks format, prerequisites, and conflicts. The full pass checks each selected statement with model translation disabled and requires `verified` for propositions and `definition` for definitions. Each solve must use the actual ProofScript accepted by the target kernel. Include both successful proofs and representative invalid prerequisites when testing language or dependency behavior.

After the full pass, inspect the book in the app with fresh learner progress. Verify that its definitions render as intended, the first problems need only the advertised knowledge, later references correctly explain when a proof is required, and closing a dependency exercise makes it available where expected.
