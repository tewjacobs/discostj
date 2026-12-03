# ¿El video es la MISMA versión del tema? (Radio Edit, Club Mix, Instrumental...)
# Lo usan buscar_videos.py (para elegir entre varios resultados) y armar.py
# (para marcar "▶ parecido" cuando no coincide).
import re
import unicodedata


def _norm(s):
    s = unicodedata.normalize('NFKD', (s or '').lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r"\ba\s*cap+el+a\b|\bac+ap+el+a\b", ' acapella ', s)  # a cappella, accapella, acappella...
    s = re.sub(r"\binstrumental\b|\binst\b", ' instrumental ', s)
    s = re.sub(r'\bedited\b', 'edit', s.replace("'", ''))
    return s


def _palabras(s):
    return set(re.findall(r'[a-z0-9]+', _norm(s)))


# Palabras que dicen "otra versión" cuando el tema no las pide
OTRA = {'remix', 'rmx', 'dub', 'instrumental', 'acapella', 'bootleg', 'mashup', 'edit', 'rework', 'refix', 'vip'}
# Palabras que describen la versión "normal" (si el tema solo dice esto, vale el video común)
NORMAL = {'album', 'lp', 'original', 'main', 'explicit', 'dirty', 'uncensored', 'single', 'version', 'vocal', 'mix', 'clean', 'radio'}
# No cuentan para comparar
# Videos que nunca son el disco: covers, karaoke, versiones nuevas de otros...
MALAS = {'cover', 'karaoke', 'tutorial', 'reaction', 'revisited', 'remake', 'rework', 'flip', 'lesson', 'live', 'concert', 'ai'}
RELLENO = {'the', 'and', 'feat', 'featuring', 'with', 'version', 'mix', 'ft', 'vs', '12', '7', 'inch'}


def version_del_tema(tema):
    # Lo que está entre paréntesis o corchetes: "(David's Club Mix)" -> {davids, club, mix}
    partes = re.findall(r'\(([^)]*)\)|\[([^\]]*)\]', tema or '')
    return _palabras(' '.join(x for p in partes for x in p))


def nombre_base(tema):
    # El nombre sin lo que está entre paréntesis: "Ain't Nobody (Club Dub)" -> {aint, nobody}
    return {w for w in _palabras(re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', tema or '')) if len(w) > 2} - RELLENO


def mismo_tema(tema, titulo_video):
    # Todas las palabras del nombre del tema tienen que estar en el título del video
    return nombre_base(tema) <= _palabras(titulo_video)


def misma_version(tema, titulo_video):
    v = version_del_tema(tema)
    vid = _palabras(titulo_video) - nombre_base(tema)  # "Dub Beam": ese "dub" es el nombre, no la versión
    if vid & MALAS - version_del_tema(tema):
        return False
    if v <= NORMAL:  # el tema no pide una versión especial
        otra = vid & OTRA
        if 'radio' in v:  # "Radio Version" = "Radio Edit"
            otra -= {'edit'}
        return not otra
    clave = v - RELLENO
    return clave <= vid


def artista_ok(artista, texto_video):
    # Más de la mitad de las palabras del artista principal (sin "feat.", "&",
    # "vs"; sin palabras de versión como "radio") en el título o el canal.
    principal = re.split(r'\s(?:feat\.?|featuring|ft\.?|&|vs\.?|with|y|and)\s|,|/', artista or '', flags=re.I)[0]
    a = {w for w in _palabras(principal) if len(w) > 2} - RELLENO - NORMAL - OTRA - {'dj', 'mc'}
    return bool(a) and len(a & _palabras(texto_video)) * 2 > len(a)
