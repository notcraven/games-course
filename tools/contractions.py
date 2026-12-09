"""Contraction pass for the manuscript (Cort, December 4, 2026: approachable and conversational).

Usage: python contractions.py EXPORT FIRST_CHAPTER LAST_CHAPTER OUT.json
Scans chapter text (skipping headings, reference lists, and anything inside curly quotes)
and writes replaceAllText requests whose find text is the shortest unique window around each phrase.
"""
import json, re, sys

NEG = {"do not": "don’t", "does not": "doesn’t", "did not": "didn’t", "is not": "isn’t",
       "are not": "aren’t", "was not": "wasn’t", "were not": "weren’t", "cannot": "can’t",
       "will not": "won’t", "would not": "wouldn’t", "should not": "shouldn’t",
       "could not": "couldn’t", "has not": "hasn’t", "have not": "haven’t", "had not": "hadn’t"}
PRON = {"it is": "it’s", "that is": "that’s", "there is": "there’s", "what is": "what’s",
        "you are": "you’re", "they are": "they’re", "we are": "we’re", "I am": "I’m",
        "you will": "you’ll", "they will": "they’ll", "we will": "we’ll",
        "you have been": "you’ve been", "they have been": "they’ve been", "we have been": "we’ve been",
        "I have been": "I’ve been"}
SKIP_BEFORE = {"who", "what", "where", "how", "whoever", "whatever", "wherever", "as", "way", "than"}
SKIP_AFTER = {"and", "or", "but", "because", "than", "so", "too", "not"}
CLAUSE = {"why", "how", "what", "whatever", "and", "but", "or", "so", "because", "if", "when", "while", "that", "where", "since", "unless", "whether", "although", "though", "then", "now", "yet", "until", "once"}
PREP = {"on", "in", "of", "with", "about", "to", "for", "from", "at", "by", "into", "onto", "through", "without", "around", "under", "over", "like", "do", "does", "did", "make", "makes", "call", "calls", "explore", "name", "names"}
KEEP = ["Everything was not fine"]  # full form carries emphasis

PAT = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(list(NEG) + list(PRON), key=len, reverse=True)) + r")\b", re.I)
PAT_LET = re.compile(r"\bLet us\b")


def cells(l):
    s = l.strip()
    if s.startswith("|") and s.endswith("|"):
        parts = [c.strip().replace("\\", "").replace("*", "") for c in s[1:-1].split(" | ")]
    else:
        parts = [re.sub(r"^(?:[-*] |\d+\. )", "", s.replace("\\", "").replace("*", ""))]  # list markers aren't doc text
    # callout boxes lose their internal line breaks in the export ("NoteIf", "asked.Her");
    # treat those glued joins as boundaries so no window crosses one
    return [q for p in parts for q in re.split(r"(?<=[a-z.?!:”)])(?=[A-Z“])", p)]


def contract(phrase):
    low = phrase.lower()
    rep = NEG.get(low) or PRON.get(low) or PRON.get(phrase)
    if rep is None:
        return None
    return rep[0].upper() + rep[1:] if phrase[0].isupper() else rep


def quoted(seg, i):
    return seg[:i].count("“") > seg[:i].count("”")


def ok(seg, m):
    phrase = m.group(1)
    if phrase.lower() in NEG:
        return True
    before = re.findall(r"[A-Za-z’']+", seg[:m.start()])
    after = re.match(r"\s+([A-Za-z’']+)", seg[m.end():])
    if not after:  # end of clause: “who they are.”
        return False
    tail = seg[m.end():].lstrip()
    if phrase.lower() in ("you are", "they are", "we are", "it is", "that is") and re.match(r"(now|today|here|there|then)\b", tail):
        return False  # "the person they are now."
    if after.group(1).lower() in SKIP_AFTER and phrase.lower() not in ("it is", "that is", "there is", "what is"):
        return False
    if phrase.lower() == "that is" and seg[m.end():m.end() + 1] == ",":
        return False
    if phrase.lower() == "it is" and before and seg[:m.start()].rstrip()[-1:].isalpha():
        # "work on it is supervision", "explores it is being": here "it" is an object, so keep "it is"
        # only after a clause opener; otherwise "it" may be an object ("fix it is the", "mourning it is")
        if before[-1].lower() not in CLAUSE:
            return False
    if phrase.lower() == "there is":  # only the existential "there is", not a place ("arriving there is")
        prev = seg[:m.start()].rstrip()
        if prev and prev[-1] not in ",;:.(—–" and (not before or before[-1].lower() not in CLAUSE):
            return False
    if before and before[-1].lower() in SKIP_BEFORE:
        return False
    if len(before) >= 2 and before[-2].lower() in SKIP_BEFORE and before[-1].lower() in ("the", "a"):
        return False
    return True


def main():
    src, first, last, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    prior = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else []  # requests already in the doc
    lines = open(src).read().split("\n")
    heads = {int(m.group(1)): i for i, l in enumerate(lines) if (m := re.match(r"^#? ?(?:CHAPTER|Chapter) (\d+)$", l.strip()))}
    flat = [(i, c) for i, l in enumerate(lines) for c in cells(l)]
    joined = "\n".join(c for _, c in flat)
    old_text = []
    for q in prior:  # apply earlier suggestions, fenced so no new window crosses them
        f, r = q["replaceAllText"]["containsText"]["text"], q["replaceAllText"]["replaceText"]
        assert joined.count(f) == 1, f
        joined = joined.replace(f, "\x01" + r + "\x01")
        old_text.append(f)
    segs = joined.split("\n")
    by_line = {}
    for (i, _), sg in zip(flat, segs):
        by_line.setdefault(i, []).extend(sg.split("\x01"))
    # Docs still sees the deleted side of pending suggestions, so count against it too
    doc = joined.replace("\x01", "") + "\n" + "\n".join(old_text)
    reqs, skipped, per = [], [], {}
    for ch in range(first, last + 1):
        a, b = heads[ch], heads[ch + 1]
        in_refs = False
        for li in range(a, b):
            st = lines[li].strip()
            if re.match(r"^#+ References", st):
                in_refs = True
            if in_refs or not st or st.startswith("#") or set(st) <= set("|:- "):
                continue
            for seg in by_line.get(li, []):
                cur, pos, guard, last = seg, 0, 0, None
                while True:
                    m = PAT.search(cur, pos) or None
                    ml = PAT_LET.search(cur, pos)
                    if ml and (not m or ml.start() < m.start()):
                        m, rep = ml, "Let’s"
                        phrase_ok = not quoted(cur, ml.start())
                    elif m:
                        rep = contract(m.group(1))
                        phrase_ok = rep and not quoted(cur, m.start()) and ok(cur, m) and not any(k in cur[max(0, m.start() - 40):m.end() + 40] and m.group(1) in k for k in KEEP)
                    else:
                        break
                    if not phrase_ok:
                        pos = m.end(); continue
                    if m.start() < guard and last:
                        # phrase starts inside the previous window: fold it into that request
                        e = m.end()
                        while doc.count(cur[last["s"]:e]) != 1 and e < len(cur):
                            ne_ = cur.find(" ", e + 1); e = len(cur) if ne_ == -1 else ne_
                        tail_old = cur[last["s"] + len(last["new"]):e]
                        repl = cur[last["s"]:m.start()] + rep + cur[m.end():e]
                        doc = doc.replace(cur[last["s"]:e], repl, 1)
                        reqs[last["i"]] = {"replaceAllText": {"containsText": {"text": last["old"] + tail_old, "matchCase": True}, "replaceText": repl}}
                        last = {"s": last["s"], "old": last["old"] + tail_old, "new": repl, "i": last["i"]}
                        cur = cur[:last["s"]] + repl + cur[e:]
                        guard = last["s"] + len(repl); pos = m.start() + len(rep)
                        continue
                    # grow a window of whole words until unique in the simulated doc
                    # never reach back into text changed by an earlier request in this segment:
                    # Docs can't match across a pending suggestion's edge
                    s, e = m.start(), m.end()
                    while True:
                        win = cur[s:e]
                        if doc.count(win) == 1:
                            break
                        ns = cur.rfind(" ", 0, max(s - 1, 0)) + 1 if s > 0 else 0
                        if ns < guard:
                            ns = s
                        ne_ = cur.find(" ", e + 1); ne_ = len(cur) if ne_ == -1 else ne_
                        if (ns, ne_) == (s, e):
                            win = None; break
                        s, e = ns, ne_
                    if win is None:
                        skipped.append(cur[max(0, m.start() - 40):m.end() + 40]); pos = m.end(); continue
                    new = win[:m.start() - s] + rep + win[m.end() - s:]
                    doc = doc.replace(win, new, 1)
                    reqs.append({"replaceAllText": {"containsText": {"text": win, "matchCase": True}, "replaceText": new}})
                    last = {"s": s, "old": win, "new": new, "i": len(reqs) - 1}
                    per[ch] = per.get(ch, 0) + 1
                    cur = cur[:s] + new + cur[e:]
                    pos = m.start() + len(rep)
                    guard = s + len(new)
    json.dump(reqs, open(out, "w"), ensure_ascii=False, indent=0)
    print("requests:", len(reqs), per)
    print("skipped (no unique window):", len(skipped))
    for k in skipped[:20]:
        print("  ", k)


if __name__ == "__main__":
    main()
