#!/usr/bin/env python3
"""Compare two JUnit XML reports and flag new failures in CI."""

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree


@dataclass(frozen=True, order=True)
class TestId:
    classname: str
    suites: tuple[str, ...]
    name: str


@dataclass(frozen=True)
class Change:
    test: TestId
    before: str
    after: str
    kind: str


OUTCOMES = {"error": "error", "failure": "failed", "skipped": "skipped"}
FAILURES = {"failed", "error"}
KINDS = ("新增失败", "恢复通过", "转为跳过", "新增用例", "本次缺失", "其他状态变化")
MARKDOWN_ENTITIES = str.maketrans({char: f"&#{ord(char)};" for char in "&<>[]|`*_~\\@#!:"})


def tag_name(node: ElementTree.Element) -> str:
    return node.tag.rsplit("}", 1)[-1]


def read_report(path: Path) -> dict[TestId, str]:
    try:
        root = ElementTree.parse(path).getroot()
    except (ElementTree.ParseError, LookupError) as exc:
        raise ValueError(f"{path} 的 XML 无法解析。{exc}") from exc
    if tag_name(root) not in {"testsuites", "testsuite"}:
        raise ValueError(f"{path} 的根元素须为 testsuites 或 testsuite。")

    results = {}
    pending = [(root, ())]
    while pending:
        node, suites = pending.pop()
        tag = tag_name(node)
        if tag in {"testsuites", "testsuite"}:
            if tag == "testsuite":
                suites = (*suites, node.get("name", ""))
            pending.extend((child, suites) for child in reversed(node))
        elif tag == "testcase":
            name = node.get("name", "")
            if not name.strip():
                raise ValueError(f"{path} 包含缺少名称的 testcase。")
            classname = node.get("classname", "")
            test = TestId(classname, () if classname else suites, name)
            if test in results:
                scope = classname or " / ".join(suites)
                raise ValueError(f"{path} 包含重复的测试标识 {scope!r} / {name!r}。")
            children = {tag_name(child) for child in node}
            # Some runners include multiple outcome nodes. Use the most severe.
            results[test] = next(
                (status for tag, status in OUTCOMES.items() if tag in children), "passed"
            )
    return results


def change_kind(before: str, after: str) -> str:
    if after in FAILURES and before not in FAILURES:
        return "新增失败"
    if before in FAILURES and after == "passed":
        return "恢复通过"
    if after == "—":
        return "本次缺失"
    if before == "—":
        return "新增用例"
    if after == "skipped":
        return "转为跳过"
    return "其他状态变化"


def compare(baseline: dict[TestId, str], current: dict[TestId, str]) -> list[Change]:
    changes = []
    for test in baseline.keys() | current.keys():
        before = baseline.get(test, "—")
        after = current.get(test, "—")
        if before != after:
            changes.append(Change(test, before, after, change_kind(before, after)))
    return sorted(changes, key=lambda change: (KINDS.index(change.kind), change.test))


def markdown_cell(value: str) -> str:
    one_line = value.replace("\r\n", " ⏎ ").replace("\n", " ⏎ ").replace("\r", " ⏎ ")
    return one_line.translate(MARKDOWN_ENTITIES)


def render_report(
    changes: list[Change], counts: Counter[str], baseline_size: int, current_size: int
) -> str:
    summary = " · ".join(f"{kind} **{counts[kind]}**" for kind in KINDS)
    lines = [
        "## JUnit 测试变化", "",
        f"基准 **{baseline_size}** 个用例 · 本次 **{current_size}** 个用例", "",
        summary, "",
    ]
    if not changes:
        lines.append("用例列表和测试状态一致。")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| 变化 | 类名或套件 | 用例 | 基准 | 本次 |",
        "| --- | --- | --- | --- | --- |",
    ])
    for change in changes:
        test = change.test
        scope = test.classname or " / ".join(test.suites) or "—"
        lines.append(
            f"| {change.kind} | {markdown_cell(scope)} | {markdown_cell(test.name)} "
            f"| {change.before} | {change.after} |"
        )
    return "\n".join(lines) + "\n"


def write_report(output: Path, report: str) -> None:
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(report)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="比较两份 JUnit XML 并输出 Markdown。")
    parser.add_argument("baseline", type=Path, help="基准报告")
    parser.add_argument("current", type=Path, help="本次报告")
    parser.add_argument("-o", "--output", type=Path, help="报告文件，默认写入标准输出")
    parser.add_argument("--fail-on-missing", action="store_true", help="本次缺失用例时也返回 1")
    args = parser.parse_args()

    try:
        baseline = read_report(args.baseline)
        current = read_report(args.current)
        changes = compare(baseline, current)
        counts = Counter(change.kind for change in changes)
        report = render_report(changes, counts, len(baseline), len(current))
        if args.output is None:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(report)
            sys.stdout.flush()
        else:
            if args.output.exists() and any(
                args.output.samefile(source) for source in (args.baseline, args.current)
            ):
                raise ValueError("输出路径指向输入报告。")
            write_report(args.output, report)
    except (OSError, ValueError) as exc:
        print(f"错误。{exc}", file=sys.stderr)
        return 2

    if counts["新增失败"] or (args.fail_on_missing and counts["本次缺失"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
