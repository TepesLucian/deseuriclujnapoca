<p align="center">
  <img src="custom_components/deseuri_cluj/brand/icon@2x.png" alt="Deșeuri Cluj-Napoca ikon" width="160">
</p>

<h1 align="center">Deșeuri Cluj-Napoca Home Assistanthoz</h1>

<p align="center">
  <a href="README.md">English</a> | <a href="README.ro.md">Română</a> | <b>Magyar</b>
</p>

<p align="center">
  Lásd a Home Assistant naptárában, hogy kolozsvári utcádból mely napokon szállítják el a szemetet és a szelektív hulladékot.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/deseuriclujnapoca" alt="Verzió"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/deseuriclujnapoca" alt="Licenc: MIT"></a>
</p>

> [!IMPORTANT]
> **Ez egy nem hivatalos, közösségi projekt.** Nem a kolozsvári polgármesteri hivatal (Primăria Cluj-Napoca) vagy a hulladékszállító cégek készítették, hagyták jóvá, támogatják vagy tartják karban, és semmilyen kapcsolatban nem áll velük. Az integráció csak az [e-primariaclujnapoca.ro/deseuri](https://e-primariaclujnapoca.ro/deseuri/) nyilvános szállítási rendjét olvassa. Ha a naptár eltér a hivatal hivatalos tájékoztatásától, a hivatalosnak higgy. Az integrációval kapcsolatos problémákat [a projekt issues oldalán](https://github.com/TepesLucian/deseuriclujnapoca/issues) jelezd, ne a polgármesteri hivatalnál.

> 🤖 **MI segítségével készült.** Ezt a projektet [Claude](https://claude.ai) (Anthropic) írta,
> emberi irányítással. Automatikus tesztekkel és az élő e-primariaclujnapoca.ro oldalon is
> tesztelve van. Ha inkább nem használsz MI segítségével készült szoftvert, ez az
> integráció nem neked szól.

---

## Tartalom

- [Funkciók](#funkciók)
- [Telepítés](#telepítés)
- [Beállítás](#beállítás)
- [Opciók](#opciók)
- [Mit kapsz](#mit-kapsz)
- [Értesítés a szállítási rend változásáról](#értesítés-a-szállítási-rend-változásáról)
- [Adatvédelem](#adatvédelem)
- [Hogyan olvassa a szállítási rendet](#hogyan-olvassa-a-szállítási-rendet)
- [Irányítópult- és automatizálási példák](#irányítópult--és-automatizálási-példák)
- [Hibaelhárítás](#hibaelhárítás)
  - [Napló](#napló)
  - [Részletes (debug) napló](#részletes-debug-napló)
  - [Diagnosztika](#diagnosztika)
- [Eltávolítás](#eltávolítás)
- [Fejlesztés](#fejlesztés)
- [Licenc](#licenc)

## Funkciók

- **Utcánként négy naptár:** vegyes hulladék, papír és karton, műanyag és fém, valamint üveg. A Naptár panelen mindegyiknek adhatsz színt, és külön-külön be- vagy kikapcsolhatod.
- **Pontos időpontok:** az időablakkal megadott elszállítások időponthoz kötött események lesznek, például 06:00–18:00. Az éjszakai műszak (22:00–06:00) átnyúlik a következő reggelre.
- **Az oldal minden formátuma:** heti egy nap (`Luni`), több nap (`Ma-J-S`, `Marti, Vineri`), naponta (`Zilnic L-D`) és a kéthetente szállított üveg (`Miercuri 1-3`, `Joi 2-4`).
- **Házak és tömbházak:** más a szállítási rendjük, és beállításkor kiválasztod a megfelelőt. Ugyanez érvényes a saját napokkal rendelkező szakaszokra osztott utcákra is.
- **Mindig naprakész:** a szállítási rendet naponta egyszer újraolvassa, így a hivatal módosításai maguktól megjelennek. [Beállíthatod, milyen gyakran](#opciók), óránként egyszertől hetente egyszerig.
- **Szól, ha változik a szállítási rend:** a *Szállítási rend változása* esemény-entitás és a `deseuri_cluj_schedule_changed` esemény révén egy automatizálás értesíthet, például: „Üveg: Miercuri 1-3 → Joi 2-4”. Azokat a változásokat is észleli, amelyek akkor történtek, amikor a Home Assistant ki volt kapcsolva.
- **Akkor is működik, ha a hivatal oldala nem elérhető:** a naptárak megtartják az utolsó ismert szállítási rendet, 30 perc múlva újra próbálkozik, és minden problémát egyszer, érthető okkal és teendővel naplóz. A [diagnosztikai fájl](#diagnosztika) segít a hibabejelentésben.
- **Magyar, román és angol nyelv:** a beállítási képernyők, a naptárak neve és az események címe a Home Assistant nyelvét követi.
- **Adatvédelem:** csak az utca nevét küldi el, és csak a hivatal saját oldalára. Nincs követés, nincsenek más szerverek. Lásd: [Adatvédelem](#adatvédelem).
- **Nem kell fiók, API-kulcs vagy további Python-csomag.**
- **Működik a naptár-eseményindítókkal**, például: „emlékeztess az üvegszállítás előtti estén”.

## Telepítés

### 1. lehetőség: HACS (ajánlott)

Kattints a gombra, hogy megnyisd ezt a projektet a HACS-ban a saját Home Assistantodon:

[![Nyisd meg a Home Assistant példányodat és ezt a tárolót a Home Assistant Community Store-ban.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=deseuriclujnapoca&category=integration)

Ezután kattints a **Download** gombra, és **indítsd újra a Home Assistantot**.

<details>
<summary>Gomb nélkül</summary>

1. Nyisd meg a **HACS**-t a Home Assistantban.
2. Kattints a jobb felső **⋮** menüre → **Custom repositories**.
3. Repository: `https://github.com/TepesLucian/deseuriclujnapoca`, Type: **Integration** → **Add**.
4. Keress rá a HACS-ban a **Deșeuri Cluj-Napoca** névre, nyisd meg, és kattints a **Download** gombra.
5. Indítsd újra a Home Assistantot.

</details>

### 2. lehetőség: Kézi telepítés

1. Töltsd le a [legújabb kiadást](https://github.com/TepesLucian/deseuriclujnapoca/releases) (vagy klónozd ezt a tárolót).
2. Másold a `custom_components/deseuri_cluj` mappát a Home Assistant konfigurációs könyvtárában (ahol a `configuration.yaml` van) található `custom_components` mappába. Ha nincs `custom_components` mappa, hozd létre.
3. Indítsd újra a Home Assistantot.

### Követelmények

- Home Assistant **2025.3** vagy újabb.
- Home Assistant **2026.3** vagy újabb ahhoz, hogy az integráció saját ikonja látszódjon. A régebbi verziók általános ikont mutatnak; minden más ugyanúgy működik.
- A Home Assistantnak el kell érnie a `https://e-primariaclujnapoca.ro` címet.

## Beállítás

Telepítés és újraindítás után kattints ide:

[![Nyisd meg a Home Assistant példányodat, és kezdd el egy új integráció beállítását.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=deseuri_cluj)

vagy menj a **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása** (*Settings → Devices & services → Add integration*) → **Deșeuri Cluj-Napoca** menüpontra.

1. **Írd be az utcád nevét** vagy annak egy részét, és küldd el:
   - Az ékezetek és az előtag elhagyhatók: az `Orăștiei`, az `Orastiei` és a `Str. Orastiei` is működik.
   - Írj be legalább 3 betűt. Ha 500-nál több utca felel meg, többet kell beírnod a névből.
   - Az utcaneveket románul kell beírni, ahogy az oldalon szerepelnek (például `Dorobantilor`, nem `Dorobanți utca`).
2. **Válaszd ki a sorodat.** Minden találatot látsz a szállítási rendjével együtt, például
   `Str. Orastiei — házak — vegyes Joi · papír Vineri · műanyag Luni · üveg Miercuri 1-3`
   - A **házak** (`CS`, *case*) és a **tömbházak** (`AP`, *blocuri*) külön szerepelnek.
   - Egyes utcáknak **több azonos típusú soruk** van az utca különböző szakaszaira. Az oldal nem írja meg, melyik sor melyik szakaszra vonatkozik, ezért azt válaszd, amelynek a napjai megegyeznek az utcádban ténylegesen látott elszállításokkal. Ha bizonytalan vagy, add hozzá az egyiket, és vesd össze a következő néhány elszállítással; bármikor törölheted, és választhatsz másikat.
   - Ha csak egy sor felel meg, ez a lépés kimarad.

A napokat az oldal románul írja; a jelentésüket lásd [itt](#hogyan-olvassa-a-szállítási-rendet).

Ha több utcát szeretnél követni (otthon, szülők, iroda), mindegyikhez add hozzá újra az integrációt.

> [!NOTE]
> Miért nem a Home Assistantból veszi az utcát? A Home Assistant csak az otthonod koordinátáit tárolja, a címét nem. A koordináták utcává alakítása azt jelentené, hogy a helyzetedet elküldi egy geokódoló szolgáltatásnak, amit ez az integráció elkerül (lásd: [Adatvédelem](#adatvédelem)).

## Opciók

Minden utcának egy opciója van: milyen gyakran ellenőrizze az oldalt. Nyisd meg a **Beállítások → Eszközök és szolgáltatások → Deșeuri Cluj-Napoca** oldalt, majd kattints az utca melletti **Konfigurálás** (⚙, *Configure*) gombra.

| Opció | Alapértelmezés | Megengedett | Jelentés |
| --- | --- | --- | --- |
| Ellenőrzés gyakorisága (óra) | `24` (naponta egyszer) | `1` – `168` (egy hét) | Milyen gyakran tölti le a szállítási rendet az e-primariaclujnapoca.ro oldalról. A naptárak és a [szállítási rend változását jelző eseményindító](#értesítés-a-szállítási-rend-változásáról) minden ellenőrzés után frissülnek. |

Az új érték azonnal, újraindítás nélkül érvényes. Az integráció egyszer rögtön ellenőrzi az oldalt, aztán az új időközt követi. A hivatal ritkán módosítja a szállítási rendet, így a napi egyszeri alapértelmezés bőven elég. Rövidebb időköz csak annyit jelent, hogy hamarabb értesülsz egy változásról, cserébe több kérést küld a hivatal oldalára.

Ha most azonnal szeretnél ellenőrizni az opció módosítása nélkül, használd az **Entitás frissítése** (`homeassistant.update_entity`, *Update entity*) műveletet az utca bármelyik entitásán.

Az automatikus ellenőrzést teljesen ki is kapcsolhatod: az utca ⋮ menüje → **Rendszerbeállítások** (*System options*) → kapcsold ki az **Enable polling for changes** opciót.

## Mit kapsz

Minden utca egy eszköz lesz négy naptár-entitással és egy [esemény-entitással](#értesítés-a-szállítási-rend-változásáról):

| Naptár (magyar) | Naptár (román) | Naptár (angol) | Oszlop az oldalon |
| --- | --- | --- | --- |
| Vegyes hulladék | Deșeu rezidual | Residual waste | Zi colectare deseu rezidual |
| Papír és karton | Hârtie și carton | Paper and cardboard | Zi colectare reciclabil - Carton |
| Műanyag és fém | Plastic și metal | Plastic and metal | Zi colectare reciclabil - Plastic Metal |
| Üveg | Sticlă | Glass | Zi colectare reciclabil - Sticla |

Az entitásazonosítók az eszköz nevéből állnak, és attól függnek, milyen nyelvű volt a Home Assistant, amikor az utcát hozzáadtad. Magyar nyelvű Home Assistanttal, a *Calea Dorobantilor (házak)* utcára:

```
calendar.calea_dorobantilor_hazak_vegyes_hulladek
calendar.calea_dorobantilor_hazak_papir_es_karton
calendar.calea_dorobantilor_hazak_muanyag_es_fem
calendar.calea_dorobantilor_hazak_uveg
event.calea_dorobantilor_hazak_szallitasi_rend_valtozasa
```

Más nyelvű Home Assistantnál az azonosítók azon a nyelven vannak (például angolul `calendar.calea_dorobantilor_houses_glass`, lásd az [angol README-t](README.md)). A sajátjaidat a **Beállítások → Eszközök és szolgáltatások → Deșeuri Cluj-Napoca** alatt találod.

Minden naptár **állapota** `on`, amíg egy elszállítás tart, egyébként `off`. Az attribútumai az aktuális vagy a következő elszállítást írják le:

| Attribútum | Példa |
| --- | --- |
| `message` | `Üveg` |
| `start_time` | `2026-12-04 22:00:00` |
| `end_time` | `2026-12-05 06:00:00` |
| `all_day` | `false` |
| `location` | `Calea Dorobantilor` |
| `description` | az oldal szövege a napról és a műszakról, valamint egy hivatkozás az oldalra |

**Ha az oldal nem érhető el:**
- A naptárak **megtartják az utolsó ismert szállítási rendet**, így az emlékeztetők továbbra is működnek. A hivatal ritkán módosítja a szállítási rendet, így szinte biztosan még mindig helyes.
- Az integráció **30 perc** múlva újra próbálkozik, nem vár egy teljes időközt.
- A problémát egyszer írja a naplóba, és akkor is ír egy üzenetet, amikor az oldal újra válaszol. Lásd: [Napló](#napló).
- Ha a Home Assistant akkor indul el, amikor az oldal nem elérhető, a naptárak az újraindítás előtt elmentett szállítási rendet használják.
- A legelső beállításkor, amikor még nincs elmentett szállítási rend, a Home Assistant magától újrapróbálja a beállítást.

## Értesítés a szállítási rend változásáról

Minden ellenőrzéskor ([alapértelmezés szerint naponta egyszer](#opciók)) az integráció összeveti az oldalon szereplő szállítási rendet azzal, amit legutóbb látott. Ha bármi eltér:

1. Kiváltja az utca **Szállítási rend változása** esemény-entitását (`event.<utca>_szallitasi_rend_valtozasa`). Az állapota a változás időpontja lesz, az attribútumai pedig leírják, mi változott.
2. Elküldi a **`deseuri_cluj_schedule_changed`** eseményt a Home Assistant eseménybuszára, azoknak a YAML-automatizálásoknak, amelyek egyszerre minden utcát figyelnek.
3. A változást beírja a naplóba (info szinten).

Mire ezek bekövetkeznek, a naptárak már az új szállítási rendet mutatják, így egy automatizálás azonnal kiolvashatja őket.

Az utoljára látott szállítási rendet a Home Assistant tárhelyén menti (`.storage/deseuri_cluj.<bejegyzés azonosító>`). Így ha a hivatal akkor módosít, amikor a Home Assistant ki van kapcsolva, a következő indításkor jelzi. Semmi sem váltódik ki egy utca első hozzáadásakor, vagy amikor az oldal átmenetileg nem érhető el.

Az entitás attribútumai és az esemény adatai is tartalmazzák:

| Kulcs | Példa | Jelentés |
| --- | --- | --- |
| `street` | `Calea Dorobantilor` | az utca |
| `client_type` | `CS` | `CS` házak, `AP` tömbházak |
| `changes` | `{"glass_days": {"old": "Miercuri 1-3", "new": "Joi 2-4"}}` | minden megváltozott mező a régi és az új szövegével az oldalról |
| `streams` | `["glass"]` | az érintett naptárak: `residual` (vegyes), `paper` (papír), `plastic` (műanyag), `glass` (üveg) |
| `summary` | `Üveg: Miercuri 1-3 → Joi 2-4` | küldésre kész szöveg, változásonként egy sor, a Home Assistant nyelvén |

A buszon küldött eseményben a `config_entry_id` is szerepel. A `changes` lehetséges kulcsai: `residual_days`, `residual_shift`, `paper_days`, `plastic_days`, `glass_days` és `recycling_shift`. A `recycling_shift` változása egyszerre érinti a papírt, a műanyagot és az üveget.

### Értesíts, ha változik a szállítási rend (egy utca)

Az automatizálás-szerkesztőben válaszd az **Entitás → Állapot** (*Entity → State*) eseményindítót, és a *Szállítási rend változása* entitást. YAML-ben:

```yaml
automation:
  - alias: "Kukák: változott a szállítási rend"
    triggers:
      - trigger: state
        entity_id: event.calea_dorobantilor_hazak_szallitasi_rend_valtozasa
        not_from: unavailable
    conditions:
      # Csak valódi változások: kihagyja a Home Assistant indulását és az oldal kiesés utáni visszatérését.
      - condition: template
        value_template: >-
          {{ trigger.from_state is not none
             and trigger.to_state.state not in ['unavailable', 'unknown'] }}
    actions:
      - action: notify.mobile_app_telefonom
        data:
          title: "Változott a szemétszállítás rendje"
          message: "{{ trigger.to_state.attributes.summary }}"
```

### Értesíts, ha bármelyik utca szállítási rendje változik

```yaml
automation:
  - alias: "Kukák: bármelyik szállítási rend változott"
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    actions:
      - action: persistent_notification.create
        data:
          title: "Változott a szállítási rend: {{ trigger.event.data.street }}"
          message: "{{ trigger.event.data.summary }}"
```

### Csak ha az üveg változik

```yaml
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    conditions:
      - condition: template
        value_template: "{{ 'glass' in trigger.event.data.streams }}"
```

Ha ki szeretnél próbálni egy automatizálást anélkül, hogy a hivatalra várnál, küldj egy próbaeseményt a **Fejlesztői eszközök → Események** (*Developer tools → Events*) oldalról. Az esemény típusa `deseuri_cluj_schedule_changed`, az adatai pedig például:

```yaml
street: Calea Dorobantilor
client_type: CS
changes:
  glass_days:
    old: Vineri
    new: Joi 2-4
streams: [glass]
summary: "Üveg: Vineri → Joi 2-4"
```

## Adatvédelem

> [!NOTE]
> **Az utcád nevét csak a hivatal saját oldalára, az [e-primariaclujnapoca.ro](https://e-primariaclujnapoca.ro/deseuri/) címre küldi el. Rólad vagy az otthonodról semmi mást nem küld sehová.**

### Mit küld és hová

Az integráció pontosan egyféle kérést küld:

| | |
| --- | --- |
| **Hová** | `https://e-primariaclujnapoca.ro/deseuri/search-new.php`, a hivatal nyilvános szállításirend-keresője, HTTPS-en. Soha semmi máshová. |
| **Tartalom** | két űrlapmező, ugyanazok, mint az oldal saját keresőmezőjénél: `searchq` (az utca neve kisbetűvel és ékezetek nélkül) és `campuri=0` |
| **Mikor** | beállításkor, miután beírtad az utcát, majd ellenőrzési időközönként egyszer ([alapértelmezés szerint naponta egyszer](#opciók)) |

- **Csak az utca neve.** Beállításkor az a szöveg, amit beírsz. Utána az utca neve úgy, ahogy az oldalon szerepel, például `Str. Orastiei`, néha egy második kéréssel csak `Orastiei` névvel, mert az oldal figyelmen kívül hagyja az előtagokat.
- **Soha nem küldi el:** a házszámodat, az otthonod nevét a Home Assistantban, a helyzetedet, a koordinátáidat vagy az időzónádat, a nevedet vagy bármilyen más személyes adatot.
- **Nincsenek más szerverek:** nincs analitika, telemetria, geokódolás vagy külső API, és a projekt szerzőjének sincs szervere.
- **Az átirányításokat elutasítja.** Ha az oldal valaha egy másik címre irányító válasszal felelne, az integráció hibaként kezelné, és nem követné. Így az utcádat senki másnak nem lehet továbbadni.
- **Nincs további szoftver.** Az integrációnak nincs szüksége további Python-csomagokra, és csak a Home Assistant beépített HTTP-kliensén keresztül használja a hálózatot.
- **Ahhoz képest, mintha böngészőben néznéd meg az oldalt:** az oldal betölti a Google Analyticset, a Google reCAPTCHA-t és egy csevegőmodult. Az integráció ezek egyikét sem tölti be, csak magát a keresési kérést küldi el, így ezek a külső cégek soha nem látják az utcádat.

Mint minden meglátogatott weboldal esetén, a hivatal szervere látja a **nyilvános IP-címedet**, valamint a szokásos HTTP-fejléceket, amelyek szerint a kérés a Home Assistanttól jön, és hogy melyik verziótól. Ezek semmit sem árulnak el a címedről. Beállításkor csak az utca nevét írd be, a házszámot ne; az integrációnak nincs rá szüksége.

### Mit tárol és hol

Minden a saját Home Assistantodban marad:

- az utca, a típusa (házak vagy tömbházak) és a kiválasztott sor, az integráció konfigurációs bejegyzésében;
- az utoljára látott szállítási rend a `.storage/deseuri_cluj.<bejegyzés azonosító>` fájlban, hogy a [szállítási rend változásait](#értesítés-a-szállítási-rend-változásáról) újraindítások után is észrevegye. Az utca törlésekor ez is törlődik;
- az utca neve a naptáreseményekben, a *Szállítási rend változása* entitás attribútumaiban és a naplóüzenetekben. Ezek helyiek, mint minden más Home Assistant-adat.
- A letölthető [diagnosztikai fájl](#diagnosztika) tartalmazza az utca nevét. Semmi sem töltődik fel sehová, hacsak te magad nem csatolod a fájlt valahová.

### Tesztekkel ellenőrizve

A `tests/test_privacy.py` ennek a szakasznak minden pontját ellenőrzi:
- minden kérés, amely beállításkor, az opciók módosításakor, frissítéskor és újratöltéskor történik, erre az egy címre megy, és csak ezt a két mezőt tartalmazza;
- az otthonod neve, a koordinátáid és a házszám soha nem jelennek meg egy kérésben;
- az átirányításokat nem követi;
- a kód egyetlen más része sem küld hálózati kérést, és nem használ más hálózati könyvtárat.

## Hogyan olvassa a szállítási rendet

Az oldal román nyelvű, ezért a napok is románul szerepelnek:

| Az oldal szövege | Jelentése a naptárban |
| --- | --- |
| `Luni`, `Marti`, `Miercuri`, `Joi`, `Vineri`, `Sambata` | hétfő, kedd, szerda, csütörtök, péntek, szombat, minden héten |
| `Marti, Vineri` | a felsorolt napok mindegyike (itt kedd és péntek), minden héten |
| `L-Mi-Vi`, `Ma-J-S` | rövidített napok (L hétfő, Ma kedd, Mi szerda, J csütörtök, Vi péntek, S szombat, D vasárnap), minden héten. Ez felsorolás, nem tartomány. |
| `Zilnic L-D` | minden nap, hétfőtől vasárnapig |
| `Miercuri 1-3`, `Joi 2-4`, `Vineri 1-3` … | a hónap **első és harmadik** (vagy **második és negyedik**) ilyen napja |
| `1 / 06:00 - 18:00` | 1. műszak: időponthoz kötött esemény 06:00-tól 18:00-ig |
| `3 / 22:00 - 06:00` | 3. műszak: időponthoz kötött esemény az elszállítás napján 22:00-tól másnap reggel 06:00-ig |
| `1 /`, `2 /`, `3 /` (időpont nélkül) | egész napos esemény |

Az időpontok mindig kolozsvári idő szerint értendők (Europe/Bucharest), a nyári időszámítással együtt, akkor is, ha a Home Assistant más időzónát használ.

Az oldal nem magyarázza el a jelöléseit. Két értelmezés **feltételezés**:

1. Az **`1-3` / `2-4`** a hét adott napjának N-edik előfordulását jelenti a hónapban. Egy hónap ötödik szerdáján nincs üvegszállítás.
2. Az **éjszakai műszak** a megadott napon 22:00-kor kezdődik, nem az azt megelőző éjszakán.

Ha nálatok más napokon viszik el a szemetet, mint ami a naptárban látszik, kérlek, [nyiss egy issue-t](https://github.com/TepesLucian/deseuriclujnapoca/issues) az utcáddal és azzal, ami valójában történik.

**Nem tartalmazza:** az ünnepnapokat, az egyszeri változásokat, valamint a lomtalanítást és a különleges kampányokat. Az oldal ezeket nem sorolja fel.

## Irányítópult- és automatizálási példák

### Naptárkártya

```yaml
type: calendar
initial_view: listWeek
entities:
  - calendar.calea_dorobantilor_hazak_vegyes_hulladek
  - calendar.calea_dorobantilor_hazak_papir_es_karton
  - calendar.calea_dorobantilor_hazak_muanyag_es_fem
  - calendar.calea_dorobantilor_hazak_uveg
```

### Emlékeztető elszállítás előtt

A [naptár-eseményindító](https://www.home-assistant.io/docs/automation/trigger/#calendar-trigger) az esemény kezdetéhez képest aktiválódik. Az eltolást (`offset`) az utcád időpontjaihoz igazítsd:

| Az elszállítás kezdete | Eltolás előző esti 18:00-s emlékeztetőhöz | Eltolás előző esti 20:00-hoz |
| --- | --- | --- |
| 06:00 (1. műszak) | `-12:00:00` | `-10:00:00` |
| 22:00 (3. műszak) | `-04:00:00` (aznap 18:00) | `-02:00:00` (aznap 20:00) |
| egész nap (00:00) | `-06:00:00` | `-04:00:00` |

```yaml
automation:
  - alias: "Kukák: emlékeztető elszállítás előtt"
    triggers:
      - trigger: calendar
        event: start
        entity_id:
          - calendar.calea_dorobantilor_hazak_vegyes_hulladek
          - calendar.calea_dorobantilor_hazak_papir_es_karton
          - calendar.calea_dorobantilor_hazak_muanyag_es_fem
          - calendar.calea_dorobantilor_hazak_uveg
        offset: "-04:00:00"
    actions:
      - action: notify.mobile_app_telefonom
        data:
          title: "Tedd ki a kukát"
          message: >-
            {{ trigger.calendar_event.summary }}: ma este viszik, kezdés:
            {{ as_timestamp(trigger.calendar_event.start) | timestamp_custom('%H:%M') }}.
```

### Visznek ma valamit?

```yaml
actions:
  - action: calendar.get_events
    target:
      entity_id: calendar.calea_dorobantilor_hazak_uveg
    data:
      start_date_time: "{{ today_at() }}"
      end_date_time: "{{ today_at() + timedelta(days=1) }}"
    response_variable: uveg
  - if: "{{ uveg['calendar.calea_dorobantilor_hazak_uveg'].events | count > 0 }}"
    then:
      - action: notify.mobile_app_telefonom
        data:
          message: "Ma viszik az üveget."
```

## Hibaelhárítás

| Probléma | Teendő |
| --- | --- |
| Beállításkor: *Egyetlen utca sem felel meg ennek a névnek* | Írd be a név egy rövidebb, jellegzetes részét, például `Dorobantilor` a `Calea Dorobantilor nr. 5` helyett. Ellenőrizd a helyesírást [az oldalon](https://e-primariaclujnapoca.ro/deseuri/). Az utcaneveket románul kell beírni. |
| Beállításkor: *Túl sok utca felel meg* | Írj be többet a névből. Az oldal legfeljebb 500 sort ad vissza. |
| Beállításkor: *Az e-primariaclujnapoca.ro nem érhető el* | Az oldal nem működik, vagy a Home Assistantnak nincs internet-hozzáférése. A [napló](#napló) megmondja, melyik. Próbáld újra később. |
| Beállításkor: *Az oldal váratlan választ adott* | Lehet, hogy az oldalt karbantartják, vagy megváltozott. A napló megmutatja, mit küldött vissza. Ha nem múlik el, [nyiss egy issue-t](https://github.com/TepesLucian/deseuriclujnapoca/issues). |
| A szállítási rend elavultnak tűnik | Keress a [naplóban](#napló) ettől az integrációtól származó hibákat. Kiesés alatt a naptárak az utolsó ismert szállítási rendet mutatják. Azonnali ellenőrzéshez futtasd az **Entitás frissítése** (*Update entity*) műveletet az utca egyik entitásán. |
| Egy naptárban nincs esemény | Ehhez a hulladéktípushoz az oldal nem ad meg napot az utcádra, vagy az oldal olyan napformátumot használ, amelyet az integráció még nem ismer. Utóbbi esetben a naplóban *cannot understand the … collection days* figyelmeztetés szerepel; kérlek, jelezd. |
| A napok nem egyeznek a valósággal | Lásd a [feltételezéseket](#hogyan-olvassa-a-szállítási-rendet). Vesd össze az oldallal és a [diagnosztikával](#diagnosztika), aztán nyiss egy issue-t. |

### Napló

A problémák a Home Assistant naplójába kerülnek: **Beállítások → Rendszer → Naplók** (*Settings → System → Logs*), majd keress rá a `deseuri_cluj` kifejezésre. Minden problémát **egyszer** naplóz, nem minden ellenőrzéskor, és akkor is ír egy üzenetet, amikor megoldódik. Minden üzenet az utcával kezdődik, így több utcát is meg tudsz különböztetni. A naplóüzenetek angolul vannak, hogy könnyű legyen rájuk keresni és bejelenteni őket.

| Szint | Üzenet (rövidítve) | Jelentése és teendő |
| --- | --- | --- |
| error | `Error fetching Str. X (házak) schedule data: could not reach e-primariaclujnapoca.ro (no answer within 30 seconds). The calendars keep showing the last known schedule; next try in 30 minutes` | Az oldal nem működik, lassú, vagy a hálózatodról nem érhető el. Nincs teendő; magától újrapróbálja. A zárójelben lévő ok többet elárul, például DNS- vagy kapcsolódási hibát. |
| error | `… answered HTTP 503 (a problem on the city's server; usually temporary)` | A hivatal szerverén probléma van. Magától újrapróbálja. |
| error | `… answered HTTP 302 (a redirect to …, which is not followed)` | Az oldal elköltözött, vagy karbantartási oldalt mutat. Az [adatvédelmed](#adatvédelem) érdekében az integráció nem követi. Ha nem múlik el, nyiss egy issue-t. |
| error | `… the site's answer has no results table, so its page format may have changed (… starting with: '…')` | Az oldal olyan választ küldött, amelyet az integráció nem ismer fel. Az üzenet az oldal elejét mutatja. Ha egy napnál tovább tart, nyiss egy issue-t ezzel a sorral. |
| error | `Str. X (házak) is no longer listed on https://e-primariaclujnapoca.ro/deseuri/ …` | Az utca eltűnt az oldalról, talán mert átnevezték. Nézd meg az oldalt. Aztán töröld az utcát a Home Assistantban, és add hozzá újra. |
| error | `… now has 2 schedules on the site and the one you picked (#3) is gone …` | A hivatal megváltoztatta az utca felosztását. Töröld az utcát, és add hozzá újra, hogy a megfelelő sort válaszd. |
| warning | `… you picked schedule #2 for this street, but the site now lists only one; using that one` | Az utca már nincs felosztva. Nincs teendő. |
| warning | `… cannot understand the glass collection days '…' …` | Az oldal új napformátumot használ, ezért az a naptár üres. Kérlek, nyiss egy issue-t ezzel a sorral. |
| warning | `The columns of the schedule table on e-primariaclujnapoca.ro have changed …` | Megváltozott az oldal táblázatának elrendezése, így a napok rossz naptárba kerülhetnek. Kérlek, nyiss egy issue-t ezzel a sorral. |
| warning | `… Using the schedule saved before the restart until the site answers …` | A Home Assistant akkor indult el, amikor az oldal nem működött. Nincs teendő. |
| warning | `Setup: searching for '…' failed: …` | Akkor jelenik meg, amikor a beállítási képernyő azt írja, hogy *nem érhető el* vagy *váratlan választ adott*, és a tényleges okot mutatja. |
| info | `… e-primariaclujnapoca.ro answers again; the schedule is up to date` és `Fetching … schedule data recovered` | A probléma megoldódott. |
| info | `… the schedule changed on e-primariaclujnapoca.ro: Üveg: Miercuri 1-3 → Joi 2-4` | A hivatal módosította a szállítási rendedet. Lásd: [Értesítés a szállítási rend változásáról](#értesítés-a-szállítási-rend-változásáról). |
| info | `… checking e-primariaclujnapoca.ro every 6 hours from now on` | Módosítottad az [ellenőrzési időközt](#opciók). |

Az info szintű üzenetek csak akkor jelennek meg, ha a naplózási szint tartalmazza az `info` szintet.

### Részletes (debug) napló

Minden részlethez (minden kérés az eredményével, méretével és időtartamával, valamint minden letöltött szállítási rend) kapcsold be a részletes naplózást:

1. **Beállítások → Eszközök és szolgáltatások → Deșeuri Cluj-Napoca → ⋮ → Hibakeresési naplózás engedélyezése** (*Enable debug logging*).
2. Idézd elő a problémát, például futtasd az **Entitás frissítése** műveletet az utca egyik naptárán, vagy adj hozzá egy utcát.
3. Térj vissza ugyanabba a menübe, és válaszd a **Hibakeresési naplózás letiltása** (*Disable debug logging*) pontot. A böngésződ letölti a naplófájlt.

Vagy a `configuration.yaml` fájlban (újraindítás szükséges):

```yaml
logger:
  logs:
    custom_components.deseuri_cluj: debug
```

### Diagnosztika

**Beállítások → Eszközök és szolgáltatások → Deșeuri Cluj-Napoca → ⋮** az utcánál → **Diagnosztika letöltése** (*Download diagnostics*) egy JSON-fájlt ad, benne:
- az integráció verziójával és az utca beállításaival;
- hogy sikerült-e az utolsó ellenőrzés, mikor volt az utolsó sikeres, mi volt az utolsó hiba, és mikor esedékes a következő ellenőrzés;
- a szállítási renddel pontosan úgy, ahogy az oldalon szerepel, és azzal, **hogyan értelmezte az egyes napszövegeket** (a hét napjai, a hónap hetei, időpontok), így egy félreolvasott szállítási rend könnyen észrevehető;
- az újraindításokhoz elmentett szállítási renddel és az utolsó változással.

Kérlek, csatold a hibabejelentésekhez. Tartalmazza az **utca nevét** (a házszámot és a helyzetedet nem). Ha szeretnéd, előbb töröld belőle.

## Eltávolítás

1. **Beállítások → Eszközök és szolgáltatások → Deșeuri Cluj-Napoca** → ⋮ minden utcánál → **Törlés** (*Delete*).
2. Ha HACS-szal telepítetted: **HACS → Deșeuri Cluj-Napoca → ⋮ → Remove**. Egyébként töröld a `custom_components/deseuri_cluj` mappát.
3. Indítsd újra a Home Assistantot.

Egy utca törlésekor az elmentett szállítási rendje is törlődik a `.storage` mappából.

## Fejlesztés

```text
custom_components/deseuri_cluj/
├── __init__.py       indítás / leállítás
├── api.py            az oldal kliense és a HTML feldolgozása
├── schedule.py       napok és műszakok értelmezése, dátumok előállítása (HA-importok nélkül)
├── coordinator.py    időszakos lekérés, a kiválasztott sor kiválasztása, változások észlelése
├── changes.py        két szállítási rend összevetése és a különbség leírása
├── calendar.py       a négy naptár-entitás
├── event.py          a szállítási rend változását jelző esemény-entitás
├── entity.py         közös entitásalap: eszközadatok, elérhetőség
├── diagnostics.py    a diagnosztika letöltése
├── config_flow.py    utcakeresés és sorválasztás
├── const.py
├── brand/            ikon és logó (HA 2026.3+ mutatja)
├── strings.json
└── translations/     en, ro, hu
tests/                pytest tesztek, 100%-os sor- és áglefedettség (a test_privacy.py az Adatvédelem szakaszt ellenőrzi)
scripts/make_icon.py  újrarajzolja az ikonokat
```

A tesztek futtatása (Python 3.13):

```sh
uv venv -p 3.13 .venv
uv pip install -r requirements_test.txt
.venv/bin/pytest --cov=custom_components.deseuri_cluj --cov-branch --cov-report=term-missing
```

A tesztek az oldal egy szimulált másolatát használják, amely úgy viselkedik, mint az igazi. Ha az élő oldalon is ellenőriznéd (ezt csinálja hetente a CI):

```sh
DESEURI_LIVE=1 .venv/bin/pytest tests/test_live.py
```

A `tests/fixtures/site_values.json` minden nap- és műszakformátumot felsorol, amelyet az oldal az integráció megírásakor használt. Mindegyikre van teszt, hogy helyesen értelmezi.

A GitHub Actions minden pushnál lefuttatja a teszteket, a [HACS-ellenőrzést](https://github.com/hacs/action) és a [hassfestet](https://developers.home-assistant.io/blog/2020/04/16/hassfest/).

A hozzájárulásokat szívesen fogadom. Kérlek, minden módosításhoz adj egy tesztet.

## Licenc

[MIT](LICENSE) © 2026 Lucian Victor Tepes

Ez a projekt semmilyen módon nem kapcsolódik a kolozsvári polgármesteri hivatalhoz (Primăria Cluj-Napoca), és az nem is hagyta jóvá. A szállítási rend adatai a közzétevőéi; ez az integráció csak megjeleníti őket.
