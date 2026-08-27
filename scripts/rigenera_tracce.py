# -*- coding: utf-8 -*-
"""Rigenera i blob-traccia delle pagine di questo repo (e volendo tracks.js
della guida) a partire dai GPX a piena risoluzione.

USO (dalla radice del repo):
    python scripts/rigenera_tracce.py medio="C:/tracce/medio.gpx" lungo="C:/tracce/lungo.gpx"
    python scripts/rigenera_tracce.py corto="..." --guida="C:/CoworkClaude/tg-guida/tracks.js"

Ogni argomento e' chiave=percorso_del_gpx (chiavi: corto / medio / lungo).
I percorsi NON passati restano byte-identici: nei blob multi-percorso
(map-tutti, index, tracks.js) la loro parte viene ricopiata verbatim.

Cosa viene riscritto per ogni percorso passato:
  map-<k>.html        const T={coords,dist,up,start,end,n}
  percorso-<k>.html   const T={coords,ele}
  embed/embed-<k>.html  var T={coords,ele}
  map-tutti.html      const D={corto,medio,lungo}   (solo le chiavi passate)
  index.html          const TRACKS = {...}          (solo le chiavi passate)
  [--guida=path]      window.TRACKS={...}           (solo le chiavi passate)

Regole imparate sul campo (27/8/2026, aggiornamento V2.0):
- il numero di punti di ogni blob si LEGGE dal blob attuale e si usa come
  bersaglio per la semplificazione RDP del GPX nuovo: cosi' la densita' resta
  quella scelta a suo tempo per ogni pagina, senza numeri magici nel codice;
- coords = [lon,lat] a 5 decimali, ele = metri interi, JSON compattato senza
  spazi, chiavi nell'ordine originale, riga unica, fine riga del file
  preservato: il diff git resta leggibile e il corto non cambia di un byte;
- dist = km del GPX pieno arrotondati; up = somma salite con isteresi 6 m
  (riproduce entro l'1-2% i valori storici dei blob). Sono METADATI: i km e i
  dislivelli UFFICIALI mostrati nelle chip/badge delle pagine si aggiornano a
  mano e li decide Andrea, MAI ricalcolati da qui;
- dopo il push, aggiornare il parametro ?v= negli embed del documento Notion
  "Presentazione Territori" per svecchiare la cache degli iframe.

Dopo la rigenerazione della guida vanno rigenerati anche i POI (repo tg-guida,
scripts/gen_poi.py + gen_meccanici.py, procedura in docs/generazione-poi.md):
i km dei POI vengono dal GPX pieno e devono restare coerenti con la traccia.
"""
import io, json, math, os, re, sys, xml.etree.ElementTree as ET

NS = "{http://www.topografix.com/GPX/1/1}"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHIAVI = ("corto", "medio", "lungo")   # ordine delle chiavi nei blob multi-percorso
SOGLIA_UP = 6.0                        # isteresi in metri per il campo `up`

GPX, GUIDA = {}, None
for arg in sys.argv[1:]:
    if arg.startswith("--guida="):
        GUIDA = arg.split("=", 1)[1]
        if not os.path.exists(GUIDA):
            sys.exit(f"tracks.js non trovato: {GUIDA}")
        continue
    if "=" not in arg:
        sys.exit(f"argomento non valido: {arg} (atteso chiave=file.gpx)")
    k, v = arg.split("=", 1)
    if k not in CHIAVI:
        sys.exit(f"chiave sconosciuta: {k} (attese: {', '.join(CHIAVI)})")
    if not os.path.exists(v):
        sys.exit(f"file non trovato: {v}")
    GPX[k] = v
if not GPX:
    sys.exit(__doc__)

def parse_gpx(path):
    pts = []
    for p in ET.parse(path).getroot().iter(f"{NS}trkpt"):
        e = p.find(f"{NS}ele")
        pts.append((float(p.get("lat")), float(p.get("lon")),
                    float(e.text) if e is not None else 0.0))
    return pts

def hav(a, b):
    R = 6371.0
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(math.radians(b[1]-a[1])/2)**2
    return 2*R*math.asin(math.sqrt(h))

def tot_km(pts):
    return sum(hav(pts[i-1], pts[i]) for i in range(1, len(pts)))

def up_isteresi(eles, soglia=SOGLIA_UP):
    s, ref = 0.0, eles[0]
    for e in eles[1:]:
        d = e - ref
        if d > soglia: s += d; ref = e
        elif d < -soglia: ref = e
    return s

def rdp(pts, eps_deg):
    n = len(pts)
    keep = [False]*n
    keep[0] = keep[-1] = True
    stack = [(0, n-1)]
    while stack:
        i0, i1 = stack.pop()
        if i1 <= i0+1: continue
        a, b = pts[i0], pts[i1]
        cl = math.cos(math.radians((a[0]+b[0])/2))
        ax, ay = a[1]*cl, a[0]
        bx, by = b[1]*cl, b[0]
        dx, dy = bx-ax, by-ay
        L2 = dx*dx+dy*dy
        imax, dmax = -1, 0.0
        for i in range(i0+1, i1):
            px, py = pts[i][1]*cl, pts[i][0]
            if L2 == 0:
                d2 = (px-ax)**2+(py-ay)**2
            else:
                t = ((px-ax)*dx+(py-ay)*dy)/L2
                t = 0 if t < 0 else (1 if t > 1 else t)
                d2 = (px-(ax+t*dx))**2+(py-(ay+t*dy))**2
            if d2 > dmax: dmax, imax = d2, i
        if imax >= 0 and math.sqrt(dmax) > eps_deg:
            keep[imax] = True
            stack.append((i0, imax)); stack.append((imax, i1))
    return [i for i in range(n) if keep[i]]

def semplifica(pts, target):
    lo, hi = 1e-7, 5e-3
    best = None
    for _ in range(28):
        mid = math.sqrt(lo*hi)
        idx = rdp(pts, mid)
        if best is None or abs(len(idx)-target) < abs(len(best)-target):
            best = idx
        if len(idx) > target: lo = mid
        else: hi = mid
        if abs(len(idx)-target) <= max(2, target//500): best = idx; break
    return best

def coords_json(pts, idx):
    return [[round(pts[i][1], 5), round(pts[i][0], 5)] for i in idx]

def dumps(o):
    return json.dumps(o, separators=(",", ":"), ensure_ascii=False)

def leggi_blob(path, prefix):
    """(json_str, n_riga) della riga-dati che inizia con prefix."""
    raw = io.open(path, encoding="utf-8", newline="").read()
    for i, r in enumerate(raw.splitlines(keepends=True)):
        s = r.lstrip()
        if s.startswith(prefix) and len(r) > 800:
            return s[len(prefix):].rstrip("\r\n").rstrip(";"), i
    sys.exit(f"blob {prefix!r} non trovato in {path}")

def scrivi_blob(path, prefix, nuovo_json_str):
    raw = io.open(path, encoding="utf-8", newline="").read()
    righe = raw.splitlines(keepends=True)
    for i, r in enumerate(righe):
        s = r.lstrip()
        if s.startswith(prefix) and len(r) > 800:
            indent = r[:len(r)-len(s)]
            resto = s[len(prefix):].rstrip("\r\n")
            eol = r[len(r.rstrip(chr(13)+chr(10))):]
            fine = ";" if resto.endswith(";") else ""
            righe[i] = indent + prefix + nuovo_json_str + fine + eol
            io.open(path, "w", encoding="utf-8", newline="").write("".join(righe))
            return
    sys.exit(f"blob {prefix!r} non trovato in {path}")

def sub_route(blob_str, chiave):
    """Il valore di "chiave" ricopiato verbatim da un blob multi-percorso."""
    a = blob_str.index(f'"{chiave}":') + len(f'"{chiave}":')
    succ = [k for k in CHIAVI if f'"{k}":' in blob_str and blob_str.index(f'"{k}":') > a - len(f'"{chiave}":')]
    b = blob_str.index(f',"{succ[0]}":') if succ else len(blob_str) - 1
    return blob_str[a:b]

# --- rigenerazione -----------------------------------------------------------
nuovi = {k: parse_gpx(p) for k, p in GPX.items()}

for k, pts in nuovi.items():
    km_full = tot_km(pts)
    eles = [p[2] for p in pts]
    up = int(round(up_isteresi(eles)))

    # map-<k>: coords + metadati, bersaglio di punti letto dal blob attuale
    for fname, prefix, con_ele in ((f"map-{k}.html", "const T=", False),
                                   (f"percorso-{k}.html", "const T=", True),
                                   (os.path.join("embed", f"embed-{k}.html"), "var T=", True)):
        path = os.path.join(REPO, fname)
        vecchio = json.loads(leggi_blob(path, prefix)[0])
        idx = semplifica(pts, len(vecchio["coords"]))
        c = coords_json(pts, idx)
        if con_ele:
            blob = {"coords": c, "ele": [int(round(pts[i][2])) for i in idx]}
        else:
            blob = {"coords": c, "dist": int(round(km_full)), "up": up,
                    "start": c[0], "end": c[-1], "n": len(c)}
        scrivi_blob(path, prefix, dumps(blob))
        print(f"{fname}: {len(c)} punti (prima {len(vecchio['coords'])})")

# blob multi-percorso: chiavi passate rigenerate, le altre verbatim
def aggiorna_multi(path, prefix, fabbrica):
    vecchio = leggi_blob(path, prefix)[0]
    parti = []
    for k in CHIAVI:
        if k in nuovi:
            parti.append(f'"{k}":' + dumps(fabbrica(k)))
        else:
            parti.append(f'"{k}":' + sub_route(vecchio, k))
    scrivi_blob(path, prefix, "{" + ",".join(parti) + "}")
    print(f"{os.path.basename(path)}: aggiornato ({', '.join(nuovi)})")

def blob_map(k):
    pts = nuovi[k]
    vecchio = json.loads(leggi_blob(os.path.join(REPO, f"map-{k}.html"), "const T=")[0])
    return vecchio  # gia' rigenerato sopra: si riusa identico

aggiorna_multi(os.path.join(REPO, "map-tutti.html"), "const D=", blob_map)
aggiorna_multi(os.path.join(REPO, "index.html"), "const TRACKS = ", blob_map)

if GUIDA:
    vecchio = leggi_blob(GUIDA, "window.TRACKS=")[0]
    def blob_guida(k):
        # bersaglio: punti attuali di tracks.js per quella chiave
        pts = nuovi[k]
        n_att = len(json.loads(sub_route(vecchio, k))["coords"])
        idx = semplifica(pts, n_att)
        return {"coords": coords_json(pts, idx),
                "ele": [int(round(pts[i][2])) for i in idx]}
    parti = []
    for k in CHIAVI:
        parti.append(f'"{k}":' + (dumps(blob_guida(k)) if k in nuovi else sub_route(vecchio, k)))
    scrivi_blob(GUIDA, "window.TRACKS=", "{" + ",".join(parti) + "}")
    print(f"tracks.js guida: aggiornato ({', '.join(nuovi)})")

print("\nFatto. Ricordati: numeri ufficiali a mano nelle pagine, POI da rigenerare")
print("nella guida (gen_poi.py + gen_meccanici.py), ?v= degli embed Notion da alzare.")
