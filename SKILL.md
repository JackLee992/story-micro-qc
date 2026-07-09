---
name: story-micro-qc
description: "Review Chinese fiction chapters for micro-polish problems in the user's precision-editing style. Use when asked to scan chapters for similar issues such as abrupt dialogue, unclear cause-and-effect, information-boundary leaks, repeated object actions, template-like/AI-flavored lines, sudden emotional intimacy, vague speakers, or historical、市井 logic that makes readers trip before editing."
---

# Story Micro QC

Use this skill as a diagnosis pass before line editing. The goal is to find places where a reader pauses and thinks: "How does this person know that?", "Why would they say it that way?", "What just caused this?", or "This sounds like a template."

## Operating Rules

1. Preserve the existing prose by default. Do not rewrite scenic or atmospheric passages just because they can be smoother.
2. Identify issues first; edit only after the user explicitly asks to apply a specific fix.
3. Prefer small local repairs: one sentence, one dialogue beat, or one missing causal step.
4. Keep character knowledge bounded by what the scene has shown. First mentions of names, parents, cases, objects, and secret evidence need a visible source.
5. Treat script findings as leads, not verdicts. Idiomatic dialogue can look like a pattern to a scanner and still be right for the character.

## Workflow

1. **Scope the pass.** Confirm the target chapter(s). If a local novel project is available, read the chapter plus nearby tracking files such as `追踪/上下文.md`, `追踪/伏笔.md`, `追踪/时间线.md`, and `追踪/角色状态.md` when they exist.
2. **Run a rough precheck for file inputs.**
   ```bash
   python3 scripts/story_micro_qc.py <chapter-files> --format markdown
   ```
   Use the output to seed the manual pass; do not copy it as the final answer without judgment.
3. **Read the rubric when doing a real review.** Load `references/refinement-rubric.md` for the detailed categories and repair patterns.
4. **Manual pass.** Check the chapter for information-source gaps, causal jumps, repeated object handling, speaker ambiguity, template lines, emotional overreach, period、市井 logic, and places where the edit would damage a better original rhythm.
5. **Report before editing.** Lead with the highest-impact findings. Give a minimal fix direction or 1-2 options, but do not patch files unless the user confirms.

## Finding Format

Use this compact format:

```md
- severity: S1 | S2 | S3
  location: 文件路径:行号
  evidence: "短引原文"
  issue: "读者会卡在哪里"
  minimal_fix: "只补哪个台阶 / 换哪类说法 / 是否建议不动"
```

Severity:
- **S1**: Breaks plot logic, character knowledge, identity reveal timing, or reader trust.
- **S2**: Makes a scene feel abrupt, template-like, or emotionally unearned.
- **S3**: Local wording, rhythm, speaker clarity, or object-continuity issue.

## Editing Protocol

When the user approves a fix:

1. Use `apply_patch` for file edits.
2. Keep the patch surgical and avoid unrelated polishing.
3. After edits, rerun any relevant checks already used in the project, such as punctuation, AI-pattern, degeneration, or `git diff --check`.
4. In the response, mention only the changed spots and any unresolved judgment calls.
