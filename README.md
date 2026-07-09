# story-micro-qc

Chinese fiction micro-polish QC for chapter-level refinement.

This Codex skill helps identify the kind of local problems that make a reader stop mid-scene:

- abrupt dialogue that does not connect to the previous beat
- character knowledge that appears before the scene gives a source
- repeated object handling, such as collecting or putting away the same item twice
- vague speakers in action scenes
- template-like or AI-flavored lines
- sudden warmth, protection, confession, or personal stakes before the relationship earns it
- period or street-market logic that feels unclear

The skill is intentionally diagnostic. It should report likely issues first and only edit after the user approves a specific fix.

## Install

Install from GitHub:

```bash
python3 /Users/jacklee/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo JackLee992/story-micro-qc \
  --path .
```

For local development on this machine, the installed skill can be a symlink:

```bash
ln -s /Users/jacklee/develop/daillyTasks/story-micro-qc \
  /Users/jacklee/.codex/skills/story-micro-qc
```

Restart Codex after installing so the skill list refreshes.

## Use

Invoke the skill in a writing thread:

```text
Use $story-micro-qc to scan chapter 2 for the same kind of abrupt logic and dialogue issues we fixed in chapter 1.
```

Expected workflow:

1. Read the target chapter and nearby tracking files when available.
2. Run the rough scanner for file inputs.
3. Manually judge the scanner leads against the scene.
4. Report concrete findings with line references and minimal repair directions.
5. Wait for user approval before editing.

## Scanner

The bundled script is a precheck, not a final reviewer:

```bash
python3 scripts/story_micro_qc.py path/to/chapter.md --format markdown
```

Useful options:

```bash
python3 scripts/story_micro_qc.py chapter.md --max-findings 30 --max-per-category 6
python3 scripts/story_micro_qc.py chapter.md --format json
python3 scripts/story_micro_qc.py --self-test
```

The script flags heuristic leads such as information-boundary lines, repeated object actions, vague speakers, abstract references, and template-like phrasing. False positives are expected; idiomatic character dialogue may be fine.

## Repo Layout

```text
.
├── SKILL.md
├── agents/openai.yaml
├── references/refinement-rubric.md
└── scripts/story_micro_qc.py
```

- `SKILL.md`: Codex-facing workflow and trigger metadata.
- `references/refinement-rubric.md`: detailed micro-polish rubric.
- `scripts/story_micro_qc.py`: deterministic rough scanner.
- `agents/openai.yaml`: UI metadata for Codex skill lists.

## Validate

Run these before committing changes:

```bash
python3 /Users/jacklee/.codex/skills/.system/skill-creator/scripts/quick_validate.py .
python3 -m py_compile scripts/story_micro_qc.py
python3 scripts/story_micro_qc.py --self-test
git diff --check
```

The most important behavior to preserve: report first, patch only after approval, and keep fixes surgical.
