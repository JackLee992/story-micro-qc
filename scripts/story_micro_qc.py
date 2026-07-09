#!/usr/bin/env python3
"""Lightweight precheck for Chinese fiction micro-polish issues.

The script emits leads for a human/agent reviewer. A match is not a verdict:
idiomatic dialogue, period diction, or deliberate ambiguity can be acceptable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass
class Finding:
    severity: str
    category: str
    path: str
    line: int
    evidence: str
    check: str
    minimal_fix: str


@dataclass(frozen=True)
class Pattern:
    severity: str
    category: str
    regex: re.Pattern[str]
    check: str
    minimal_fix: str


PATTERNS: tuple[Pattern, ...] = (
    Pattern(
        "S2",
        "information-boundary",
        re.compile(r"[\"“][^\"”]*(你父亲|你娘|陆家|皇城司|官档|副档|旧案|沈从晦|沈衡)[^\"”]*[\"”]"),
        "对白触及亲属、旧案、官档或隐秘身份；确认说话者在此刻是否有信息来源。",
        "补一个可见来源，改成猜测，或延后到信息已暴露后。",
    ),
    Pattern(
        "S3",
        "first-name-or-title",
        re.compile(r"[\"“][^\"”]*(沈姑娘|沈照水|陆公子|顾先生|李勾当)[^\"”]*[\"”]"),
        "称谓或姓名可能是首次使用；确认前文是否已经让说话者知道。",
        "若未铺垫，先让旁人叫出、让物件暴露，或换成模糊称呼。",
    ),
    Pattern(
        "S2",
        "template-flavor",
        re.compile(r"(旧账里的鬼|旧案里的鬼|活到天亮|为你(好|活)|牵着.{0,8}账|眼神复杂|命运|余下的命|心(?:猛地)?一沉|深吸一口气)"),
        "这类抽象句常像可搬运模板；确认是否扎根于当前物件和处境。",
        "换成场内具体风险、动作、物件或人名，让读者自己推情绪。",
    ),
    Pattern(
        "S3",
        "abstract-reference",
        re.compile(r"(这东西|它).{0,8}(等|账|死|活|命)"),
        "抽象指代加抽象动词容易让风险不清楚。",
        "直接点明指代物和实际后果，或改为当下动作。",
    ),
    Pattern(
        "S3",
        "vague-speaker",
        re.compile(r"([\"“][^\"”]{1,28}[\"”])[^。！？\n]*(有人喊|有人说|有人接话|有人低声道)"),
        "关键动作场面里出现匿名发声；判断读者是否需要知道是谁。",
        "若身份重要，点出说话人；若不重要，补环境理由。",
    ),
    Pattern(
        "S2",
        "causal-step",
        re.compile(r"(别信官档|你跟了我多久|你拿着会死|想活就|你怎么知道|怎么知道)"),
        "这类句子常需要前一拍支撑，否则像角色越级知道或突然威胁。",
        "补视线、物件、听见的词、脚步声、伤口等一个小台阶。",
    ),
    Pattern(
        "S3",
        "negative-turn",
        re.compile(r"不是[^，。！？\n]{1,16}是[^，。！？\n]{0,16}"),
        "否定转肯定句式容易模板化；但口语反问可能成立，需人工判断。",
        "若不符合人物声口，直接写后项或改成动作反应。",
    ),
    Pattern(
        "S3",
        "blood-or-scent-symbol",
        re.compile(r"(铁腥味|血腥味|冷香|寒意从.{0,8}爬上来)"),
        "突兀感官或象征描写容易显得作者强加气氛。",
        "确认场内是否真有来源；没有来源就换成可见动作或物件。",
    ),
)


ACTION_RE = re.compile(r"把([^，。！？；：\"“”]{1,8}?)(收|塞|扣|按|握|递|拿|藏|放|擦|摸|捏|压|推|扯|掖|包|拢|折|摁)")
DIRECTION_WORDS_RE = re.compile(r"(往回|回去|回来|起来|进去|出来|过去|过来|上去|下来|下去|开来|开去)")


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8-sig")


def compact(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip())


def pattern_findings(path: Path, lines: list[str]) -> Iterable[Finding]:
    for idx, line in enumerate(lines, start=1):
        text = compact(line)
        if not text:
            continue
        for pattern in PATTERNS:
            match = pattern.regex.search(text)
            if match:
                yield Finding(
                    severity=pattern.severity,
                    category=pattern.category,
                    path=str(path),
                    line=idx,
                    evidence=text[:120],
                    check=pattern.check,
                    minimal_fix=pattern.minimal_fix,
                )


def repeated_action_findings(path: Path, lines: list[str], window: int) -> Iterable[Finding]:
    recent: dict[tuple[str, str], tuple[int, str]] = {}
    for idx, line in enumerate(lines, start=1):
        text = compact(line)
        for match in ACTION_RE.finditer(text):
            obj = DIRECTION_WORDS_RE.sub("", match.group(1))
            obj = re.sub(r"[这那一两三只个点些]", "", obj).strip()
            verb = match.group(2)
            if len(obj) < 1:
                continue
            key = (obj, verb)
            if key in recent:
                prev_line, prev_text = recent[key]
                if idx - prev_line <= window:
                    yield Finding(
                        severity="S3",
                        category="object-continuity",
                        path=str(path),
                        line=idx,
                        evidence=text[:120],
                        check=f"近距离重复处理同一物件：第 {prev_line} 行也出现“把{obj}{verb}”。",
                        minimal_fix="删除一次重复动作，或把第二次改成新的反应/状态。",
                    )
            recent[key] = (idx, text)


def scan_file(path: Path, window: int) -> list[Finding]:
    lines = read_text(path).splitlines()
    findings = list(pattern_findings(path, lines))
    findings.extend(repeated_action_findings(path, lines, window))
    findings.sort(key=lambda item: ({"S1": 0, "S2": 1, "S3": 2}.get(item.severity, 9), item.path, item.line))
    return findings


def limit_findings(findings: list[Finding], max_total: int, max_per_category: int) -> list[Finding]:
    kept: list[Finding] = []
    counts: dict[str, int] = {}
    for finding in findings:
        category_count = counts.get(finding.category, 0)
        if category_count >= max_per_category:
            continue
        kept.append(finding)
        counts[finding.category] = category_count + 1
        if len(kept) >= max_total:
            break
    return kept


def escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def render_markdown(findings: list[Finding], scanned: list[Path]) -> str:
    lines = [
        "# Story Micro QC Precheck",
        "",
        "Scanned:",
        *[f"- {path}" for path in scanned],
        "",
        f"Findings: {len(findings)}",
        "",
    ]
    if not findings:
        lines.append("No heuristic leads found. Continue with a manual pass.")
        return "\n".join(lines)
    lines.extend(
        [
            "| Severity | Category | Location | Evidence | Check | Minimal fix |",
            "|---|---|---|---|---|---|",
        ]
    )
    for item in findings:
        location = f"{item.path}:{item.line}"
        lines.append(
            "| {severity} | {category} | {location} | {evidence} | {check} | {minimal_fix} |".format(
                severity=item.severity,
                category=item.category,
                location=escape_cell(location),
                evidence=escape_cell(item.evidence),
                check=escape_cell(item.check),
                minimal_fix=escape_cell(item.minimal_fix),
            )
        )
    return "\n".join(lines)


def self_test() -> int:
    sample_path = Path("<self-test>")
    sample = """妇人把小秤往回收。
妇人瞥他一眼，把小秤收回去。
"你父亲教你辨印，没教你藏东西？"
"这东西也牵着我的账。"
"小娘子，上船！"有人喊。
"""
    lines = sample.splitlines()
    findings = list(pattern_findings(sample_path, lines))
    findings.extend(repeated_action_findings(sample_path, lines, window=6))
    categories = {finding.category for finding in findings}
    expected = {"information-boundary", "abstract-reference", "vague-speaker", "object-continuity"}
    missing = expected - categories
    if missing:
        print(f"self-test failed, missing: {sorted(missing)}", file=sys.stderr)
        return 1
    print(render_markdown(findings, [sample_path]))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan Chinese fiction chapters for micro-polish leads.")
    parser.add_argument("files", nargs="*", type=Path, help="UTF-8 chapter files to scan")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--window", type=int, default=6, help="Line window for repeated object-action checks")
    parser.add_argument("--max-findings", type=int, default=120)
    parser.add_argument("--max-per-category", type=int, default=8)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.files:
        parser.error("provide at least one file or use --self-test")

    all_findings: list[Finding] = []
    scanned: list[Path] = []
    for path in args.files:
        if not path.exists():
            print(f"missing file: {path}", file=sys.stderr)
            return 2
        scanned.append(path)
        all_findings.extend(scan_file(path, args.window))
    all_findings = limit_findings(all_findings, args.max_findings, args.max_per_category)

    if args.format == "json":
        print(json.dumps([asdict(item) for item in all_findings], ensure_ascii=False, indent=2))
    else:
        print(render_markdown(all_findings, scanned))
    return 1 if all_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
