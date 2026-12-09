"""Split long paragraphs at sentence boundaries without changing any words.

    python tools/split_paragraphs.py content/modules/03/lesson-*.md          # rewrite files
    python tools/split_paragraphs.py --dry content/modules/03/lesson-*.md    # show split points only

A paragraph over LIMIT words is split into pieces of roughly TARGET words, preferring
breaks before sentences that open a new move ("But", "This", "For clinicians", ...).
Callouts, tables, lists, and headings are left alone.
"""
import re
import sys

LIMIT = 90
TARGET = 60
ABBR = r"(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bU\.S\.)(?<!\bet al\.)(?<!\bDr\.)(?<!\bvs\.)(?<!\bNo\.)(?<!\bp\.)(?<!\bCh\.)"
SPLIT = re.compile(ABBR + r"(?:(?<=[.?!])|(?<=[.?!][”’)]))\s+(?=[“‘(*]?[A-Z0-9])")
OPENERS = ("But ", "This ", "That ", "These ", "For ", "In practice", "When ", "If ", "At the same",
           "The clinical", "The result", "The answer", "The point", "The question", "Some ", "Others ",
           "Your ", "You ", "It is ", "It’s ", "Clinicians ", "A clinician", "Understanding", "Affirming",
           "Many ", "Most ", "What ", "Practically", "Consultation", "Learning", "Taken together", "Despite")


def split_paragraph(p):
    words = len(p.split())
    if words <= LIMIT:
        return [p]
    sents = SPLIT.split(p)
    sents = [s for s in sents if s.strip()]
    if len(sents) < 3:
        return [p]
    pieces = max(2, round(words / TARGET))
    pieces = min(pieces, len(sents) // 2 + 1, 3)
    counts = [len(s.split()) for s in sents]
    cuts, start = [], 0
    for k in range(1, pieces):
        goal = words * k / pieces
        best, best_score = None, None
        run = 0
        for i in range(start, len(sents) - 1):
            run = sum(counts[: i + 1])
            if run - sum(counts[:start]) < 30 or sum(counts[i + 1:]) < 30:
                continue
            score = abs(run - goal) - (25 if sents[i + 1].startswith(OPENERS) else 0)
            if best_score is None or score < best_score:
                best, best_score = i, score
        if best is None:
            break
        cuts.append(best + 1)
        start = best + 1
    if not cuts:
        return [p]
    bounds = [0] + cuts + [len(sents)]
    return [" ".join(sents[a:b]) for a, b in zip(bounds, bounds[1:])]


def chunk(text):
    blocks = re.split(r"\n\s*\n", text)
    out = []
    for b in blocks:
        s = b.lstrip()
        if not s or s[0] in "#|!>" or s.startswith(("- ", "* ")) or b.startswith("    ") or re.match(r"\d+\. ", s):
            out.append(b)
        else:
            out.extend(split_paragraph(b))
    return "\n\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
        t = open(f, encoding="utf-8").read()
        new = chunk(t)
        if dry:
            for b in re.split(r"\n\s*\n", t):
                parts = split_paragraph(b) if b and b[0] not in "#|! " and not b.startswith(("- ", "* ")) else [b]
                for a, c in zip(parts, parts[1:]):
                    print(f"{f}: …{' '.join(a.split()[-6:])}  ||  {' '.join(c.split()[:6])}…")
        else:
            open(f, "w", encoding="utf-8").write(new)
