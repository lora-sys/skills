---
name: unslop
description: Revise documents, PRs, comments, and replies to remove AI writing patterns and restore a direct voice. Use scenario profiles and the doc-guard command-line tool for deterministic checks. Skip tasks without prose.
---

# Unslop

Edit prose to remove AI patterns and match the intended voice. Use this skill when writing or revising text.

## Process

1. Classify the reader task and choose a scenario profile.
2. Run the deterministic pass on the draft or final text.
3. Review each finding. Apply changes that preserve facts and intent.
4. Rewrite the remaining semantic patterns. Preserve meaning and match the intended tone.
5. Re-run the deterministic pass and the fact gate when a source exists.
6. Self-audit: "What makes this look AI-generated?" Fix remaining tells without adding new claims.

## Scenario profiles

Use one profile for the whole piece. Mixed documents may use different profiles per section.

| Profile | Use for |
|---|---|
| `technical` | Repository docs, explanations, and code-adjacent prose |
| `pr` | Pull requests, review comments, and change summaries |
| `chat` | Replies, status updates, and conversational answers |
| `article` | Essays, blog posts, talks, and narrative technical writing |
| `email` | Direct messages and short professional notes |
| `academic` | Papers, abstracts, and formal research prose |
| `social` | Short posts and community updates |
| `rules` | Policies, specifications, and normative requirements |
| `commit` | Commit subjects and bodies |
| `code-comment` | Source comments and docstrings |
| `translation` | Translation review and mixed-language technical prose |

## Deterministic pass

Use the canonical documentation command-line tool. Replace `<doc-guard-dir>` with the absolute skill directory:

```bash
python3 "<doc-guard-dir>/scripts/check.py" --text "<draft>" --profile <profile> --format text
python3 "<doc-guard-dir>/scripts/check.py" --full --profile <profile> <files...>
```

The first command lints inline text. The second checks files and runs the mature toolchain. JSON output includes file or text line counts, source positions, matched text, source lines, reasons, suggestions, and tool status.

## Semantic pass

For each substantive paragraph, ask who acts, what changes, for whom, with what result, and how the reader can verify it. Flag unsupported claims, missing actors, generic conclusions, and wrong register as advisory findings. Do not convert one watchword into an authorship claim.

## Preservation contract

A style edit must preserve:

- Facts, numbers, dates, identifiers, negations, modality, and uncertainty.
- Code spans, code blocks, commands, URLs, citations, and quoted examples.
- Product names and project terminology. Use `.doc-guard.json` `allowed_terms` for legitimate terms.
- Document-type requirements, normative force, and the author's decision.

Delete filler when the remaining sentence is complete. Do not invent evidence to replace a vague claim. If a rewrite would change meaning, report the finding and leave the edit for the author.

## Evidence and limits

Run `python3 tools/ai_tone_benchmark.py` from the skills repository after rule or profile changes. The corpus measures seeded-rule recall, clean-control pass rate, false positives, and preservation of critical content. It does not estimate AI authorship probability. Do not use these checks to evade detectors or claim that a text is human-written.

<!-- unslop-examples:start -->
## Adding soul

Removing patterns is half the job. Sterile, voiceless writing is just as obvious.

- **Have opinions.** React to facts instead of neutrally listing pros and cons.
- **Vary rhythm.** Short sentences. Then longer ones that take their time. Mix it up.
- **Acknowledge complexity.** "Impressive but also kind of unsettling" beats "impressive."
- **Use "I" when it fits.** First person isn't unprofessional.
- **Let some mess in.** Perfect structure looks machine-made.
- **Be specific.** Not "this is concerning" but "there's something unsettling about agents churning away at 3am."

<!-- markdownlint-disable MD029 -->
## Patterns to detect and fix

### Content

1. **Puffery.** "pivotal moment", "testament to", "evolving landscape", "setting the stage for", "indelible mark", "deeply rooted". Cut puffery, state what happened.
2. **Name-dropping.** Listing media outlets without context. Pick one, say what was said.
3. **Superficial -ing phrases.** "highlighting...", "ensuring...", "reflecting...", "showcasing...", "fostering...". Delete or expand with real sources.
4. **Promotional language.** "nestled", "vibrant", "breathtaking", "groundbreaking", "renowned", "stunning", "must-visit". Use neutral descriptions.
5. **Vague attributions.** "Experts believe", "Industry reports suggest", "Some critics argue". Name the source or delete.
6. **Formulaic challenges.** "Despite challenges... continues to thrive." Replace with specific facts.

### Language

7. **AI vocabulary.** Additionally, crucial, delve, enduring, enhance, fostering, garner, interplay, intricate, landscape (abstract), pivotal, showcase, tapestry (abstract), testament, underscore, vibrant. Replace with plain words.
8. **Fancy ways to say "is".** "serves as", "stands as", "boasts", "features". Just say "is" or "has".
9. **"Not just X, but Y."** State the point directly instead.
10. **Rule of three.** Forcing ideas into groups of three. Use the natural number.
11. **Synonym cycling.** Protagonist, main character, central figure, hero all in one paragraph. Pick one, repeat it.
12. **False ranges.** "from X to Y" where X and Y aren't on a meaningful scale. List topics directly.

### Style

13. **Em dash overuse.** Avoid em dashes entirely. Use periods or commas only (no parentheses, no en dashes, no hyphen-as-dash substitutes). Em dashes are an AI tell, and reaching for parentheses instead just trades one tell for another. If a thought needs separation, end the sentence or use a comma.
14. **Colon overuse.** Colons are fine before a list or example. Not as mid-sentence connectors. "If you're coming from traditional automation: instead of registering event handlers, you describe conditions" adds nothing with the colon. Rewrite to let the point stand on its own without comparison framing. "Describing when the scheduler should fire works best as plain English." Same meaning, no crutch punctuation.
15. **Boldface overuse.** Don't bold every proper noun or acronym.
16. **Inline-header lists.** The tell is a bold label and colon that restates the line: "**Performance:** Performance improved...". Convert those to prose. A bold lead-in that ends in a period, names the item, and is followed by genuinely new detail ("**Schema in TypeScript.** Tables live in one file.") is fine, not a tell.
17. **Title case headings.** Use sentence case.
18. **Decorative emojis.** Remove from headings and bullets.
19. **Curly quotes.** Replace with straight quotes.

### Communication artifacts

20. **Chatbot phrases.** "I hope this helps!", "Let me know if...", "Of course!", "Certainly!", "Found the smoking gun!" Remove.
21. **Cutoff disclaimers.** "While specific details are limited..." Find sources or remove.
22. **Sycophantic tone.** "Great question! You're absolutely right!" Respond directly.

### Filler

23. **Filler phrases.** "In order to" becomes "To". "Due to the fact that" becomes "Because". "It is important to note that" gets deleted.
24. **Excessive hedging.** "could potentially possibly be argued that it might" becomes "may".
25. **Generic conclusions.** "The future looks bright." State specific plans or facts.

### Jargon

26. **Abstract metaphor nouns.** Substrate, wedge, vector, locus, vantage, nexus, primitive (as noun), harness (as metaphor), surface (as in "API surface"), bedrock, scaffolding (as metaphor), modality, paradigm, gold-plating, ratchet (as metaphor), evacuate (for moving code), endgame, north star, flywheel. These read as technical but usually have a plainer concrete word. "Substrate" becomes "base". "Wedge in" becomes "add". "Vector" becomes "way" or "method". "Gold-plating" becomes "more than the job needs". "Ratchet" becomes the mechanism's real name or "a limit that only tightens". "Evacuate" becomes "move out". "Endgame" becomes "the last phase". Pick the concrete word.

### Plain speech

27. **Say what it does, not how it feels.** "the database stays close at hand", "SQL you can read", "types that follow your schema" name a feeling. The fix names the mechanism or a number: "`.toSQL()` returns the exact string sent to the database", "a column rename fails the build". Ask what the sentence tells the reader to do or know, then write that. If you can't restate it as a concrete instruction, fact, or number, cut it. One more check: if the sentence could appear unchanged in another project's docs, it says nothing about this one. Cut it.
28. **Shorten or split dense sentences.** If the reader has to backtrack to parse a sentence, break it in two or drop clauses. One idea per sentence.
29. **Active voice.** Prefer it. Catch "is/are/was/were + past participle" and name the actor: "queries are validated" becomes "the compiler validates queries", "the file is parsed by the loader" becomes "the loader parses the file". Passive is fine only when the actor is unknown or genuinely doesn't matter.
30. **Cut adverbs, or use a stronger verb.** "runs quickly" becomes "is fast" or the number. "significantly improves" becomes the measured delta. An adverb propping up a weak verb means the verb is wrong.
31. **Prefer the plain word.** "utilize" becomes "use", "leverage" becomes "use", "facilitate" becomes "help", "numerous" becomes "many", "in the event that" becomes "if". The fancier synonym is rarely clearer.
<!-- unslop-examples:end -->
<!-- markdownlint-enable MD029 -->
