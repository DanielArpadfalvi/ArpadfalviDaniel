# Magyar politikai Instagram fact-check pipeline — prototípus

AI-val támogatott, **emberi jóváhagyáshoz kötött** tényellenőrző műhely.
A rendszer magyar politikusok nyilvános Instagram-posztjait figyeli, kinyeri
belőlük az ellenőrizhető tényállításokat, webkereséses kutatással ellenőrzi
őket (hivatalos forrásokat — KSH, Eurostat, MNB, EU — előnyben részesítve),
majd a **saját fiókra** szánt carousel-poszt vázlatát készíti el. Semmi nem
jelenik meg emberi jóváhagyás nélkül.

## Architektúra

```
politicians.json          a figyelt fiókok listája
        │
        ▼
1. FIGYELÉS      monitor.py    Instagram Business Discovery API (vagy --mock)
2. ÁLLÍTÁSOK     claims.py     Claude: ellenőrizhető tényállítások leválasztása
3. ELLENŐRZÉS    verify.py     Claude + webkeresés: kutatás → strukturált ítélet
4. VÁZLAT        draft.py      Claude: carousel-szöveg + caption + forráslista
5. JÓVÁHAGYÁS    __main__.py   CLI review: jóváhagyás / elutasítás (KÖTELEZŐ lépés)
6. EXPORT        render.py     PNG diák (1080×1350) + caption.txt az out/ mappába
```

A tárolás egyszerű JSON (`data/`): feldolgozott poszt-ID-k + jóváhagyási sor.

## Telepítés

```bash
pip install -r requirements.txt
cp .env.example .env    # töltsd ki, majd: export $(grep -v '^#' .env | xargs)
```

Kötelező: `ANTHROPIC_API_KEY` (vagy `ant auth login` profil).
Opcionális: `IG_ACCESS_TOKEN` + `IG_USER_ID` az éles Instagram-figyeléshez —
nélkülük a `--mock` mód használható, ami a `sample_data/` kitalált posztjaival
demózza a teljes láncot.

## Használat

```bash
python -m factcheck fetch --mock          # posztok listázása (API-kulcs nélkül is)
python -m factcheck run --mock            # teljes pipeline → vázlatok a sorba
python -m factcheck review                # vázlatok átnézése, jóváhagyás/elutasítás
python -m factcheck export                # jóváhagyottak renderelése az out/ mappába
python -m factcheck status                # a sor állapota
```

Az `export` kimenete (`out/<vázlat-id>/`): `slide_01.png` … `slide_NN.png` +
`caption.txt` — kézzel feltölthető, vagy később a Content Publishing API-val
automatizálható (az a saját fiókra szabályos).

## Éles Instagram-figyelés beállítása

1. Alakítsd a saját Instagram-fiókodat professzionálissá (business/creator),
   és kösd össze egy Facebook-oldallal.
2. A Meta developer felületén hozz létre appot, kérj
   `instagram_basic` + `business_management` jogosultságú access tokent.
3. Az `IG_USER_ID` a saját IG business account ID-d — a Business Discovery
   végpont ezen keresztül kérdezi le más *professzionális* fiókok nyilvános
   posztjait felhasználónév alapján.

Fontos: a Business Discovery csak business/creator fiókokra működik; magán-
fiókok posztjai nem kérdezhetők le, és ez így is van jól.

## Szerkesztői elvek (a prototípus promptjaiba építve)

- Csak **ellenőrizhető ténystátuszú** állítást vizsgálunk — véleményt,
  keretezést, jóslatot nem.
- Ítéletskála: igaz / nagyrészt igaz / félrevezető / hamis / nem ellenőrizhető.
- Minden ítélethez konkrét, URL-lel megadott forrás kell; elsődleges források
  (KSH, Eurostat, MNB, Magyar Közlöny, EU-intézmények) előnyben.
- A generált poszt hangneme tárgyilagos, nem gúnyos, nem pártos.
- **Publikálás kizárólag emberi jóváhagyás után.** Ez nem kényelmi, hanem
  túlélési feltétel: egy téves korrekció többet árt, mint száz jó használ.

## Ismert korlátok / következő lépések

- A mock adatok kitalált politikusokat tartalmaznak — a `politicians.json`-ba
  vedd fel a valós fiókokat.
- A képi tartalom elemzése csak `IMAGE` típusú médiára van bekötve; videó/reel
  átirat (STT) még nincs.
- A jóváhagyás CLI-ben történik; webes felület (pl. egyszerű Flask app) lenne
  a kényelmes következő lépés.
- A publikálás export-ra van kötve; a Content Publishing API-s automatikus
  posztolás (saját fiókra) bevezethető, ha a workflow bejáratódott.
- Nincs még ütemezés — cron / GitHub Actions futtatás könnyen ráépíthető.
