"""Cross-check in-text citations against references.md for one module: python tools/check_citations.py 13. Expect a few false positives (possessives, group authors with abbreviations)."""
import re,sys,glob
m=sys.argv[1]
text=' '.join(open(f).read() for f in glob.glob(f'content/modules/{m}/lesson-*.md'))
text+=open(f'content/modules/{m}/module.yml').read() if __import__('os').path.exists(f'content/modules/{m}/module.yml') else ''
refs=[e for e in open(f'content/modules/{m}/references.md').read().split('\n\n') if e.strip()]
def rkey(e):
    y=re.search(r'\((\d{4}[a-z]?|n\.d\.)',e).group(1)
    first=re.split(r',|\.\s\(',e)[0].strip()
    return first,y
cites=set()
for grp in re.findall(r'\(([^()]*(?:\d{4}|n\.d\.)[^()]*)\)',text):
    for c in grp.split(';'):
        mm=re.search(r'([A-Z][\w’\'\- ]+?|[a-z]+)(?: et al\.| & [\w’\- ]+| and [\w’\- ]+)?, (\d{4}[a-z]?|n\.d\.)',c)
        if mm: cites.add((mm.group(1).strip().split(' [')[0],mm.group(2)))
for mm in re.finditer(r'([A-Z][\w’\'\-]+)(?: et al\.| and [A-Z][\w’\-]+| & [A-Z][\w’\-]+)? \((\d{4}[a-z]?)',text): cites.add((mm.group(1),mm.group(2)))
for mm in re.finditer(r'([A-Z][\w’\'\-]+), [A-Z][\w’\-]+,? and ([A-Z][\w’\-]+) \((\d{4})',text):
    cites.discard((mm.group(2),mm.group(3))); cites.add((mm.group(1),mm.group(3)))
rk=[rkey(e) for e in refs]
def match(c): return any((c[0] in f or f.split()[-1]==c[0].split()[-1]) and c[1]==y for f,y in rk)
print('CITED, NO ENTRY:',sorted(c for c in cites if not match(c)))
def used(f,y): return any((c[0] in f or f.split()[-1]==c[0].split()[-1]) and c[1]==y for c in cites)
print('ENTRY, NOT CITED:',[f'{f} {y}' for f,y in rk if not used(f,y)])
