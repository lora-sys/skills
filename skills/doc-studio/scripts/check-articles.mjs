#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { basename, dirname, extname, relative, resolve } from "node:path";

let root = resolve(import.meta.dirname, "../../..");
const skill = resolve(import.meta.dirname, "..");
const factGate = resolve(skill, "../doc-guard/scripts/fact_gate.py");
const contracts = {
  prd: ["Problem", "Goals", "Non-goals", "Acceptance criteria"],
  adr: ["Context", "Decision", "Consequences"],
  plan: ["Goal", "Scope", "Steps", "Verification"],
  report: ["Result", "Method", "Evidence", "Limitations"],
  rules: ["Scope", "Rule", "Exceptions", "Enforcement"],
};

const args = process.argv.slice(2);
let explicitSource = "";
let explicitType = "";
let allowNoSource = false;
let skipFactGate = false;
let outputFormat = "text";
const paths = [];
for (let index = 0; index < args.length; index += 1) {
  const arg = args[index];
  if (arg === "--source") {
    explicitSource = args[++index] || "";
    continue;
  }
  if (arg === "--type") {
    explicitType = args[++index] || "";
    continue;
  }
  if (arg === "--allow-no-source") {
    allowNoSource = true;
    continue;
  }
  if (arg === "--skip-fact-gate") {
    skipFactGate = true;
    continue;
  }
  if (arg === "--format") {
    outputFormat = args[++index] || "";
    if (!["text", "json"].includes(outputFormat)) throw new Error("--format must be text or json");
    continue;
  }
  if (arg === "--repo-root") {
    root = resolve(args[++index] || "");
    continue;
  }
  paths.push(arg);
}
const findings = [];

function add(file, line, rule, message) {
  findings.push({ file, line, rule, severity: "error", message });
}

function frontmatter(text) {
  if (!text.startsWith("---\n")) return {};
  const end = text.indexOf("\n---\n", 4);
  if (end < 0) return {};
  const result = {};
  for (const line of text.slice(4, end).split("\n")) {
    const index = line.indexOf(":");
    if (index > 0) result[line.slice(0, index).trim()] = line.slice(index + 1).trim();
  }
  return result;
}

function defaultSource(article) {
  const relativeArticle = relative(root, article);
  const stem = relativeArticle.slice(0, -extname(relativeArticle).length);
  return [
    resolve(root, "sources", `${stem}.md`),
    resolve(root, "sources", `${basename(stem)}.md`),
    resolve(dirname(article), "sources", `${basename(stem)}.md`),
  ].find((candidate) => existsSync(candidate)) || "";
}

if (!paths.length) add(root, 1, "args.required", "At least one article path is required");

for (const input of paths) {
  const article = resolve(root, input);
  if (!existsSync(article)) {
    add(article, 1, "file.missing", "Article does not exist");
    continue;
  }
  const text = readFileSync(article, "utf8");
  const meta = frontmatter(text);
  const type = explicitType || meta.doc_type || "";
  if (!contracts[type]) {
    add(article, 1, "type.invalid", `Unknown or missing document type: ${type || "(none)"}`);
  }
  const required = contracts[type] || [];
  const headings = [...text.matchAll(/^#{1,6}\s+(.+?)\s*$/gm)].map((match) => match[1]);
  for (const heading of required) {
    if (!headings.some((item) => item.toLowerCase().includes(heading.toLowerCase()))) {
      add(article, 1, "heading.required", `Missing required heading: ${heading}`);
    }
  }

  for (const match of text.matchAll(/!\[([^\]]*)\]\(([^)]+)\)/g)) {
    const line = text.slice(0, match.index).split("\n").length;
    if (!match[1].trim()) add(article, line, "image.alt", "Image is missing alt text");
    const target = match[2].split("#")[0].split("?")[0].trim();
    if (target && !/^https?:\/\//.test(target) && !existsSync(resolve(dirname(article), target))) {
      add(article, line, "image.missing", `Local image does not exist: ${target}`);
    }
  }

  const sourcePath = explicitSource ? resolve(root, explicitSource) : defaultSource(article);
  if (!sourcePath && !allowNoSource) {
    add(article, 1, "source.missing", "Source packet is missing; pass --source or --allow-no-source");
    continue;
  }
  if (sourcePath && !skipFactGate) {
    const completed = spawnSync("python3", [factGate, sourcePath, article, "--format", "json"], { cwd: root, encoding: "utf8" });
    if (completed.status !== 0) {
      try {
        const payload = JSON.parse(completed.stdout);
        for (const error of payload.errors || []) add(article, 1, error.rule, JSON.stringify(error.values || error));
      } catch {
        add(article, 1, "fact-gate", completed.stderr || completed.stdout);
      }
    }
  }
}

if (outputFormat === "json") {
  console.log(JSON.stringify({ summary: { findings: findings.length }, findings }, null, 2));
} else {
  if (findings.length) {
    for (const finding of findings) console.log(`${finding.file}:${finding.line}: ${finding.severity} [${finding.rule}] ${finding.message}`);
  }
  console.log(`check:articles: ${findings.length} finding(s)`);
}
process.exit(findings.length ? 1 : 0);
