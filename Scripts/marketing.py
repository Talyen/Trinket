"""Read the marketing handoff, selected evidence or a private US acquisition export."""

import argparse
import csv
import re
from pathlib import Path

PLANS = Path(__file__).resolve().parents[1] / "Docs/Plans"
TOPICS = ("LaunchMarketing", "LaunchOutreach")
REPORTS = Path.home() / ".local/share/trinket/launch-reporting"


def evidence(pattern):
    print("Historical matches by file, not chronological. Check the dated handoff first.")
    results = []
    sources = [PLANS / (topic + ".md") for topic in TOPICS]
    sources += sorted((REPORTS / "history").glob("*/*.md"), reverse=True)
    for source in sources:
        heading = ""
        lines = source.read_text(encoding="utf-8").splitlines()
        rank = 0
        label = source.name if source.parent == PLANS else f"history/{source.parent.name}/{source.name}"
        for index, line in enumerate(lines):
            if line.startswith("#"):
                heading = line.lstrip("# ")
            match = pattern.search(line)
            if match:
                snippet = line.strip()
                if index + 1 < len(lines) and lines[index + 1].startswith("  "):
                    snippet += " " + lines[index + 1].strip()
                start = max(0, match.start() - 60)
                end = start + 230
                excerpt = ("…" if start else "") + snippet[start:end]
                if end < len(snippet):
                    excerpt += "…"
                results.append((rank, f"{label}:{index + 1} [{heading}] {excerpt}"))
                rank += 1
    # Surface each matching plan before paging through a long campaign log.
    return [row for _, row in sorted(results, key=lambda item: item[0])]


def arrivals(folder, pattern):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}[-\w]*", folder):
        raise SystemExit("Choose a dated launch-reporting folder.")
    path = REPORTS / folder / "acquisition-US.csv"
    if not path.is_file():
        raise SystemExit(f"No cached US export at {path}")
    print(f"Cached {folder}/acquisition-US.csv • US only • unknown ≠ zero")
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source)
        print(" | ".join(next(rows)))
        for row in rows:
            if any(pattern.search(cell) for cell in row):
                yield " | ".join(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term", nargs="?", help="literal word, phrase or campaign ID")
    parser.add_argument("--report", help="dated folder under launch-reporting")
    parser.add_argument("--offset", default=0, type=int)
    args = parser.parse_args()
    if not args.term and not args.report:
        text = (PLANS / "LaunchMarketing.md").read_text(encoding="utf-8")
        print(text.split("## Marketing handoff\n", 1)[1].split("\n## ", 1)[0].strip())
        print("Top five | Scripts/README.md#top-five-review | python3 Scripts/creative_trials.py FILE.csv")
        print("History: marketing.py T6 | Cached US: marketing.py reddit --report 2026-12-25")
        print("Live: node Scripts/marketing-live.mjs all YYYY-MM-DD [end] (Tenjin) | store | downloads | status")
        return
    if not args.term or not args.term.strip() or args.offset < 0:
        parser.error("Supply a search term and a nonnegative offset.")
    pattern = re.compile(r"(?<!\w)" + re.escape(args.term.strip()) + r"(?!\w)", re.I)
    rows = list(arrivals(args.report, pattern) if args.report else evidence(pattern))
    end = args.offset + 5
    for row in rows[args.offset:end]:
        print(row)
    print(f"{len(rows)} matches" + (f" • next --offset {end}" if end < len(rows) else ""))


if __name__ == "__main__":
    main()
