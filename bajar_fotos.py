# Baja las fotos de cada crudo/ y crudo_equipos/disco_<id>.json a fotos/<id>/1.jpg, 2.jpg...
# Saltea las que ya están. Correr pronto: los links de Facebook vencen.
# Uso: python3 bajar_fotos.py
import glob, json, os, time, urllib.request

ok = mal = salteadas = 0
for f in sorted(glob.glob('crudo/disco_*.json') + glob.glob('crudo_equipos/disco_*.json')):
    d = json.load(open(f))
    os.makedirs(f"fotos/{d['id']}", exist_ok=True)
    for n, url in enumerate(d['fotos'], 1):
        destino = f"fotos/{d['id']}/{n}.jpg"
        if os.path.exists(destino):
            salteadas += 1
            continue
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                if not r.headers.get('Content-Type', '').startswith('image/'):
                    raise ValueError('no es imagen')
                open(destino, 'wb').write(r.read())
            ok += 1
        except Exception as e:
            print('FALLÓ', d['id'], n, e)
            mal += 1
        time.sleep(0.3)
print(f'bajadas {ok}, falladas {mal}, ya estaban {salteadas}')
