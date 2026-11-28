#!/usr/bin/env python3
"""Compare each translation's structure with the English source.

Checks, per translated file (translations/<lang>/<relative path>):
  - heading count (total and per level)
  - list item count
  - links (count and hrefs, in order)

Usage: python3 scripts/check_structure.py
Exit code 0 if every translation matches the source, 1 otherwise.
"""

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "source" / "en"
TRANSLATIONS_DIR = REPO_ROOT / "translations"

HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s")
LIST_ITEM_RE = re.compile(r"^\s{0,3}(?:[-*+]|\d{1,9}[.)])\s+\S")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+(?:\s+\"[^\"]*\")?)\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def strip_code_blocks(text):
    lines = text.splitlines()
    out = []
    in_fence = False
    fence_marker = None
    for line in lines:
        m = FENCE_RE.match(line)
        if m:
            marker = m.group(1)
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = None
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def extract(text):
    text = strip_code_blocks(text)
    headings = []
    list_items = 0
    links = []
    for line in text.splitlines():
        m = HEADING_RE.match(line)
        if m:
            headings.append(len(m.group(1)))
            continue
        if LIST_ITEM_RE.match(line):
            list_items += 1
        for link in LINK_RE.finditer(line):
            href = link.group(2).split()[0] if link.group(2).split() else ""
            links.append(href)
    return {
        "headings_total": len(headings),
        "headings_by_level": {lvl: headings.count(lvl) for lvl in sorted(set(headings))},
        "list_items": list_items,
        "links": links,
    }


def compare(source_stats, translation_stats):
    problems = []
    if source_stats["headings_total"] != translation_stats["headings_total"]:
        problems.append(
            f"heading count: source {source_stats['headings_total']} vs translation {translation_stats['headings_total']}"
        )
    elif source_stats["headings_by_level"] != translation_stats["headings_by_level"]:
        problems.append(
            f"heading levels: source {source_stats['headings_by_level']} vs translation {translation_stats['headings_by_level']}"
        )
    if source_stats["list_items"] != translation_stats["list_items"]:
        problems.append(
            f"list items: source {source_stats['list_items']} vs translation {translation_stats['list_items']}"
        )
    if source_stats["links"] != translation_stats["links"]:
        problems.append(
            f"links: source {source_stats['links']} vs translation {translation_stats['links']}"
        )
    return problems


def main():
    if not SOURCE_DIR.is_dir():
        print(f"error: source directory not found: {SOURCE_DIR}")
        return 1

    source_files = sorted(SOURCE_DIR.rglob("*.md"))
    if not source_files:
        print(f"error: no .md files found under {SOURCE_DIR}")
        return 1

    any_problem = False
    for source_file in source_files:
        rel = source_file.relative_to(SOURCE_DIR)
        source_stats = extract(source_file.read_text(encoding="utf-8"))

        lang_dirs = sorted(d for d in TRANSLATIONS_DIR.iterdir() if d.is_dir()) if TRANSLATIONS_DIR.is_dir() else []
        if not lang_dirs:
            print(f"{rel}: no translations/<lang> directories found")
            any_problem = True
            continue

        for lang_dir in lang_dirs:
            lang = lang_dir.name
            translation_file = lang_dir / rel
            label = f"{lang}/{rel}"
            if not translation_file.is_file():
                print(f"{label}: MISSING (no file at {translation_file})")
                any_problem = True
                continue
            translation_stats = extract(translation_file.read_text(encoding="utf-8"))
            problems = compare(source_stats, translation_stats)
            if problems:
                any_problem = True
                for problem in problems:
                    print(f"{label}: MISMATCH - {problem}")
            else:
                print(f"{label}: OK (headings={translation_stats['headings_total']}, list_items={translation_stats['list_items']}, links={len(translation_stats['links'])})")

    return 1 if any_problem else 0


if __name__ == "__main__":
    sys.exit(main())
