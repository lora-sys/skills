# Mature toolchain

`doc-studio` uses established tools instead of reimplementing their rules.

| Tool | Version | Purpose | Source | License |
|---|---:|---|---|---|
| markdownlint-cli2 | 0.24.2 | Markdown structure and formatting | https://github.com/DavidAnson/markdownlint-cli2 | MIT |
| Vale | 3.31.0 | Prose style and terminology | https://github.com/vale-cli/vale | MIT |
| Google style for Vale | 0.7.3 | Developer documentation style | https://github.com/vale-cli/Google | MIT |
| Microsoft style for Vale | 0.15.3 | Terminology, voice, and procedure writing | https://github.com/vale-cli/Microsoft | MIT |
| write-good for Vale | 0.5.2 | Wordiness and plain-language checks | https://github.com/vale-cli/write-good | MIT |
| proselint for Vale | 0.4.2 | Cliches, corporate speak, and prose defects | https://github.com/vale-cli/proselint | MIT |
| vale-ai-tells | 1.37.0 | AI vocabulary and structural tells | https://github.com/tbhb/vale-ai-tells | MIT |
| lychee | 0.24.2 | Offline local-link validation | https://github.com/lycheeverse/lychee | Apache-2.0 |
| check-jsonschema | 0.40.0 | JSON Schema CLI validation | https://github.com/python-jsonschema/check-jsonschema | PSF |
| Frictionless | 5.21.0 | Tabular data validation | https://github.com/frictionlessdata/frictionless-py | MIT |

## Local setup

```bash
npm install --prefix skills/doc-studio
python3 -m pip install -r skills/doc-studio/requirements.txt
brew install vale lychee
cd skills/doc-studio && vale sync
```

## Audit

```bash
python3 skills/doc-studio/scripts/audit.py --strict AGENTS.md README.md docs --format json
npm --prefix skills/doc-studio run lint:copy -- AGENTS.md README.md docs
npm --prefix skills/doc-studio run check:articles -- docs/example.md --source sources/example.md --type report
```

`lint:copy` reports file, line, rule, matched example, reason, and rewrite suggestion. Its visible rule catalog is `assets/banned-expressions.json`, generated from the pinned Naturable packs. `check:articles` verifies required headings, local images, alt text, and source fact preservation.

The audit runs `doc-guard`, markdownlint, Vale, lychee, check-jsonschema, and Frictionless when the relevant inputs and tools are available. Missing tools are reported as skipped, not silently ignored.

## Calibration

- Vale ignores Markdown links because this repository uses link lists as navigation, not prose.
- Google and Microsoft heading capitalization are disabled for Chinese headings.
- Microsoft terms, avoid-list, plural, contraction, auto-hyphenation, and negative-number rules are disabled because they conflict with developer terminology such as agent, backend, auto-merge, CLI flags, and compact measurements.
- Google unit-spacing is disabled because repository prose uses ordinary spaces in mixed Chinese/English text.
- vale-ai-tells noun-string, em-dash, and double-hyphen rules are disabled because they misfire on Chinese technical prose, Markdown tables, and CLI flags. Naturable retains dash-density checks.
- AI-tells semicolon, tricolon, staccato, mic-drop, formal-register, forecasting, figurative-fire, and contrastive-formula rules remain enabled as warnings.
- markdownlint line length, heading punctuation, blockquote blank lines, bare URLs, strong style, and table pipe spacing are disabled; structure and validity rules remain enabled.
- lychee runs offline and checks local targets only.
- Tool findings are deterministic signals. They do not replace the semantic rubric or human approval.
