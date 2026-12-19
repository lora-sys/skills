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
| check-jsonschema | 0.40.0 | JSON Schema command-line validation | https://github.com/python-jsonschema/check-jsonschema | PSF |
| Frictionless | 5.21.0 | Tabular data validation | https://github.com/frictionlessdata/frictionless-py | MIT |

## Local setup

```bash
npm install --prefix "<doc-studio-dir>"
python3 -m pip install -r "<doc-studio-dir>/requirements.txt"
brew install vale lychee
cd "<doc-studio-dir>" && vale sync
```

## Audit

```bash
python3 "<doc-guard-dir>/scripts/check.py" --full --strict AGENTS.md README.md docs --format json
python3 "<doc-guard-dir>/scripts/check.py" --full docs/example.md --source sources/example.md --article-type report --format json
```

统一入口按文件输出总行数、位置、命中词、原因和建议。prose 规则目录是 `assets/banned-expressions.json`，由固定版本的 Naturable packs 生成；`--article-type` 校验必需章节、本地图片、alt text 和 source fact gate。底层适配脚本只由该入口调用，不再作为独立交付命令。

The unified entry point runs `doc-guard`, markdownlint, Vale, lychee, check-jsonschema, and Frictionless when the relevant inputs and tools are available. It reports missing tools as skipped. `--profile` selects scenario rules from `doc-guard/assets/ai-style/profiles.json`. `--text` applies the same prose engine to inline drafts. Rule changes must pass `tools/sync_ai_style_catalog.py --check` and `tools/ai_tone_benchmark.py`.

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
- Tool findings are deterministic signals. They do not replace the semantic rubric or human approval.
