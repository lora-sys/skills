#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { createEngine } from "../vendor/naturable-rules@1.2.0/src/engine.js";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const en = JSON.parse(readFileSync(join(root, "assets/ai-style/en.json"), "utf8"));
const zh = JSON.parse(readFileSync(join(root, "assets/ai-style/zh.json"), "utf8"));
const engine = createEngine({ packs: { en, zh } });

const input = JSON.parse(readFileSync(0, "utf8"));
const purpose = input.purpose || "technical";
const ignoredRules = new Set(input.ignored_rules || []);
const allowedTerms = new Set((input.allowed_terms || []).map((term) => term.trim()).filter(Boolean));

const sourceLocationAt = (text, position) => {
  if (typeof position !== "number") return null;
  const start = position > 0 ? text.lastIndexOf("\n", position - 1) + 1 : 0;
  const end = text.indexOf("\n", position);
  const lines = text.split("\n");
  return {
    line: text.slice(start, end === -1 ? undefined : end),
    index: text.slice(0, start).split("\n").length - 1,
    lines,
  };
};

const tableSeparator = (line) => /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
const isTableLine = (source) => {
  if (!source || !source.line.includes("|")) return false;
  if (tableSeparator(source.line)) return true;
  if (source.index > 0 && tableSeparator(source.lines[source.index - 1])) return true;
  if (source.index + 1 < source.lines.length && tableSeparator(source.lines[source.index + 1])) return true;
  for (let index = source.index - 1; index >= 0; index -= 1) {
    if (!source.lines[index].trim()) break;
    if (tableSeparator(source.lines[index])) return true;
    if (!source.lines[index].includes("|")) break;
  }
  return false;
};

const output = input.items.map((item) => {
  const result = engine.analyze(item.text, { purpose, ignoredRules });
  const seenDenseDash = { value: false };
  const filteredIssues = result.issues.filter((issue) => {
    const text = issue.text || "";
    if (issue.rule.category === "vocabulary" && allowedTerms.has(text.trim())) return false;
    const source = sourceLocationAt(item.text, issue.start);
    const lineText = source?.line || "";
    const structuralLine = /^\s*(?:(?:[-+*]|\d+[.)])\s+|>\s?|\|)/.test(lineText) || isTableLine(source);
    if (purpose === "technical" && structuralLine && ["zh.adjacent.parallel", "zh.enumeration.dense"].includes(issue.rule.id)) return false;
    if (issue.rule.id === "zh.adjacent.parallel" && text.includes("## ")) return false;
    if (issue.rule.id === "en.structure.dash_dense") {
      if (/^[-—–\s]+$/.test(text)) return false;
      if (seenDenseDash.value) return false;
      seenDenseDash.value = true;
    }
    return true;
  });
  const lineCol = (pos) => {
    const before = item.text.slice(0, pos);
    return {
      line: before.split("\n").length,
      column: pos - before.lastIndexOf("\n"),
    };
  };
  const issues = filteredIssues.map((issue) => ({
    rule: issue.rule.id,
    name: issue.rule.name_zh || issue.rule.name_en || issue.rule.id,
    severity: issue.rule.severity,
    category: issue.rule.category,
    text: issue.text,
    ...(issue.start == null ? { document: true } : lineCol(issue.start)),
    why: issue.rule.reason,
    suggestion: issue.rule.rewrite,
    learn_more: issue.rule.docs,
  }));
  return {
    id: item.id,
    language: result.language,
    rules_version: result.language === "zh" ? zh.version : en.version,
    issues,
  };
});

process.stdout.write(JSON.stringify(output));
