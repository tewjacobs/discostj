# Ordena lo leído de Marketplace (crudo/disco_*.json) y arma:
#   catalogo.json  -> datos ordenados (lo usa la página)
#   catalogo.csv   -> una fila por disco (abre con Numbers/Excel)
#   equipos.json   -> los equipos (de crudo_equipos/ y algunos de crudo/)
#   sitio/index.html -> la página para ver en el navegador
#   docs/            -> la página para GitHub Pages (con fotos livianas)
# Regla: solo se usa lo que dice la publicación. Si un dato no se puede
# leer con seguridad, queda vacío (nunca se inventa).
# Uso: python3 armar.py
import csv, glob, json, os, re, subprocess, urllib.parse
from generos import generos, cargar_manual

GUION = ' – '  # el guion largo que usa Discogs
VIDEOS = json.load(open('videos.json')) if os.path.exists('videos.json') else {}  # de buscar_videos.py


def precio(p, cual=0):
    # Facebook pega el precio actual y el anterior (tachado): "ARS30,000ARS40,000"
    montos = re.findall(r'[\d.,]+', p or '')
    if len(montos) <= cual:
        return None
    n = re.sub(r'\D', '', montos[cual])
    return int(n) if n else None


def formato(lineas, titulo):
    for l in lineas:
        m = re.match(r'\s*(Vinyl|CD|Cassette|LP)\b', l)
        if m:
            return {'Vinyl': 'Vinilo', 'LP': 'Vinilo', 'CD': 'CD', 'Cassette': 'Cassette'}[m.group(1)], l.strip()
    t = titulo.lower()
    if 'cassette' in t:
        return 'Cassette', ''
    if re.search(r'\bcd\b', t):
        return 'CD', ''
    if re.search(r'vinilo|\blp\b|12"|7"|\b12\b', t):
        return 'Vinilo', ''
    return '', ''


def temas(lineas, desde=None):
    # desde = renglón del formato: abajo de él también se aceptan temas
    # separados por espacio ("B4 Tema"), no solo por tabulación.
    salida = []
    for i, l in enumerate(lineas):
        m = re.match(r'^\s*([A-H]\d{0,2}[a-z]?|\d{1,2}[a-z]?|[A-H][A-H]?)\t+(.+)$', l)
        if not m and desde is not None and i > desde:
            m = re.match(r'^\s*([A-H]\d{1,2}|\d{1,2})\s+(?!x\b)([^\d\s].*)$', l)
        if not m:
            continue
        partes = [p.strip() for p in m.group(2).split('\t') if p.strip()]
        dur = ''
        if partes and re.fullmatch(r'\d{1,2}:\d\d', partes[-1]):
            dur = partes.pop()
        elif i + 1 < len(lineas) and re.fullmatch(r'\s*\d{1,2}:\d\d\s*', lineas[i + 1]):
            dur = lineas[i + 1].strip()
        if not partes:
            continue
        artista = ''
        if len(partes) >= 2 and partes[0].endswith('–'):
            artista = partes.pop(0).rstrip('–').strip().rstrip('*')
        nombre = ' '.join(partes)
        if not artista and GUION in nombre:
            artista, nombre = [x.strip() for x in nombre.split(GUION, 1)]
            artista = artista.rstrip('*')
        m2 = re.match(r'^(.*\S)\s+(\d{1,2}:\d\d)$', nombre)
        if m2 and not dur:
            nombre, dur = m2.group(1), m2.group(2)
        salida.append({'lado': m.group(1), 'artista': artista, 'tema': nombre, 'duracion': dur})
    return salida


def ordenar(d):
    desc = d.get('descripcion', '')
    L = desc.split('\n')
    artista = titulo = sello = catalogo = ''
    # Formato Discogs: "Artista – Título", después "Sello – Número de catálogo"
    # y enseguida el renglón del formato (Vinyl, CD...). Si no está ese
    # orden, no se adivina nada.
    fi = next((i for i, l in enumerate(L) if re.match(r'\s*(Vinyl|CD|Cassette|LP)\b', l)), None)
    if fi is not None:
        # El primer renglón "X – Y" es artista y título; el siguiente con
        # guion largo es el sello (a veces siguen más sellos o una serie:
        # esos no se usan).
        previas = [i for i in range(0, fi) if (GUION in L[i] or ' - ' in L[i]) and '\t' not in L[i]]
        # Si hay un solo renglón así (y con guion largo), es el sello: la
        # publicación no trae renglón de artista.
        antes = [i for i in previas[1:] if GUION in L[i]]
        if not antes and len(previas) == 1 and GUION in L[previas[0]] and previas[0] >= fi - 4:
            antes, previas = previas, []
        if antes:
            m = re.match(r'(?:Label:\s*)?(.+?) – ([^,]+)', L[antes[0]].strip())
            if m:
                sello, catalogo = m.group(1).strip(), m.group(2).strip()
        if previas:
            artista, titulo = [x.strip() for x in re.split(r' [–-] ', L[previas[0]], maxsplit=1)]
        artista = re.sub(r'\*$', '', artista)
        sello = re.sub(r'\*$', '', sello)
        if catalogo.lower() in ('none', '[hidden information]'):
            catalogo = ''
    anio = next((l.strip() for l in L if re.fullmatch(r'\s*(19[4-9]\d|20[0-2]\d)\s*', l)), '')
    fmt, fmt_detalle = formato(L, d['titulo'])
    lista = temas(L, fi)
    return {
        'id': d['id'], 'link': d['link'], 'titulo_publicacion': d['titulo'],
        'artista': artista, 'titulo': titulo, 'sello': sello, 'catalogo': catalogo,
        'anio': anio, 'formato': fmt, 'formato_detalle': fmt_detalle,
        'estado': d.get('estado', ''), 'precio_ars': precio(d.get('precio')), 'precio_anterior': precio(d.get('precio'), 1),
        'ubicacion': d.get('ubicacion', ''), 'leido_el': d.get('leido_el', ''),
        'descripcion': desc, 'temas': lista,
        'fotos': sorted(glob.glob(f"fotos/{d['id']}/*.jpg"), key=lambda p: int(os.path.basename(p)[:-4])),
    }


GENERICAS = {'the', 'and', 'mix', 'feat', 'featuring', 'remix', 'version', 'original', 'instrumental', 'radio', 'edit',
             'clean', 'dirty', 'vocal', 'club', 'dub', 'explicit', 'album', 'acapella', 'acappella', 'accapella', 'extended',
             'main', 'single', 'live', 'intro', 'outro', 'part', 'with', 'from', 'for', 'you', 'your'}


def palabras(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', (s or '').lower()).encode('ascii', 'ignore').decode()
    return {w for w in re.findall(r'[a-z0-9]+', s) if len(w) > 2 and w not in GENERICAS}


def coincide(tema, titulo_video):
    # Video directo solo si al menos la mitad de las palabras propias del
    # tema aparecen en el título del video (las genéricas no cuentan).
    p = palabras(tema)
    if not p:
        return False
    return len(p & palabras(titulo_video)) >= max(1, (len(p) + 1) // 2)


from versiones import misma_version


def busquedas(disco):
    # Links de BÚSQUEDA (no inventan un video): YouTube y Rate Your Music.
    base = disco['artista'] or ''
    for t in disco['temas']:
        q = f"{t['artista'] or base} {t['tema']}".strip()
        v = VIDEOS.get(q)
        if v and v['id'] and (t['artista'] or base) and coincide(t['tema'], v['titulo']):
            t['youtube'], t['video'] = 'https://www.youtube.com/watch?v=' + v['id'], True
            t['video_titulo'] = v['titulo']
            t['parecido'] = not misma_version(t['tema'], v['titulo'])  # mismo tema, quizás otra versión
        else:
            t['youtube'], t['video'] = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote_plus(q), False
    q = f"{disco['artista']} {disco['titulo']}".strip() if disco['artista'] else ' '.join(disco['titulo_publicacion'].split()[:6])
    disco['youtube'] = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote_plus(q)
    disco['rym'] = 'https://rateyourmusic.com/search?searchtype=l&searchterm=' + urllib.parse.quote_plus(q)


def plano(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def equipo(d):
    # Equipos (válvulas, parlantes, pedales...): la publicación empieza con
    # "Brand" y la marca; el renglón siguiente es el modelo solo si nombra la
    # marca (ej. "JBL ARC 50"). Si no, se muestra el título de la publicación.
    L = [l.strip() for l in (d.get('descripcion') or '').split('\n')]
    marca = modelo = ''
    if len(L) > 1 and L[0] == 'Brand':
        marca, L = L[1], L[2:]
        if L and len(L[0]) <= 45 and plano(marca) in plano(L[0]):
            modelo, L = L[0], L[1:]
    return {
        'id': d['id'], 'link': d['link'], 'seccion': 'equipos', 'titulo_publicacion': d['titulo'],
        'artista': marca, 'titulo': modelo or d['titulo'], 'marca': marca, 'modelo': modelo,
        'formato': 'Equipo', 'anio': '', 'sello': '', 'catalogo': '', 'generos': [], 'temas': [], 'tags': d.get('tags', []),
        'estado': d.get('estado', ''), 'precio_ars': precio(d.get('precio')), 'precio_anterior': precio(d.get('precio'), 1),
        'ubicacion': d.get('ubicacion', ''), 'leido_el': d.get('leido_el', ''),
        'descripcion': '\n'.join(L).strip(),
        'fotos': sorted(glob.glob(f"fotos/{d['id']}/*.jpg"), key=lambda p: int(os.path.basename(p)[:-4])),
    }


def main():
    orden = [l.strip().rstrip('/').split('/')[-1] for l in open('links.txt')]
    discos = []
    manual = cargar_manual()
    # Publicaciones de la cuenta que NO son discos (el usuario pidió sacarlas)
    no_discos = {'1610779743961142', '1543745010041844',  # parlantes DAS, zapatillas Harley
                 '1206011335931634', '1388506379797534',  # válvulas Tungsram, Genalex
                 '1713067346618815', '3625737527582299'}  # amplificador Onkyo, Sonos Port
    for f in glob.glob('crudo/disco_*.json'):
        d = ordenar(json.load(open(f)))
        if d['id'] in no_discos or d['id'] not in orden:  # no es disco, o ya no está publicado (vendido)
            continue
        busquedas(d)
        d['generos'] = generos(d, manual)
        discos.append(d)
    discos.sort(key=lambda d: orden.index(d['id']) if d['id'] in orden else 9999)
    json.dump(discos, open('catalogo.json', 'w'), ensure_ascii=False, indent=1)

    # Equipos: los de Teo (crudo_equipos/, solo los que siguen en links_equipos.txt)
    # y los de la cuenta del papá que no son discos (menos las zapatillas, y los
    # parlantes DAS que están repetidos en la cuenta de Teo).
    orden_eq = [l.strip().rstrip('/').split('/')[-1] for l in open('links_equipos.txt')]
    equipos = [equipo(json.load(open(f))) for f in glob.glob('crudo_equipos/disco_*.json')]
    equipos = [e for e in equipos if e['id'] in orden_eq]
    equipos.sort(key=lambda e: orden_eq.index(e['id']))
    del_papa = ['1206011335931634', '1388506379797534', '1713067346618815', '3625737527582299']
    equipos += [equipo(json.load(open(f'crudo/disco_{i}.json'))) for i in del_papa if i in orden]
    json.dump(equipos, open('equipos.json', 'w'), ensure_ascii=False, indent=1)

    cols = ['id', 'link', 'artista', 'titulo', 'sello', 'catalogo', 'anio', 'formato', 'formato_detalle', 'generos',
            'estado', 'precio_ars', 'ubicacion', 'cant_temas', 'temas', 'cant_fotos', 'titulo_publicacion', 'leido_el']
    with open('catalogo.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for d in discos:
            w.writerow({**{k: d.get(k, '') for k in cols}, 'cant_temas': len(d['temas']), 'cant_fotos': len(d['fotos']), 'generos': ', '.join(d['generos']),
                        'temas': ' | '.join(f"{t['lado']} {t['tema']}" for t in d['temas'])})

    os.makedirs('sitio', exist_ok=True)
    datos = json.dumps(discos + equipos, ensure_ascii=False).replace('</', '<\\/')
    html = open('plantilla.html').read().replace('/*DATOS*/[]', datos)
    open('sitio/index.html', 'w').write(html)

    # Versión para publicar en claude.ai: sin <html>/<head>/<body> (los pone
    # claude.ai), datos en archivo aparte y fotos livianas en publicar/fotos.
    os.makedirs('publicar', exist_ok=True)
    pub = open('plantilla.html').read()
    for quitar in ['<!doctype html>\n', '<html lang="es">\n', '<head>\n', '<meta charset="utf-8">\n',
                   '<meta name="viewport" content="width=device-width, initial-scale=1">\n',
                   '</head>\n', '<body>\n', '</body>\n', '</html>\n']:
        assert quitar in pub, quitar
        pub = pub.replace(quitar, '', 1)
    pub = pub.replace('<script>', '<script type="module">', 1)
    pub = pub.replace('const DISCOS = /*DATOS*/[];', "const DISCOS = await (await fetch('catalogo.json')).json();")
    pub = pub.replace("const foto = p => '../' + p;", 'const foto = p => p;')
    open('publicar/index.html', 'w').write(pub)
    json.dump(discos, open('publicar/catalogo.json', 'w'), ensure_ascii=False)

    # Versión para GitHub Pages (docs/): página completa con los datos adentro
    # y fotos livianas (600 px) en docs/fotos. Achica solo las que faltan.
    os.makedirs('docs', exist_ok=True)
    open('docs/index.html', 'w').write(html.replace("const foto = p => '../' + p;", 'const foto = p => p;'))
    open('docs/.nojekyll', 'w').close()  # que GitHub sirva los archivos tal cual
    for d in discos + equipos:
        for p in d['fotos']:
            chica = 'docs/' + p
            if not os.path.exists(chica):
                os.makedirs(os.path.dirname(chica), exist_ok=True)
                subprocess.run(['sips', '-Z', '600', '-s', 'format', 'jpeg', '-s', 'formatOptions', 'normal',
                                p, '--out', chica], check=True, capture_output=True)

    n = len(discos)
    print(f'discos: {n}')
    for campo in ['artista', 'sello', 'catalogo', 'anio', 'formato']:
        print(f'  sin {campo}: {sum(1 for d in discos if not d[campo])}')
    print(f'  sin temas: {sum(1 for d in discos if not d["temas"])}')
    print(f'  sin género: {sum(1 for d in discos if not d["generos"])}')
    print(f'  sin fotos: {sum(1 for d in discos if not d["fotos"])}')
    print(f'equipos: {len(equipos)}, sin modelo: {sum(1 for e in equipos if not e["modelo"])}')
    print('  formatos:', {f: sum(1 for d in discos if d['formato'] == f) for f in {d['formato'] for d in discos}})


main()
