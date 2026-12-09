"""Render a course module (module.yml + lesson-K.md + references.md) as HTML for a Google Doc."""
import sys, re, yaml, markdown
from pathlib import Path
d = Path(sys.argv[1]); out = sys.argv[2]
m = yaml.safe_load((d / "module.yml").read_text())
md = lambda t: markdown.markdown(t, extensions=["admonition", "sane_lists", "tables"])
def adm(html):
    # admonitions -> plain bold label + content
    html = re.sub(r'<div class="admonition [^"]*">\s*<p class="admonition-title">(.*?)</p>', r'<p><b>\1</b></p>', html)
    return html.replace("</div>", "")
H = [f"<html><body><h1>Module {m['number']}: {m['title']}</h1>",
     f"<p><i>Tagline: {m['subtitle']}</i></p><p><i>Estimated time: {m['time']}</i></p>",
     "<h2>Learning objectives</h2><p>By the end of this module, you'll be able to:</p><ul>"
     + "".join(f"<li>{o}</li>" for o in m["objectives"]) + "</ul>",
     "<h2>Opening case</h2>" + md(m["opening"]), "<h2>Step 1: Read</h2>"]
for i, les in enumerate(m["lessons"], 1):
    body = (d / f"{les['slug']}.md").read_text()
    body = re.sub(r"(?m)^### ", "#### ", body); body = re.sub(r"(?m)^## ", "### ", body)
    H.append(f"<h3>Lesson {m['number']}.{i}: {les['title'][0].upper()+les['title'][1:]}</h3><p><i>{les['summary']}</i></p>")
    H.append(adm(md(body)))
    c = les["check"]
    H.append(f"<p><b>Quick check:</b> {c['prompt']}</p><ul>" + "".join(
        f"<li>{o['text']}{' <i>(Correct)</i>' if o.get('correct') else ''}. <i>Feedback: {o['feedback']}</i></li>" for o in c["options"]) + "</ul>")
H.append(f"<h2>Step 2: Practice</h2><p><i>{m['practice']['intro']}</i></p>")
for k, s in enumerate(m["practice"]["scenarios"], 1):
    H.append(f"<h3>Scenario {k}: {s['title']}</h3><p>{s['setup']}</p>")
    for j, o in enumerate(s["options"]):
        H.append(f"<p><b>Response {'ABC'[j]}:</b> {o['text']}{' <i>(Strongest)</i>' if o.get('best') else ''}</p><p><i>Feedback: {o['feedback']}</i></p>")
q = m["quiz"]
H.append(f"<h2>Step 3: Check</h2><p><i>{q['intro']} Answer order is shuffled on the site.</i></p><ol>")
for x in q["questions"]:
    H.append(f"<li>{x['prompt']}<ul>" + "".join(f"<li>{o['text']}{' <i>(Correct)</i>' if o.get('correct') else ''}</li>" for o in x["options"]) + f"</ul><p><i>Explanation: {x['explanation']}</i></p></li>")
H.append("</ol><h2>Step 4: Reflect</h2>")
cr = m["case_return"]
H.append(f"<h3>Back to the opening case</h3><p>{cr['intro']}</p><ul>" + "".join(f"<li>{x}</li>" for x in cr["questions"]) + "</ul>")
H.append("<h3>Takeaways</h3><ul>" + "".join(f"<li>{x}</li>" for x in m["takeaways"]) + "</ul>")
H.append("<h3>Closing</h3>" + md(m["closing"]))
H.append(f"<h3>Reflection questions</h3><p><i>{m['reflection']['intro']}</i></p><ul>" + "".join(f"<li>{x}</li>" for x in m["reflection"]["questions"]) + "</ul>")
refs = (d / "references.md").read_text().strip().split("\n\n")
H.append("<h2>References</h2>" + "".join(markdown.markdown(r) for r in refs) + "</body></html>")
html = "\n".join(H)
# curly quotes for straight ones in text (outside tags)
parts = re.split(r"(<[^>]+>)", html)
for i, p in enumerate(parts):
    if not p.startswith("<"):
        p = re.sub(r"(^|[\s(\[“])'", r"\1‘", p).replace("'", "’")
        p = re.sub(r'(^|[\s(\[])"', r"\1“", p).replace('"', "”")
        parts[i] = p
Path(out).write_text("".join(parts))
print(len(html.split()), "words-ish")
