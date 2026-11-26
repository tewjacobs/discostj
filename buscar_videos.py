# Para cada tema de catalogo.json busca en YouTube y guarda el PRIMER video
# en videos.json (con su título, para poder controlar). Se puede cortar y
# volver a correr: saltea lo que ya buscó.
# Uso: python3 buscar_videos.py   (después: python3 armar.py)
import json, os, re, time, unicodedata, urllib.parse, urllib.request

ARCH = 'videos.json'
videos = json.load(open(ARCH)) if os.path.exists(ARCH) else {}


def palabras(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return {w for w in re.findall(r'[a-z0-9]+', s) if len(w) > 2 and w not in ('the', 'and', 'mix', 'feat', 'remix', 'version', 'original')}


def primero(q):
    url = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote_plus(q)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en'})
    h = urllib.request.urlopen(req, timeout=20).read().decode('utf-8', 'ignore')
    m = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})"', h)
    if not m:
        return None, None
    t = re.compile(r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"').search(h, m.end())
    return m.group(1), (json.loads('"' + t.group(1) + '"') if t else '')


discos = json.load(open('catalogo.json'))
pendientes = [(d, t) for d in discos for t in d['temas']]
hechos = 0
for d, t in pendientes:
    q = f"{t['artista'] or d['artista']} {t['tema']}".strip()
    if q in videos and videos[q]['id']:
        continue  # ya tiene video (los vacíos se reintentan)
    try:
        vid, tit = primero(q)
    except Exception as e:
        print('error', q, e)
        time.sleep(5)
        continue
    # "dudoso" si el título del video no comparte ninguna palabra con el tema
    dudoso = not vid or not (palabras(t['tema']) & palabras(tit or ''))
    videos[q] = {'id': vid, 'titulo': tit, 'dudoso': dudoso}
    hechos += 1
    if hechos % 20 == 0:
        json.dump(videos, open(ARCH, 'w'), ensure_ascii=False, indent=1)
        print(hechos, 'buscados')
    time.sleep(1.2)
json.dump(videos, open(ARCH, 'w'), ensure_ascii=False, indent=1)
print('listo:', len(videos), 'temas;', sum(1 for v in videos.values() if v['dudoso']), 'dudosos')
