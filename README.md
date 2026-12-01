# Trentino Gravel — mappe, GPX ed embed

Pagine statiche (GitHub Pages da `main`, https://advlabbik.github.io/trentino-gravel-mappe/)
con i tre percorsi del Trentino Gravel. Nessun build step: ogni pagina porta
le coordinate **dentro di sé**, in una riga-dati JSON semplificata dal GPX.

## Chi usa cosa

| File | Dati inline | Chi lo guarda |
|---|---|---|
| `index.html` | `const TRACKS = {corto,medio,lungo}` | landing pubblica con card, mappe e badge |
| `map-corto/medio/lungo.html` | `const T={coords,dist,up,start,end,n}` | **embed nel documento Notion "Presentazione Territori"** (APT) |
| `map-tutti.html` | `const D={...}` | mappa unica dei tre percorsi, stesso doc Notion |
| `percorso-*.html` | `const T={coords,ele}` | pagine con altimetria sincronizzata + bottone Scarica GPX |
| `embed/embed-*.html` | `var T={coords,ele}` | **snippet da INCOLLARE** in blocchi HTML (area personale) — le copie incollate restano congelate: dopo un aggiornamento vanno ricollate |
| `foto-2026.html` | `const D={ambiti,punti,tracce,foto,link,immich}` | **mappa delle foto 2026 per ambito APT**, in iframe su trentinogravel.com/territori. Non si modifica a mano, si rigenera da `C:\CoworkClaude\Trentino Gravel\2027\Per_le_APT\foto_apt` (LEGGIMI lì) e si ricopia qui |
| `gpx/` | — | file scaricabili. Le versioni vecchie (V1.8, V2.0) **restano pubblicate**: i link già inviati agli iscritti non si rompono |

Gli embed del documento Notion puntano a QUESTO repo (advlabbik) con un
parametro `?v=N` — dopo ogni aggiornamento va alzato per svecchiare la cache
degli iframe. Il vecchio mirror su Ligamaister è fermo alla V1.8 e non serve
più a niente (bypassato il 27/8/2026).

## Aggiornare le tracce (nuova versione GPX)

1. Copiare i GPX nuovi in `gpx/` con il nome canonico
   `Trentino-Gravel-2026-<Percorso>-V<x.y>.gpx` (senza cancellare i vecchi).
2. Rigenerare i blob delle pagine, solo per i percorsi cambiati:

   ```bash
   python scripts/rigenera_tracce.py medio="gpx/....gpx" lungo="gpx/....gpx" --guida="../tg-guida/tracks.js"
   ```

   Lo script legge dal blob attuale il numero di punti bersaglio di ogni
   pagina, semplifica il GPX nuovo con RDP fino a quel bersaglio e riscrive la
   sola riga-dati preservando formato e fine riga: i percorsi non passati
   restano **byte-identici** (verificato: rilanciato sugli stessi GPX produce
   diff nullo). Il flag `--guida` rigenera anche `tracks.js` della guida.
3. Aggiornare A MANO i link `Scarica GPX` (percorso-*, embed/*) alla versione
   nuova e — se Andrea li cambia — i km/D+ ufficiali in chip, badge e card.
   **I numeri ufficiali non si ricalcolano mai dal GPX** (il GPS misura meno):
   li decide Andrea, memoria `tg-dati-ufficiali-percorsi`.
4. Nel repo `tg-guida`: rigenerare i POI (`scripts/gen_poi.py` poi
   `scripts/gen_meccanici.py`, procedura e trappole in
   `docs/generazione-poi.md`), bumpare la cache in `sw.js`.
5. Push, poi alzare `?v=` negli embed del doc Notion. Se dopo qualche minuto
   Pages serve ancora la versione vecchia, un commit vuoto risveglia la build.

Ultimo giro completo: **V3.0 del 17/9/2026, le tracce DEFINITIVE** consegnate
da Andrea in cinque file (Medio e Lungo spezzati in due a Predazzo, km 171,3,
perche' oltre i 10.000 punti i GPS Garmin non caricano una traccia): in `gpx/`
ci sono il Corto, i file UNITI di Medio e Lungo (usati per le geometrie delle
pagine e dalla mappa Stay22 della guida) e le due PARTI `-parte1/-parte2`, che
sono quelle da scaricare (le pagine percorso e gli embed hanno due tasti).
Cambia soprattutto il tratto dopo Canal San Bovo su Medio e Lungo: **Cinque
Croci chiuso per lavori → passo Brocon 1.616 m e Pieve Tesino**; poi uscita da
Rovereto, Sarche, San Martino, Levico, Vattaro, Mattarello. Ufficiali
cambiati da Andrea il pomeriggio del 17/9: **Corto 210×3.000 / Medio 353×6.740 / Lungo 371×7.400** (prima 216×3.000 / 357×7.100 / 376×7.900; il GPX misura 210 / 352 / 370).
La copia canonica dei GPX V3.0 sta ANCHE nel repo `tg-guida` (`gpx/`), da cui
l'app li serve da sola. Embed Notion portati a `?v=22`.

Giro precedente: **V2.2 del 27/8/2026** (deviazione per la zona in frana
nel comune di Pinzolo solo corto, km ~91-96; tratto Torbole/Garda rivisto su
tutti e tre, km ~23,4, −0,8 km a percorso; ufficiali invariati 216×3.000 /
357×7.100 / 376×7.900). Dei tre punti aperti al giro V2.0, San Martino si è
chiuso senza modifiche. Prossimo previsto: freeze GPX del 31/8.
