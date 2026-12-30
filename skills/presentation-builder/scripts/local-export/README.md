# Export slides to PowerPoint

The [Python exporter](../export_pptx.py) calls [export-pptd.mjs](export-pptd.mjs) by default. The script loads the same WASM file as the [local editor](../../editor/README.md). It resolves the path relative to the script.

To run the exporter directly, use Node.js 18 or later. Install `yaml`, `js-yaml`, or Python with PyYAML to read the project. Run this command from the skill directory:

```bash
node scripts/local-export/export-pptd.mjs /path/to/project -o out.pptx --no-sign
```

Use `--wasm PATH` to select a different file for one export.
