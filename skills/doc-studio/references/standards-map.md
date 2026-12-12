---
doc_type: markdown
id: DOC-SKILLS-DOC-STUDIO-REFERENCES-STANDARDS-MAP-MD
owner: lora-sys
status: active
---

# Standards map

The quality rubric is grounded in published standards and mature style packages. This map is the traceability layer between a finding and its public basis.

| Quality dimension | Standard or method | Enforced by |
|---|---|---|
| Conclusion first | Google developer documentation style: https://developers.google.com/style/ ; GOV.UK content design: https://www.gov.uk/guidance/content-design | Semantic rubric; Google Vale style |
| Structure | Diátaxis: https://diataxis.fr/ ; GOV.UK content model: https://design-guide.publishing.service.gov.uk/glossary/content-model/ | Document-type contracts; markdownlint; semantic rubric |
| Logical progression | ASD-STE100 writing rules: https://www.asd-ste100.org/ ; Google style: https://developers.google.com/style/ | Semantic rubric; engineering-writing checklist |
| Emphasis | Microsoft Writing Style Guide: https://learn.microsoft.com/en-us/style-guide/ | Semantic rubric; Microsoft Vale style |
| Evidence | GitLab Definition of Done: https://docs.gitlab.com/development/definition_of_done/ ; NASA traceability: https://swehb.nasa.gov/spaces/SWEHBVB/pages/32604501/SWE-047+-+Traceability+Data | Fact ledger; source links; semantic rubric |
| Redundancy and fluff | write-good: https://github.com/vale-cli/write-good ; proselint: https://github.com/vale-cli/proselint ; vale-ai-tells: https://github.com/tbhb/vale-ai-tells | Vale; Naturable; semantic rubric |
| Fact preservation | NASA traceability; JSON Schema: https://json-schema.org/ ; Frictionless Table Schema: https://specs.frictionlessdata.io/table-schema/ | Fact gate; check-jsonschema; Frictionless |
| Reader task completion | GOV.UK user needs: https://www.gov.uk/guidance/content-design ; Diátaxis | Semantic rubric; human approval |
| AI tone | vale-ai-tells: https://github.com/tbhb/vale-ai-tells ; Naturable: https://github.com/GUCCI-atlasv/naturable-rules | Vale; doc-guard prose lint |

## Interpretation

Conformance to this map means the document follows the selected public standards and rules. It does not prove equivalence to a specific human expert. Semantic findings remain advisory until a human approves them.
