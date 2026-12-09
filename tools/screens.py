"""Split a lesson's Markdown into screen-sized sections.

Every ## or ### heading starts a new screen. A section under MIN_WORDS joins its
neighbor: it rides forward when it introduces the subsections below it (or opens the
lesson), and otherwise folds back into the screen before it.
"""
import re

MIN_WORDS = 120


def _level(part):
    m = re.match(r"(#{2,3}) ", part)
    return len(m.group(1)) if m else 1


def _words(s):
    s = re.sub(r'(?m)^!!! keypoints.*\n(?:    .*\n?)*', "", s)
    return len(re.sub(r"[#*|>!-]", " ", s).split())


def split_screens(text):
    parts = [p for p in re.split(r"(?m)^(?=#{2,3} )", text) if p.strip()]
    screens, carry = [], ""
    for i, p in enumerate(parts):
        body = carry + p
        carry = ""
        nxt = parts[i + 1] if i + 1 < len(parts) else None
        if _words(body) >= MIN_WORDS or nxt is None and not screens:
            screens.append(body)
        elif nxt is not None and (not screens or _level(nxt) > _level(p)):
            carry = body.rstrip() + "\n\n"
        elif screens:
            screens[-1] = screens[-1].rstrip() + "\n\n" + body
        else:
            carry = body.rstrip() + "\n\n"
    if carry:
        screens.append(carry)
    return [s.strip() + "\n" for s in screens]
