# Saca los géneros de cada disco, SOLO de lo que dice la publicación:
#  - los renglones de género/estilo copiados de Discogs en la descripción
#  - las palabras de género que el papá puso en el título de la publicación
# Correcciones a mano (confirmadas en Discogs/RYM o por el papá) van en
# generos_manual.json: {"<id>": ["Rock", "Hard Rock"]} reemplaza todo.
import json, os, re, unicodedata

# palabra o frase (minúscula, sin acentos) -> nombre que se muestra
VOCAB = {
    'hip hop': 'Hip Hop', 'hip-hop': 'Hip Hop', 'hiphop': 'Hip Hop', 'rap': 'Rap', 'gangsta': 'Gangsta',
    'gangsta rap': 'Gangsta', 'pop rap': 'Rap', 'conscious': 'Conscious', 'hardcore hip-hop': 'Hip Hop',
    'east coast': 'East Coast', 'west coast': 'West Coast', 'g-funk': 'G-Funk', 'boom bap': 'Boom Bap',
    'cut-up/dj': 'Turntablism', 'turntablism': 'Turntablism', 'dj battle tool': 'Turntablism',
    'r&b': 'R&B', 'rnb': 'R&B', 'contemporary r&b': 'R&B', 'new jack': 'New Jack Swing', 'new jack swing': 'New Jack Swing',
    'funk / soul': 'Funk / Soul', 'funk': 'Funk', 'soul': 'Soul', 'disco': 'Disco', 'urban': 'R&B',
    'reggae': 'Reggae', 'ragga': 'Dancehall', 'dancehall': 'Dancehall', 'ska': 'Ska', 'dub': 'Dub', 'roots': 'Roots Reggae',
    'electronic': 'Electrónica', 'electronica': 'Electrónica', 'house': 'House', 'deep house': 'House', 'tech house': 'Tech House',
    'progressive house': 'House', 'acid house': 'House', 'garage house': 'House', 'euro house': 'House', 'hard house': 'House',
    'electro house': 'House', 'chicago house': 'House', 'tribal': 'House',
    'techno': 'Techno', 'minimal': 'Minimal', 'minimal techno': 'Minimal', 'trance': 'Trance', 'progressive trance': 'Trance',
    'hard trance': 'Trance', 'progressive': 'Progressive', 'breaks': 'Breaks', 'electro': 'Electro', 'acid': 'Acid',
    'ambient': 'Ambient', 'downtempo': 'Downtempo', 'freestyle': 'Freestyle', 'dance': 'Dance', 'dance-pop': 'Pop',
    'synth-pop': 'Synth Pop', 'synth pop': 'Synth Pop', 'synthpop': 'Synth Pop', 'new wave': 'New Wave', 'industrial': 'Industrial',
    'pop': 'Pop', 'pop rock': 'Pop Rock', 'rock': 'Rock', 'hard rock': 'Hard Rock', 'heavy metal': 'Heavy Metal', 'heavy': 'Heavy Metal',
    'metal': 'Heavy Metal', 'thrash': 'Thrash Metal', 'trash': 'Thrash Metal', 'death metal': 'Death Metal', 'doom': 'Doom Metal',
    'doom metal': 'Doom Metal', 'nu metal': 'Nu Metal', 'funk metal': 'Funk Metal', 'groove': 'Groove Metal', 'stoner': 'Stoner',
    'punk': 'Punk', 'punk rock': 'Punk', 'hardcore': 'Hardcore', 'grunge': 'Grunge', 'goth': 'Gótico', 'goth rock': 'Gótico', 'dark': 'Gótico',
    'alternative rock': 'Alternativo', 'alternative': 'Alternativo', 'alternativo': 'Alternativo', 'indie': 'Indie',
    'britpop': 'Britpop', 'shoegaze': 'Shoegaze', 'showgaze': 'Shoegaze', 'post rock': 'Post Rock', 'glam': 'Glam',
    'psychedelic rock': 'Psicodélico', 'experimental': 'Experimental', 'rock & roll': 'Rock & Roll', 'rockabilly': 'Rockabilly',
    'blues rock': 'Blues', 'blues': 'Blues', 'folk rock': 'Folk', 'folk': 'Folk', 'jazz': 'Jazz', 'latin': 'Latin',
    'big beat': 'Big Beat', 'bossanova': 'Bossa Nova', 'bossa nova': 'Bossa Nova', 'merengue': 'Latin', 'bolero': 'Bolero',
    'new beat': 'New Beat', 'southern rock': 'Southern Rock', 'soft rock': 'Soft Rock', 'prog rock': 'Rock Progresivo',
    'progressive rock': 'Rock Progresivo', 'rock progresivo': 'Rock Progresivo', 'symphonic rock': 'Rock Progresivo',
    'modern classical': 'Clásica', 'classical': 'Clásica', 'psicodelico': 'Psicodélico', 'trip hop': 'Trip Hop',
    'hip house': 'House', 'french house': 'House', 'breakbeat': 'Breaks', 'electroclash': 'Electro', 'italo-disco': 'Italo Disco',
    'italo disco': 'Italo Disco', 'hi nrg': 'Hi NRG', 'euro house': 'House', 'old school': 'Old School',
    'stage & screen': 'Soundtrack', 'soundtrack': 'Soundtrack', 'ballad': 'Balada', 'black music': 'Funk / Soul',
}
# En el título no se buscan palabras ambiguas ("disco" = el objeto; "dark"; "dub" = versión; "pop" de Iggy Pop...)
NO_EN_TITULO = {'disco', 'dub', 'dark', 'heavy', 'acid', 'groove', 'tribal', 'roots', 'urban', 'progressive', 'dance', 'minimal', 'doom'}
# Si está el más específico, el general sobra
SOBRA = {'Funk / Soul': {'Funk', 'Soul'}}


def limpio(s):
    return unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()


FRASES = sorted(VOCAB, key=len, reverse=True)
PATRON = re.compile(r'(?<![a-z0-9])(' + '|'.join(re.escape(f) for f in FRASES) + r')(?![a-z0-9])')


def generos(d, manual={}):
    if d['id'] in manual:
        return manual[d['id']]
    encontrados = []
    for l in d.get('descripcion', '').split('\n'):
        t = re.sub(r'^(genre|style)s?:\s*', '', limpio(l.strip()))
        if not t or '\t' in l or len(t) > 100 or re.match(r'^[a-h]?\d', t):
            continue
        if PATRON.sub('', t).strip(' ,./;') == '':  # el renglón es solo una lista de géneros
            encontrados += [VOCAB[m] for m in PATRON.findall(t)]
    for m in PATRON.findall(limpio(d.get('titulo_publicacion', ''))):
        if m not in NO_EN_TITULO:
            encontrados.append(VOCAB[m])
    salida = list(dict.fromkeys(encontrados))
    for general, especificos in SOBRA.items():
        if general in salida and especificos & set(salida):
            salida.remove(general)
    if 'Funk / Soul' in salida:
        i = salida.index('Funk / Soul'); salida[i:i + 1] = ['Funk', 'Soul']
    return list(dict.fromkeys(salida))


def cargar_manual():
    return json.load(open('generos_manual.json')) if os.path.exists('generos_manual.json') else {}
