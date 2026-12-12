# Review lenses

Use these mature methods as review lenses. They are not interchangeable and should not be applied as one universal template.

| Lens | Use it for | Source |
|---|---|---|
| Diátaxis | Tutorials, how-to guides, reference, explanation; one mode per document | https://diataxis.fr/ |
| Google developer documentation style | Audience, active voice, concise sentences, descriptive links, global English | https://developers.google.com/style/ |
| arc42 | Architecture documentation: building blocks, runtime view, decisions, crosscutting concepts | https://arc42.org/ |
| Architecture Decision Records | Context, decision, consequences, and historical rationale | https://adr.github.io/ |
| GitLab Definition of Done | Documentation, tests, communication, and production readiness as completion criteria | https://docs.gitlab.com/development/definition_of_done/ |
| GOV.UK content model | Classify content so humans and computers can understand and reuse it | https://design-guide.publishing.service.gov.uk/glossary/content-model/ |
| Microsoft developer documentation style | Consistent technical terminology, voice, and procedure writing | https://learn.microsoft.com/en-us/style-guide/ |

## Application rules

- PRD, ADR, plan, report, and rules are not Diátaxis document types. Use their own contracts.
- Use arc42 for mechanism and architecture explanations, not for product requirements.
- Use ADR for decisions and tradeoffs, not for status reports.
- Use Google/Microsoft style for prose, not for JSON field names or CSV headers.
- Use GitLab DoD to decide whether documentation is part of completion, not to score prose quality.
