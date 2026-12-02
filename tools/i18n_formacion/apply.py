import re, json, sys
src, mapf, lang, slug, course, out = sys.argv[1:7]
s = open(src, encoding='utf-8').read(); M = json.load(open(mapf, encoding='utf-8'))
def keep(t):
    t2 = t.strip()
    return t2 and re.search(r'[A-Za-zÁÉÍÓÚáéíóúñÑ]', t2) and not t2.startswith(('http', 'data:'))
def tr_text(p):
    t = p.strip()
    if keep(t) and t in M:
        i = p.find(t); return p[:i] + M[t] + p[i+len(t):]
    return p
def tr_attr(m):
    v = m.group(2)
    return f'{m.group(1)}="{M.get(v, v)}"' if keep(v) else m.group(0)
def tr_ld(m):
    v = json.loads('"' + m.group(2) + '"')
    if keep(v) and v in M:
        return f'"{m.group(1)}": ' + json.dumps(M[v], ensure_ascii=False)
    return m.group(0)
parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', s, flags=re.S)
res = []
for p in parts:
    if p.startswith('<'):
        if p.startswith('<script') and 'application/ld+json' in p:
            p = re.sub(r'"(name|description|text|headline|alternateName|about)"\s*:\s*"((?:[^"\\]|\\.)*)"', tr_ld, p)
        elif not p.startswith(('<script', '<style')):
            p = re.sub(r'\b(content|alt|title|aria-label|placeholder)="([^"]*)"', tr_attr, p)
        res.append(p)
    else:
        res.append(tr_text(p))
h = ''.join(res)
h = re.sub(r'<html lang="[^"]*"', f'<html lang="{lang}"', h, count=1)
h = h.replace('https://www.walambcn.com/formacion-suelo-pelvico', f'https://www.walambcn.com/{slug}')
h = h.replace('https://www.walambcn.com/formacion-avanzada-internacional-osteopatia-urogenital-salud-pelvica', f'https://www.walambcn.com/{course}')
h = re.sub(r'"inLanguage"\s*:\s*"[^"]*"', f'"inLanguage": "{lang}"', h)
open(out, 'w', encoding='utf-8').write(h)
left = [t for t in M if keep(t) and M[t] != t and t in h and len(t) > 25]
print(out, len(h), 'spanish leftovers (>25 chars):', len(left))
