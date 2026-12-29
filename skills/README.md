# Skills

Reusable Agent Skills that package `diagram-agent`'s evidence-grounded workflows and tools for any skill-compatible AI assistant (Gemini, Claude Code, Cursor, Codex, etc.).

## Available Skills

| Skill | Status | Description |
| --- | --- | --- |
| [`diagram-reconstruct`](diagram-reconstruct/SKILL.md) | **Ready (V0.2)** | End-to-end workflow for reading PPTX slides or static screenshots, auditing defects, confirming fixes with domain-expert recommendations, compiling Diagram IR -> SVG/PNG, and running visual QA. |
| [`diagram-generate`](diagram-generate/SKILL.md) | **Ready (V0.2)** | End-to-end workflow for turning plain text or long documents into single or multi-diagram sets: adopts the matching domain-expert persona, proposes multi-diagram decomposition, gives opinionated recommendations with rationale, compiles Diagram IR -> SVG/PNG, and runs visual QA. |
