# Writing a proposition sequence

Start with a mathematical path through the subject. Name the main objects and what readers will be able to derive. Break the book into chapters with a worked example near the first use of a new operator, then exercises that combine increasingly familiar steps. Keep a small collection of reusable facts only where readers need a starting point.

- **Give every proposition a purpose.** Introduce one conceptual move at a time, then combine moves. Record where each major ProofScript operator is introduced, practiced, and reused so a tutorial can cover the actual language without assuming unrelated arithmetic definitions.
- **Align the showpiece with the formal target.** Include assumptions, quantifier order, type restrictions, and denominators. A zero-divisor, empty-domain, or empty-index-set case can invalidate a plausible statement. Type-annotate overloaded literals, and distinguish a finite sum from an infinite series, convergence from a closed form, and `≤` from `<`.
- **Use mathematical rules when available.** Present a recursive definition through its checked base and successor equations and rewrite with the equation the reader sees. Use unfolding to teach reduction or to reveal a definition's mathematical content, such as the `∀ ε > 0` structure of a limit. Keep `Nat.rec` and implementation bookkeeping out of routine exercises.
- **Guide a choice.** Give a hint like “pick half the tolerance to bound each term” or “name the witness from the first hypothesis.” Save complete scripts for marked worked examples, supplied library facts, and separate author evidence. A useful pairing is a worked implication chain followed by an exercise where the reader chooses the intermediate fact.
- **Choose the right level of automation.** Use structural steps for connectives, witnesses, and major hypotheses. Let arithmetic solvers finish the residual algebra once the mathematical argument is visible. Explain why a method applies and provide the current expected goal when it might surprise the reader.
- **Keep the proof reusable.** Name facts for their mathematical meaning, explain ordered arguments, and make required earlier exercises discoverable. Prefer small derivations over declarations with unnecessary hypotheses or ties to unrelated sections.

## Review checklist

1. Read the rendered statement and the machine statement side by side. Every parameter and hypothesis should have a visible role.
2. Complete the book with the supplied references and actual ProofScript under the declared runtime. Disable model translation for the release check.
3. Test “new book, blank exercises” in the app and use the first few hints as a learner. Look for leaked answers, duplicated prerequisites, and unexplained notation or proof operations.
4. Keep the entry IDs stable when changing prose. When a theorem's meaning or audience prerequisites change, check dependent books at their intended published revisions.
