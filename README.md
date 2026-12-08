# ProofLab Book Authoring

An agent plugin and portable skill for writing ProofLab proposition books. It includes the book and marketplace formats, standards for worked examples and exercises, a starter book, and a validator that runs the ProofLab kernel.

## Install for your agent

From a project directory, install the shared skill with the Vercel `skills` CLI.

```sh
npx skills add mateusdcc/prooflab-book-authoring \
  --skill prooflab-book-author \
  --agent codex --agent antigravity --agent claude-code
```

Keep the agent flags for the apps you use. This repository is private, so authenticate GitHub access first. The CLI uses the configured repository credentials and can install from a local checkout too. See the [skills CLI installation and authentication reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md).

Ask your agent to “Use the ProofLab Book Author skill to draft and validate a book on metric spaces.” In Codex, the explicit skill name is `$prooflab-book-author`. In Antigravity and Claude Code, use `/prooflab-book-author` after skill installation.

The repository also has plugin manifests for use as a bundle.

- **Codex.** Run `codex plugin marketplace add mateusdcc/prooflab-book-authoring` and enable ProofLab Book Authoring from the ProofLab Authoring source. You can also run `codex plugin marketplace add .` from a local checkout. The repository includes a portable manifest and Codex compatibility metadata. [Codex plugin packaging and local testing](https://developers.openai.com/plugins/build/plugins)
- **Antigravity.** From a local checkout, run `agy plugin install .`. The IDE and App can load the installed skill from their workspace customization interface. [Antigravity plugin installation](https://antigravity.google/docs/plugins/)
- **Claude Code.** From a local checkout, run `claude --plugin-dir .` for one session. In plugin mode, call `/prooflab-book-authoring:prooflab-book-author`. [Claude Code plugin installation](https://code.claude.com/docs/en/plugins/create)

## Author a book

Start with the [book format](skills/prooflab-book-author/references/book-format.md) and [writing standards](skills/prooflab-book-author/references/pedagogy.md). The [starter directory](skills/prooflab-book-author/assets/starter/) contains a working example. Its solution file is test evidence for the toolkit. Keep actual exercise solutions separately.

The validator uses Python 3.11 or newer. Build `prooflab-check` from your ProofLab checkout, using the Lean runtime declared by the book. Validate the starter with the following commands.

```sh
skill=skills/prooflab-book-author
python3 "$skill/scripts/validate_book.py" "$skill/assets/starter" \
  --checker /path/to/prooflab-check \
  --solutions "$skill/assets/starter/author/sample-solutions.toml"
```

For books with prerequisites, pass one `--dependency` per local prerequisite repository. Use `--structure-only` for a format check while drafting. A release needs a full Lean pass over the book and its prerequisite closure.
