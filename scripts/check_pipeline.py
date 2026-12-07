#!/usr/bin/env python3
"""בדיקות מכניות של צנרת הפרק.

שימוש:
  python3 scripts/check_pipeline.py                 כל הפרקים
  python3 scripts/check_pipeline.py B-genesis ch1   פרק אחד
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["ממתין למקורות", "סיכומים מוכנים", "מצע מוכן", "אלי מוכן",
         "התקיימה", "טענות אושרו", "נכתב", "נבדק"]


def rank(status):
    return ORDER.index(status) if status in ORDER else -1


def read_sessions(ch):
    path = ch / "sessions.md"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.fullmatch(r"S\d{2}", cells[0]):
            rows.append({"id": cells[0], "unit": cells[1], "topic": cells[2],
                         "status": cells[-1]})
    return rows


def check_chapter(ch):
    gaps, ok = [], []
    module = ch.parent.name
    brief = ch / "brief.md"
    smap = ch / "sources-map.md"

    if not brief.exists():
        gaps.append("שלב 1: אין brief.md → להריץ /chapter-brief")
        return ok, gaps
    if "ממתין לאישור" in brief.read_text(encoding="utf-8"):
        gaps.append("שלב 1: התדריך ממתין לאישור של אלי")
    else:
        ok.append("שלב 1: התדריך אושר")

    if not smap.exists():
        gaps.append("שלב 2: אין sources-map.md → להריץ /map-sources אחרי אישור התדריך")
    else:
        ok.append("שלב 2: יש מפת מקורות")

    sessions = read_sessions(ch)
    for s in sessions:
        r = rank(s["status"])
        sid = s["id"]
        if r < 0:
            gaps.append(f"{sid}: סטטוס לא מוכר '{s['status']}'")
            continue
        if r >= rank("מצע מוכן") and not (ch / "sessions" / f"{sid}.md").exists():
            gaps.append(f"{sid}: מסומן '{s['status']}' אבל אין מצע ב-sessions/{sid}.md")
        if r >= rank("טענות אושרו") and not (ch / "claims" / f"{sid}.md").exists():
            gaps.append(f"{sid}: מסומן '{s['status']}' אבל אין טענות ב-claims/{sid}.md")
        if r >= rank("נכתב") and not any((ch / "drafts").glob("*.md")):
            gaps.append(f"{sid}: מסומן 'נכתב' אבל אין טיוטות")
        if r >= rank("נבדק") and not any((ch / "reviews").glob("supervisor-*.md")):
            gaps.append(f"{sid}: מסומן 'נבדק' אבל אין דו\"ח מבקר")

    # מקורות של המודול במרשם שעדיין לא סוכמו
    reg = ROOT / "sources" / "registry.csv"
    letter = module.split("-")[0][0] if module else ""
    pending = []
    if reg.exists():
        with reg.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                mods = row.get("module", "").split(";")
                if letter in mods and row.get("status") not in ("digested", "verified-digested"):
                    note = ROOT / "sources" / "notes" / f"{row['key']}.md"
                    if not note.exists():
                        pending.append(row["key"])
    if pending:
        gaps.append(f"מקורות בלי סיכום ({len(pending)}): " + ", ".join(pending))

    # שיחות שהתקיימו ואינן במפתח השיחות
    conv = ROOT / "log" / "conversations.md"
    conv_text = conv.read_text(encoding="utf-8") if conv.exists() else ""
    for s in sessions:
        if rank(s["status"]) >= rank("התקיימה") and f"{module}/{ch.name}/{s['id']}" not in conv_text:
            gaps.append(f"{s['id']}: לא רשום במפתח השיחות (לרשום כ-{module}/{ch.name}/{s['id']})")

    nxt = next((s for s in sessions if rank(s["status"]) < rank("התקיימה")), None)
    if nxt:
        ok.append(f"השיחה הבאה בתור: {nxt['id']} ({nxt['topic']}), סטטוס: {nxt['status']}")
    return ok, gaps


def main():
    args = sys.argv[1:]
    if len(args) == 2:
        chapters = [ROOT / "modules" / args[0] / args[1]]
    else:
        chapters = sorted((ROOT / "modules").glob("*/ch*"))
    if not chapters:
        print("אין פרקים פעילים.")
        return
    for ch in chapters:
        ok, gaps = check_chapter(ch)
        print(f"== {ch.parent.name}/{ch.name} ==")
        for line in ok:
            print(f"  ✓ {line}")
        for line in gaps:
            print(f"  ✗ {line}")
        if not gaps:
            print("  אין פערים.")


if __name__ == "__main__":
    main()
