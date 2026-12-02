import re, json, sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
segs = []
def keep(t):
    t2 = t.strip()
    return t2 and re.search(r'[A-Za-zÁÉÍÓÚáéíóúñÑ]', t2) and not t2.startswith(('http', 'data:'))
# text nodes outside script/style
parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', s, flags=re.S)
for p in parts:
    if p.startswith('<'):
        if p.startswith('<script') and 'application/ld+json' in p:
            for m in re.finditer(r'"(name|description|text|headline|alternateName|about)"\s*:\s*"((?:[^"\\]|\\.)*)"', p):
                if keep(m.group(2)): segs.append(json.loads('"' + m.group(2) + '"'))
        elif not p.startswith(('<script', '<style')):
            for m in re.finditer(r'\b(content|alt|title|aria-label|placeholder)="([^"]*)"', p):
                if keep(m.group(2)) and not re.match(r'^[\w\-\.:/,;= ]+$', m.group(2)) or (m.group(1) in ('alt','title','aria-label') and keep(m.group(2))):
                    segs.append(m.group(2))
        continue
    if keep(p): segs.append(p.strip())
uniq = list(dict.fromkeys(segs))
json.dump(uniq, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(uniq), sum(len(x) for x in uniq))
