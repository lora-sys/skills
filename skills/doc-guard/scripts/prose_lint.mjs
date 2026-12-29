#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { createEngine } from "../vendor/naturable-rules@1.2.0/src/engine.js";
import { sentences } from "../vendor/naturable-rules@1.2.0/src/text.js";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const enBase = JSON.parse(readFileSync(join(root, "assets/ai-style/en.json"), "utf8"));
const zhBase = JSON.parse(readFileSync(join(root, "assets/ai-style/zh.json"), "utf8"));
const enLocal = JSON.parse(readFileSync(join(root, "assets/ai-style/local-en.json"), "utf8"));
const zhLocal = JSON.parse(readFileSync(join(root, "assets/ai-style/local-zh.json"), "utf8"));
const en = { ...enBase, version: `${enBase.version}+${enLocal.version}`, rules: [...enBase.rules, ...enLocal.rules] };
const zh = { ...zhBase, version: `${zhBase.version}+${zhLocal.version}`, rules: [...zhBase.rules, ...zhLocal.rules] };
const profiles = JSON.parse(readFileSync(join(root, "assets/ai-style/profiles.json"), "utf8"));
const engine = createEngine({ packs: { en, zh } });
const ruleVersion = (id) => id.startsWith("zh.") ? zh.version : en.version;

const input = JSON.parse(readFileSync(0, "utf8"));
const profileName = input.profile || profiles.default;
const profile = profiles.profiles[profileName];
if (!profile) throw new Error(`Unknown prose profile: ${profileName}`);
const purpose = profile.purpose || "technical";
const ignoredRules = new Set([...(input.ignored_rules || []), ...(profile.disabled_rules || [])]);
const severityOverrides = { ...(profiles.default_severity_overrides || {}), ...(profile.severity_overrides || {}) };
const knownRuleIds = new Set([...en.rules, ...zh.rules].map((rule) => rule.id));
for (const [name, candidate] of Object.entries(profiles.profiles)) {
  for (const ruleId of [...(candidate.disabled_rules || []), ...Object.keys(candidate.severity_overrides || {})]) {
    if (!knownRuleIds.has(ruleId)) throw new Error(`Profile ${name} references unknown rule: ${ruleId}`);
  }
}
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

const criticalPatterns = [
  /`[^`]+`/g,
  /https?:\/\/[^\s)]+/g,
  /\[\[\d+\]\]/g,
  /\b(?:not|never|no|must|should|cannot|can't|won't|don't|doesn't|isn't|aren't|might|could|may)\b/gi,
  /不得|不能|不可|没有|未|必须|应当|应该|可以|禁止|允许/g,
  /"[^"]+"|“[^”]+”/g,
];
const preservesCriticalContent = (before, after) => criticalPatterns.every((pattern) => JSON.stringify(before.match(pattern) || []) === JSON.stringify(after.match(pattern) || []));
const safeAutofixRules = new Set([
  "en.structure.colon_throat",
  "en.structure.signpost",
  "en.structure.in_conclusion",
  "en.artifact.chat",
  "en.artifact.let_me",
  "en.lexicon.filler_phrase",
  "en.lexicon.transition_stack",
  "zh.colon.list_intro",
  "zh.colon.prompt",
  "zh.opener.filler",
  "zh.translationese.men",
  "zh.translationese.ongoing",
  "zh.artifact.chat",
]);
const safeAutofixText = {
  "en.artifact.chat": /^(?:Great question[!.]?|I hope this helps[!.]?)$/i,
  "zh.artifact.chat": /^(?:很高兴为你解答[！!]?|希望这对你有所帮助[！!]?)$/,
};
const parallelSignature = (sentence) => {
  const words = sentence.toLowerCase().replace(/[’]/g, "'").match(/^\W*([a-z]+)\s+((?:[a-z]+)(?:'[a-z]+)?)/) || [];
  const first = words[1] || "";
  const second = words[2] || "";
  if (first === "i" && /^(?:don't|won't|can't|cannot|not|never)$/.test(second)) return "i-negative";
  if (first === "the") return "the";
  return `${first} ${second}`.trim();
};
const parallelRunAt = (text, position) => {
  const located = [];
  let cursor = 0;
  for (const sentence of sentences(text, "en")) {
    const start = text.indexOf(sentence, cursor);
    if (start < 0) continue;
    cursor = start + sentence.length;
    located.push({ sentence, start });
  }
  const index = located.findIndex((item) => position >= item.start && position < item.start + item.sentence.length);
  if (index < 0) return { valid: false, length: 0 };
  const signature = parallelSignature(located[index].sentence);
  let left = index;
  let right = index + 1;
  while (left > 0 && parallelSignature(located[left - 1].sentence) === signature) left -= 1;
  while (right < located.length && parallelSignature(located[right].sentence) === signature) right += 1;
  const run = located.slice(left, right);
  return {
    valid: run.length >= 2 && run.every((item) => item.sentence.split(/\s+/).length >= 4),
    length: run.length,
  };
};
const transitionWindow = (text, position) => {
  if (typeof position !== "number") return "";
  return text.slice(Math.max(0, position - 300), position + 300);
};
const output = input.items.map((item) => {
  const lintText = item.lint_text || item.text;
  const result = engine.analyze(lintText, { purpose, ignoredRules });
  const seenDenseDash = { value: false };
  const filteredIssues = result.issues.filter((issue) => {
    const text = issue.text || "";
    if (issue.rule.category === "vocabulary" && allowedTerms.has(text.trim())) return false;
    const source = sourceLocationAt(lintText, issue.start);
    const lineText = source?.line || "";
    const listOrTableLine = /^\s*(?:(?:[-+*]|\d+[.)])\s+|\|)/.test(lineText) || isTableLine(source);
    const structuralLine = listOrTableLine || /^\s*>/.test(lineText);
    if (listOrTableLine && issue.rule.layer === "hollow") return false;
    if (purpose === "technical" && structuralLine && ["zh.adjacent.parallel", "zh.enumeration.dense"].includes(issue.rule.id)) return false;
    if (["en.lexicon.cliche", "en.lexicon.promotional_cliche"].includes(issue.rule.id)) {
      const term = text.trim().toLowerCase();
      const after = lintText.slice(issue.start + text.length).match(/^\s*(\w+)/)?.[1]?.toLowerCase();
      const context = lintText.slice(Math.max(0, issue.start - 80), issue.start + text.length + 80).toLowerCase();
      if (term === "harness" && /farm|farmer|hung|horse|equipment|flails|nets|door|stable|wagon/.test(context)) return false;
      if (term === "realm" && /schoolmaster|literary|pupils|fantasy|kingdom|domain|little/.test(context)) return false;
      if (term === "showcase" && (after === "and" || after === "or")) return false;
      if (term === "underscore" && /separate|identifier|character|name/.test(context)) return false;
      if (term === "enduring" && !/impact|legacy|value|success|appeal|popularity|lesson|relevance|importance|affection|interest/.test(context)) return false;
    }
    if (issue.rule.id === "en.lexicon.transition_stack") {
      const nearby = transitionWindow(lintText, issue.start).match(/\b(?:furthermore|moreover|additionally|in addition|consequently|nevertheless|thus|therefore|hence|as a result|on the other hand|in contrast)\b/gi) || [];
      const strong = /^(?:furthermore|moreover|additionally|consequently)$/i.test(text.replace(/^[.\s]+/, "").trim());
      if (nearby.length < 2 && !strong) return false;
    }
    if (issue.rule.id === "en.structure.adjacent_parallel" && (/\s{2,}/.test(text) || /[\u4e00-\u9fff]/.test(text) || listOrTableLine)) return false;
    if (issue.rule.id === "en.structure.adjacent_parallel" && !parallelRunAt(lintText, issue.start).valid) return false;
    if (issue.rule.id === "zh.adjacent.parallel" && !/^[^A-Za-z0-9]*[\u4e00-\u9fff]/.test(text.trim())) return false;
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
    const lineStart = before.lastIndexOf("\n") + 1;
    return {
      line: before.split("\n").length,
      column: Array.from(item.text.slice(lineStart, pos)).length + 1,
      range_unit: "unicode-scalar",
    };
  };
  const issues = filteredIssues.map((issue) => ({
    rule: issue.rule.id,
    name: issue.rule.name_zh || issue.rule.name_en || issue.rule.id,
    severity: issue.rule.category === "vocabulary" ? "suggestion" : severityOverrides[issue.rule.id] || issue.rule.severity,
    category: issue.rule.category,
    rules_version: ruleVersion(issue.rule.id),
    text: issue.text,
    ...(issue.start == null ? { document: true } : lineCol(issue.start)),
    why: issue.rule.reason,
    suggestion: issue.rule.suggestion,
    learn_more: issue.rule.docs,
  }));
  const autofixIssues = filteredIssues.filter((issue) => safeAutofixRules.has(issue.rule.id) && (!safeAutofixText[issue.rule.id] || safeAutofixText[issue.rule.id].test(issue.text.trim())));
  const candidate = input.autofix ? engine.autofix(item.text, autofixIssues) : null;
  const fixed = candidate && preservesCriticalContent(item.text, candidate.text) ? candidate : candidate ? { text: item.text, applied: 0, skipped: filteredIssues.length } : null;
  return {
    id: item.id,
    profile: profileName,
    purpose,
    language: result.language,
    rules_version: result.language === "mixed" ? `${en.version}|${zh.version}` : result.language === "zh" ? zh.version : en.version,
    issues,
    fixed_text: fixed ? fixed.text : null,
    autofix: fixed ? { applied: fixed.applied, skipped: fixed.skipped } : null,
  };
});

process.stdout.write(JSON.stringify(output));
