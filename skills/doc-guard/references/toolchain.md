---
doc_type: markdown
id: DOC-GUARD-TOOLCHAIN
owner: lora-sys
status: active
---

# Doc Guard tools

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
| check-jsonschema | 0.40.0 | JSON Schema command-line validation | https://github.com/python-jsonschema/check-jsonschema | PSF |
| Frictionless | 5.21.0 | Tabular data validation | https://github.com/frictionlessdata/frictionless-py | MIT |

## Local setup

```bash
npm ci --prefix "<doc-guard-dir>"
python3 -m pip install -r "<doc-guard-dir>/requirements.txt"
brew install vale lychee
(cd "<doc-guard-dir>" && vale sync)
```

## Audit

```bash
python3 "<doc-guard-dir>/scripts/check.py" --full --strict AGENTS.md README.md docs --format json
python3 "<doc-guard-dir>/scripts/check.py" --full docs/example.md --source sources/example.md --article-type report --format json
```

Run the commands from the project you want to check. Use `--strict` to fail if a required tool is missing. The JSON output lists each tool and its results.

## Calibration

- Vale ignores Markdown links because this repository uses link lists as navigation, not prose.
- Prose lint and Vale ignore `unslop-examples` blocks so rule catalogs can quote bad examples. proselint exclamation density is off because those examples otherwise distort document-level counts.
- Turn off Google and Microsoft heading capitalization for Chinese headings.
- Turn off Microsoft terms, avoid-list, plural, contraction, auto-hyphenation, and negative-number rules because they conflict with developer terminology such as agent, backend, auto-merge, command-line flags, and compact measurements.
- Turn off Google unit-spacing because repository prose uses ordinary spaces in mixed Chinese/English text.
- Turn off vale-ai-tells noun-string, em-dash, and double-hyphen rules because they report false positives in Chinese technical prose and Markdown. Command-line flags also trigger them. Naturable retains dash-density checks.
- AI-tells semicolon, tricolon, staccato, mic-drop, formal-register, forecasting, figurative-fire, and contrastive-formula rules remain enabled as warnings.
- Turn off markdownlint line length, heading punctuation, blockquote blank lines, bare URLs, strong style, and table pipe spacing. Keep structure and validity rules on.
- lychee runs offline and checks local targets.
- Compare the draft with the source to verify intent and exceptions. Ask the owner to resolve conflicts.
