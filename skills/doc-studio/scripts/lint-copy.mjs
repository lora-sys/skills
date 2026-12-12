#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { extname, join, relative, resolve } from "node:path";

const root = resolve(import.meta.dirname, "../../..");
const skill = resolve(import.meta.dirname, "..");
const guard = resolve(skill, "../doc-guard/scripts/check.py");
const catalog = JSON.parse(readFileSync(join(skill, "assets/banned-expressions.json"), "utf8"));
const rules = new Map();
for (const items of Object.values(catalog.languages)) {
  for (const item of items) rules.set(item.id, item);
}

function collect(paths) {
  const result = [];
  for (const input of paths) {
    const path = resolve(root, input);
    if (!existsSync(path)) continue;
    const stat = statSync(path);
    if (stat.isDirectory()) {
      for (const entry of readdirSync(path)) collect([join(path, entry)]);
    } else if ([".md", ".txt", ""].includes(extname(path))) {
      result.push(path);
    }
  }
  return [...new Set(result)];
}

function render(item, json) {
  const ruleId = item.rule.startsWith("prose.") ? item.rule.slice(6) : "";
  const rule = rules.get(ruleId);
  const file = relative(root, item.path) || item.path;
  const location = `${file}${item.line ? `:${item.line}` : ""}`;
  if (json) {
    return { ...item, file, phrase: rule?.example || "", reason: rule?.reason || "", suggestion: rule?.suggestion || "", match_type: rule?.match_type || "direct" };
  }
  const phrase = rule?.example ? ` [${rule.example}]` : rule?.match_type === "heuristic" ? " [heuristic]" : "";
  const lines = [`${location}: ${item.severity} [${item.rule}]${phrase} ${item.message}`];
  if (rule?.reason) lines.push(`  原因: ${rule.reason}`);
  if (rule?.suggestion) lines.push(`  建议: ${rule.suggestion}`);
  return lines.join("\n");
}

const args = process.argv.slice(2);
const json = args.includes("--json");
const paths = args.filter((arg) => arg !== "--json");
const files = collect(paths.length ? paths : ["AGENTS.md", "README.md", "docs"]);
if (!files.length) {
  console.log("lint:copy: no Markdown files");
  process.exit(0);
}
const completed = spawnSync("python3", [guard, ...files, "--format", "json"], { cwd: root, encoding: "utf8" });
if (completed.status !== 0 && !completed.stdout) {
  console.error(completed.stderr || "doc-guard failed");
  process.exit(1);
}
const payload = JSON.parse(completed.stdout);
const findings = payload.findings.map((item) => render(item, json));
if (json) {
  console.log(JSON.stringify({ summary: payload.summary, findings }, null, 2));
} else {
  for (const finding of findings) console.log(finding);
  console.log(`lint:copy: ${findings.length} finding(s)`);
}
process.exit(payload.summary.failures > 0 ? 1 : 0);
