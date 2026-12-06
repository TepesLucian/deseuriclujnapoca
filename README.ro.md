<p align="center">
  <img src="custom_components/deseuri_cluj/brand/icon@2x.png" alt="Pictograma Deșeuri Cluj-Napoca" width="160">
</p>

<h1 align="center">Deșeuri Cluj-Napoca pentru Home Assistant</h1>

<p align="center">
  <a href="README.md">English</a> | <b>Română</b> | <a href="README.hu.md">Magyar</a>
</p>

<p align="center">
  Vezi în calendarul Home Assistant în ce zile se ridică gunoiul și deșeurile reciclabile de pe strada ta din Cluj-Napoca.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/deseuriclujnapoca/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/deseuriclujnapoca/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/deseuriclujnapoca" alt="Versiune"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/deseuriclujnapoca" alt="Licență: MIT"></a>
</p>

> [!IMPORTANT]
> **Acesta este un proiect neoficial, făcut de comunitate.** Nu este realizat, aprobat, susținut sau întreținut de Primăria Cluj-Napoca sau de operatorii de salubritate și nu are nicio legătură cu aceștia. Integrarea doar citește pagina publică cu programul de colectare de pe [e-primariaclujnapoca.ro/deseuri](https://e-primariaclujnapoca.ro/deseuri/). Dacă calendarul nu se potrivește cu informațiile oficiale ale primăriei, ține cont de cele oficiale. Problemele legate de această integrare se raportează în [secțiunea de issues a acestui proiect](https://github.com/TepesLucian/deseuriclujnapoca/issues), nu la primărie.

> 🤖 **Construit cu AI.** Acest proiect a fost scris cu [Claude](https://claude.ai) (Anthropic),
> sub îndrumare umană. Este testat cu o suită de teste automate și pe site-ul real
> e-primariaclujnapoca.ro. Dacă preferi să nu folosești software realizat cu ajutorul AI,
> această integrare nu este pentru tine.

---

## Cuprins

- [Funcționalități](#funcționalități)
- [Instalare](#instalare)
- [Configurare](#configurare)
- [Opțiuni](#opțiuni)
- [Ce primești](#ce-primești)
- [Notificări la schimbarea programului](#notificări-la-schimbarea-programului)
- [Confidențialitate](#confidențialitate)
- [Cum este citit programul](#cum-este-citit-programul)
- [Exemple de panou și automatizări](#exemple-de-panou-și-automatizări)
- [Depanare](#depanare)
  - [Jurnal](#jurnal)
  - [Jurnal detaliat (debug)](#jurnal-detaliat-debug)
  - [Diagnostic](#diagnostic)
- [Dezinstalare](#dezinstalare)
- [Dezvoltare](#dezvoltare)
- [Licență](#licență)

## Funcționalități

- **Patru calendare pentru fiecare stradă:** deșeu rezidual, hârtie și carton, plastic și metal, sticlă. În panoul Calendar poți da fiecăruia o culoare și îl poți afișa sau ascunde.
- **Orele corecte:** colectările cu interval orar devin evenimente cu oră, de exemplu 06:00–18:00. Tura de noapte (22:00–06:00) ține până a doua zi dimineață.
- **Toate formatele de program folosite de site:** o zi pe săptămână (`Luni`), mai multe zile (`Ma-J-S`, `Marti, Vineri`), zilnic (`Zilnic L-D`) și sticla din două în două săptămâni (`Miercuri 1-3`, `Joi 2-4`).
- **Case și blocuri:** au programe diferite, iar la configurare alegi varianta potrivită. La fel pentru străzile împărțite în tronsoane cu zile proprii.
- **Mereu la zi:** programul este verificat o dată pe zi, așa că schimbările făcute de primărie apar singure. Poți [schimba cât de des](#opțiuni), de la o dată pe oră la o dată pe săptămână.
- **Te anunță când se schimbă programul:** o entitate de tip eveniment *Schimbare program* și evenimentul `deseuri_cluj_schedule_changed` permit unei automatizări să te anunțe, de exemplu „Sticlă: Miercuri 1-3 → Joi 2-4”. Sunt prinse și schimbările făcute cât timp Home Assistant era oprit.
- **Funcționează și când site-ul primăriei nu merge:** calendarele păstrează ultimul program cunoscut, site-ul este verificat din nou după 30 de minute, iar fiecare problemă este scrisă o singură dată în jurnal, cu motivul și ce ai de făcut. Fișierul de [diagnostic](#diagnostic) ajută la raportarea problemelor.
- **Română, engleză și maghiară:** ecranele de configurare, numele calendarelor și titlurile evenimentelor urmează limba setată în Home Assistant.
- **Confidențialitate:** se trimite doar numele străzii și doar către site-ul primăriei. Fără urmărire, fără alte servere. Vezi [Confidențialitate](#confidențialitate).
- **Fără cont, fără cheie API, fără pachete Python suplimentare.**
- **Merge cu declanșatoarele de calendar**, de exemplu „amintește-mi cu o seară înainte de ridicarea sticlei”.

## Instalare

### Varianta 1: HACS (recomandat)

Apasă butonul pentru a deschide acest proiect în HACS pe Home Assistant-ul tău:

[![Deschide instanța Home Assistant și acest depozit în Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=deseuriclujnapoca&category=integration)

Apoi apasă **Download** și **repornește Home Assistant**.

<details>
<summary>Fără buton</summary>

1. Deschide **HACS** în Home Assistant.
2. Apasă meniul **⋮** din dreapta sus → **Custom repositories**.
3. Repository: `https://github.com/TepesLucian/deseuriclujnapoca`, Type: **Integration** → **Add**.
4. Caută **Deșeuri Cluj-Napoca** în HACS, deschide-l și apasă **Download**.
5. Repornește Home Assistant.

</details>

### Varianta 2: Manual

1. Descarcă [ultima versiune](https://github.com/TepesLucian/deseuriclujnapoca/releases) (sau clonează acest depozit).
2. Copiază folderul `custom_components/deseuri_cluj` în folderul `custom_components` din directorul de configurare Home Assistant (cel în care se află `configuration.yaml`). Creează `custom_components` dacă nu există.
3. Repornește Home Assistant.

### Cerințe

- Home Assistant **2025.3** sau mai nou.
- Home Assistant **2026.3** sau mai nou pentru a vedea pictograma integrării. Versiunile mai vechi afișează o pictogramă generică; în rest totul funcționează la fel.
- Home Assistant trebuie să poată accesa `https://e-primariaclujnapoca.ro`.

## Configurare

După instalare și repornire, apasă:

[![Deschide instanța Home Assistant și începe configurarea unei integrări noi.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=deseuri_cluj)

sau mergi la **Setări → Dispozitive și servicii → Adaugă integrare** (*Settings → Devices & services → Add integration*) → **Deșeuri Cluj-Napoca**.

1. **Scrie numele străzii** sau o parte din el și trimite:
   - Diacriticele și prefixul sunt opționale: `Orăștiei`, `Orastiei` și `Str. Orastiei` merg toate.
   - Scrie cel puțin 3 litere. Dacă se potrivesc peste 500 de străzi, ți se va cere să scrii mai mult.
2. **Alege varianta ta.** Vezi toate rezultatele, fiecare cu programul ei, de exemplu
   `Str. Orastiei — case — rezidual Joi · carton Vineri · plastic Luni · sticlă Miercuri 1-3`
   - **casele** (`CS`) și **blocurile** (`AP`) apar separat.
   - Unele străzi au **mai multe variante de același tip**, pentru tronsoane diferite ale străzii. Site-ul nu spune ce tronson acoperă fiecare variantă, așa că alege-o pe cea ale cărei zile corespund colectărilor pe care le vezi pe strada ta. Dacă nu ești sigur, adaug-o și compar-o cu următoarele colectări; o poți șterge și alege alta oricând.
   - Dacă se potrivește o singură variantă, acest pas este sărit.

Pentru a urmări mai multe străzi (acasă, părinți, birou), adaugă integrarea din nou pentru fiecare.

> [!NOTE]
> De ce nu este luată strada din Home Assistant? Home Assistant păstrează doar coordonatele locuinței, nu și adresa. Transformarea coordonatelor într-o stradă ar însemna trimiterea locației tale către un serviciu de geocodare, lucru pe care această integrare îl evită (vezi [Confidențialitate](#confidențialitate)).

## Opțiuni

Fiecare stradă are o singură opțiune: cât de des este verificat site-ul. Deschide **Setări → Dispozitive și servicii → Deșeuri Cluj-Napoca**, apoi apasă **Configurează** (⚙, *Configure*) la strada respectivă.

| Opțiune | Implicit | Valori permise | Ce face |
| --- | --- | --- | --- |
| Verifică la fiecare (ore) | `24` (o dată pe zi) | `1` – `168` (o săptămână) | Cât de des este citit programul de pe e-primariaclujnapoca.ro. Calendarele și [declanșatorul de schimbare a programului](#notificări-la-schimbarea-programului) se actualizează după fiecare verificare. |

O valoare nouă se aplică imediat, fără repornire. Integrarea verifică site-ul o dată pe loc, apoi respectă noul interval. Primăria schimbă rar programul, așa că o dată pe zi este suficient. Un interval mai scurt înseamnă doar că afli mai repede de o schimbare, cu prețul mai multor cereri către site-ul primăriei.

Pentru o verificare imediată, fără să schimbi opțiunea, folosește acțiunea **Actualizează entitatea** (`homeassistant.update_entity`, *Update entity*) pe oricare dintre entitățile străzii.

Poți opri complet verificările automate: meniul ⋮ al străzii → **Opțiuni de sistem** (*System options*) → dezactivează **Enable polling for changes**.

## Ce primești

Fiecare stradă devine un dispozitiv cu patru entități calendar și o [entitate de tip eveniment](#notificări-la-schimbarea-programului):

| Calendar (română) | Calendar (engleză) | Calendar (maghiară) | Coloana de pe site |
| --- | --- | --- | --- |
| Deșeu rezidual | Residual waste | Vegyes hulladék | Zi colectare deseu rezidual |
| Hârtie și carton | Paper and cardboard | Papír és karton | Zi colectare reciclabil - Carton |
| Plastic și metal | Plastic and metal | Műanyag és fém | Zi colectare reciclabil - Plastic Metal |
| Sticlă | Glass | Üveg | Zi colectare reciclabil - Sticla |

ID-urile entităților sunt formate din numele dispozitivului și depind de limba setată în Home Assistant când ai adăugat strada. Cu Home Assistant în română, pentru *Calea Dorobantilor (case)*:

```
calendar.calea_dorobantilor_case_deseu_rezidual
calendar.calea_dorobantilor_case_hartie_si_carton
calendar.calea_dorobantilor_case_plastic_si_metal
calendar.calea_dorobantilor_case_sticla
event.calea_dorobantilor_case_schimbare_program
```

Cu Home Assistant în engleză sau maghiară, ID-urile sunt în limba respectivă (de exemplu `calendar.calea_dorobantilor_houses_glass` sau `calendar.calea_dorobantilor_hazak_uveg`, vezi [README-ul în engleză](README.md) și [cel în maghiară](README.hu.md)). Le găsești pe ale tale la **Setări → Dispozitive și servicii → Deșeuri Cluj-Napoca**.

**Starea** fiecărui calendar este `on` cât timp are loc o colectare și `off` în rest. Atributele descriu colectarea curentă sau următoarea:

| Atribut | Exemplu |
| --- | --- |
| `message` | `Sticlă` |
| `start_time` | `2026-12-04 22:00:00` |
| `end_time` | `2026-12-05 06:00:00` |
| `all_day` | `false` |
| `location` | `Calea Dorobantilor` |
| `description` | textul de pe site pentru zi și tură, plus un link către site |

**Când site-ul nu poate fi accesat:**
- Calendarele **păstrează ultimul program cunoscut**, deci memento-urile continuă să funcționeze. Primăria schimbă rar programul, așa că aproape sigur este tot cel corect.
- Integrarea încearcă din nou după **30 de minute**, în loc să aștepte un interval întreg.
- Problema este scrisă o singură dată în jurnal, iar când site-ul răspunde din nou apare un mesaj. Vezi [Jurnal](#jurnal).
- Dacă Home Assistant pornește cât timp site-ul nu merge, calendarele folosesc programul salvat înainte de repornire.
- La prima configurare, când încă nu există niciun program salvat, Home Assistant reîncearcă singur configurarea.

## Notificări la schimbarea programului

La fiecare verificare ([o dată pe zi, implicit](#opțiuni)), integrarea compară programul de pe site pentru strada ta cu ultimul văzut. Dacă ceva diferă:

1. Se declanșează entitatea **Schimbare program** a străzii (`event.<stradă>_schimbare_program`). Starea ei devine momentul schimbării, iar atributele descriu ce s-a schimbat.
2. Se trimite evenimentul **`deseuri_cluj_schedule_changed`** pe magistrala de evenimente a Home Assistant, pentru automatizările YAML care urmăresc toate străzile odată.
3. Schimbarea este scrisă în jurnal (nivel info).

Când acestea se declanșează, calendarele arată deja noul program, deci o automatizare le poate citi imediat.

Ultimul program văzut este salvat în spațiul de stocare al Home Assistant (`.storage/deseuri_cluj.<id intrare>`). Astfel, o schimbare făcută de primărie cât timp Home Assistant era oprit este raportată la următoarea pornire. Nu se declanșează nimic la prima adăugare a unei străzi sau când site-ul este temporar inaccesibil.

Atât atributele entității, cât și datele evenimentului conțin:

| Cheie | Exemplu | Ce înseamnă |
| --- | --- | --- |
| `street` | `Calea Dorobantilor` | strada |
| `client_type` | `CS` | `CS` case, `AP` blocuri |
| `changes` | `{"glass_days": {"old": "Miercuri 1-3", "new": "Joi 2-4"}}` | fiecare câmp schimbat, cu textul vechi și cel nou de pe site |
| `streams` | `["glass"]` | calendarele afectate: `residual` (rezidual), `paper` (hârtie), `plastic`, `glass` (sticlă) |
| `summary` | `Sticlă: Miercuri 1-3 → Joi 2-4` | text gata de trimis, câte un rând pentru fiecare schimbare, în limba Home Assistant |

Evenimentul de pe magistrală are și `config_entry_id`. Cheile posibile din `changes` sunt `residual_days`, `residual_shift`, `paper_days`, `plastic_days`, `glass_days` și `recycling_shift`. O schimbare în `recycling_shift` afectează împreună hârtia, plasticul și sticla.

### Anunță-mă când se schimbă programul (o stradă)

În editorul de automatizări alege declanșatorul **Entitate → Stare** (*Entity → State*) și entitatea *Schimbare program*. În YAML:

```yaml
automation:
  - alias: "Gunoi: program schimbat"
    triggers:
      - trigger: state
        entity_id: event.calea_dorobantilor_case_schimbare_program
        not_from: unavailable
    conditions:
      # Doar schimbări reale: ignoră pornirea Home Assistant și revenirea site-ului după o pană.
      - condition: template
        value_template: >-
          {{ trigger.from_state is not none
             and trigger.to_state.state not in ['unavailable', 'unknown'] }}
    actions:
      - action: notify.mobile_app_telefonul_meu
        data:
          title: "S-a schimbat programul de gunoi"
          message: "{{ trigger.to_state.attributes.summary }}"
```

### Anunță-mă când se schimbă programul oricărei străzi

```yaml
automation:
  - alias: "Gunoi: orice program schimbat"
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    actions:
      - action: persistent_notification.create
        data:
          title: "Program schimbat: {{ trigger.event.data.street }}"
          message: "{{ trigger.event.data.summary }}"
```

### Doar când se schimbă sticla

```yaml
    triggers:
      - trigger: event
        event_type: deseuri_cluj_schedule_changed
    conditions:
      - condition: template
        value_template: "{{ 'glass' in trigger.event.data.streams }}"
```

Ca să încerci o automatizare fără să aștepți primăria, trimite un eveniment de test din **Instrumente pentru dezvoltatori → Evenimente** (*Developer tools → Events*). Folosește tipul de eveniment `deseuri_cluj_schedule_changed` și date de forma:

```yaml
street: Calea Dorobantilor
client_type: CS
changes:
  glass_days:
    old: Vineri
    new: Joi 2-4
streams: [glass]
summary: "Sticlă: Vineri → Joi 2-4"
```

## Confidențialitate

> [!NOTE]
> **Numele străzii tale este trimis doar către site-ul primăriei, [e-primariaclujnapoca.ro](https://e-primariaclujnapoca.ro/deseuri/). Nimic altceva despre tine sau locuința ta nu este trimis nicăieri.**

### Ce se trimite și unde

Integrarea face un singur fel de cerere:

| | |
| --- | --- |
| **Către** | `https://e-primariaclujnapoca.ro/deseuri/search-new.php`, căutarea publică a programului de pe site-ul primăriei, prin HTTPS. Nimic altceva, niciodată. |
| **Conținut** | două câmpuri de formular, aceleași ca la căutarea de pe site: `searchq` (numele străzii, cu litere mici și fără diacritice) și `campuri=0` |
| **Când** | la configurare, după ce scrii strada, apoi o dată la fiecare interval de verificare ([o dată pe zi, implicit](#opțiuni)) |

- **Doar numele străzii.** La configurare este textul pe care îl scrii. După aceea este numele străzii așa cum apare pe site, de exemplu `Str. Orastiei`, uneori urmat de o a doua cerere doar cu `Orastiei`, pentru că site-ul ignoră prefixele.
- **Nu se trimit niciodată:** numărul casei, numele locuinței din Home Assistant, locația, coordonatele sau fusul orar, numele tău sau alte date personale.
- **Niciun alt server:** fără statistici, telemetrie, geocodare sau API-uri ale altor firme și fără vreun server al autorului proiectului.
- **Redirecționările sunt refuzate.** Dacă site-ul ar răspunde vreodată cu o redirecționare către altă adresă, integrarea ar trata-o ca pe o eroare, fără s-o urmeze. Astfel strada ta nu poate fi transmisă mai departe.
- **Fără software suplimentar.** Integrarea nu are nevoie de pachete Python în plus și folosește rețeaua doar prin clientul HTTP inclus în Home Assistant.
- **Față de vizitarea site-ului în browser:** pagina încarcă Google Analytics, Google reCAPTCHA și un widget de chat. Integrarea nu încarcă nimic din toate acestea, ci trimite doar cererea de căutare, deci aceste firme nu văd niciodată strada ta.

Ca la orice site pe care îl accesezi, serverul primăriei vede **adresa ta IP publică**, plus antetele HTTP obișnuite care arată că cererea vine de la Home Assistant și ce versiune. Acestea nu spun nimic despre adresa ta. La configurare scrie doar numele străzii, nu și numărul casei; integrarea nu are nevoie de el.

### Ce se păstrează și unde

Totul rămâne în Home Assistant-ul tău:

- strada, tipul (case sau blocuri) și varianta aleasă, în intrarea de configurare a integrării;
- ultimul program văzut, în `.storage/deseuri_cluj.<id intrare>`, ca să poată fi observate [schimbările de program](#notificări-la-schimbarea-programului) și peste reporniri. Este șters când ștergi strada;
- numele străzii în evenimentele din calendar, în atributele entității *Schimbare program* și în mesajele din jurnal. Acestea sunt locale, ca toate celelalte date din Home Assistant.
- Fișierul de [diagnostic](#diagnostic) pe care îl poți descărca conține numele străzii. Nu se încarcă nimic nicăieri decât dacă atașezi tu fișierul undeva.

### Verificat prin teste

`tests/test_privacy.py` verifică fiecare punct din această secțiune:
- fiecare cerere făcută la configurare, la schimbarea opțiunilor, la verificări și la reîncărcări merge la acea unică adresă și conține doar cele două câmpuri;
- numele locuinței, coordonatele și un număr de casă nu apar niciodată într-o cerere;
- redirecționările nu sunt urmate;
- nicio altă parte a codului nu face cereri în rețea și nu folosește alte biblioteci de rețea.

## Cum este citit programul

| Text pe site | Ce înseamnă în calendar |
| --- | --- |
| `Luni`, `Marti`, `Miercuri`, `Joi`, `Vineri`, `Sambata` | acea zi, în fiecare săptămână |
| `Marti, Vineri` | fiecare zi din listă, în fiecare săptămână |
| `L-Mi-Vi`, `Ma-J-S` | zile prescurtate (L, Ma, Mi, J, Vi, S, D), în fiecare săptămână. Este o listă, nu un interval. |
| `Zilnic L-D` | în fiecare zi, de luni până duminică |
| `Miercuri 1-3`, `Joi 2-4`, `Vineri 1-3` … | **prima și a treia** (sau **a doua și a patra**) zi de acel fel din lună |
| `1 / 06:00 - 18:00` | tura 1: eveniment de la 06:00 la 18:00 |
| `3 / 22:00 - 06:00` | tura 3: eveniment de la 22:00 în ziua colectării până la 06:00 a doua zi |
| `1 /`, `2 /`, `3 /` (fără ore) | eveniment pe toată ziua |

Orele sunt mereu ora Clujului (Europe/Bucharest), inclusiv ora de vară, chiar dacă Home Assistant folosește alt fus orar.

Site-ul nu explică notațiile. Două interpretări sunt **presupuneri**:

1. **`1-3` / `2-4`** este citit ca a N-a apariție a acelei zile în lună. A cincea miercuri din lună nu are colectare de sticlă.
2. **Tura de noapte** începe în ziua afișată, la 22:00, nu în noaptea dinaintea ei.

Dacă gunoiul este ridicat în alte zile decât arată calendarul, te rog [deschide un issue](https://github.com/TepesLucian/deseuriclujnapoca/issues) cu strada ta și ce se întâmplă de fapt.

**Nu sunt incluse:** sărbătorile legale, schimbările punctuale, colectarea deșeurilor voluminoase sau campaniile speciale. Site-ul nu le afișează.

## Exemple de panou și automatizări

### Card de calendar

```yaml
type: calendar
initial_view: listWeek
entities:
  - calendar.calea_dorobantilor_case_deseu_rezidual
  - calendar.calea_dorobantilor_case_hartie_si_carton
  - calendar.calea_dorobantilor_case_plastic_si_metal
  - calendar.calea_dorobantilor_case_sticla
```

### Memento înainte de colectare

Un [declanșator de calendar](https://www.home-assistant.io/docs/automation/trigger/#calendar-trigger) pornește relativ la începutul evenimentului. Alege decalajul (`offset`) după orele de pe strada ta:

| Colectarea începe la | Decalaj pentru memento la 18:00 în seara dinainte | Decalaj pentru 20:00 în seara dinainte |
| --- | --- | --- |
| 06:00 (tura 1) | `-12:00:00` | `-10:00:00` |
| 22:00 (tura 3) | `-04:00:00` (18:00 în aceeași zi) | `-02:00:00` (20:00 în aceeași zi) |
| toată ziua (00:00) | `-06:00:00` | `-04:00:00` |

```yaml
automation:
  - alias: "Gunoi: memento înainte de colectare"
    triggers:
      - trigger: calendar
        event: start
        entity_id:
          - calendar.calea_dorobantilor_case_deseu_rezidual
          - calendar.calea_dorobantilor_case_hartie_si_carton
          - calendar.calea_dorobantilor_case_plastic_si_metal
          - calendar.calea_dorobantilor_case_sticla
        offset: "-04:00:00"
    actions:
      - action: notify.mobile_app_telefonul_meu
        data:
          title: "Scoate pubela"
          message: >-
            {{ trigger.calendar_event.summary }} se ridică în seara asta
            de la {{ as_timestamp(trigger.calendar_event.start) | timestamp_custom('%H:%M') }}.
```

### Se ridică ceva azi?

```yaml
actions:
  - action: calendar.get_events
    target:
      entity_id: calendar.calea_dorobantilor_case_sticla
    data:
      start_date_time: "{{ today_at() }}"
      end_date_time: "{{ today_at() + timedelta(days=1) }}"
    response_variable: sticla
  - if: "{{ sticla['calendar.calea_dorobantilor_case_sticla'].events | count > 0 }}"
    then:
      - action: notify.mobile_app_telefonul_meu
        data:
          message: "Azi se ridică sticla."
```

## Depanare

| Problemă | Ce poți face |
| --- | --- |
| La configurare: *Nicio stradă nu se potrivește* | Scrie o parte mai scurtă și specifică din nume, de exemplu `Dorobantilor` în loc de `Calea Dorobantilor nr. 5`. Verifică scrierea pe [site](https://e-primariaclujnapoca.ro/deseuri/). |
| La configurare: *Prea multe rezultate* | Scrie mai mult din nume. Site-ul returnează cel mult 500 de rânduri. |
| La configurare: *Nu s-a putut accesa e-primariaclujnapoca.ro* | Site-ul nu merge sau Home Assistant nu are acces la internet. [Jurnalul](#jurnal) spune care dintre ele. Încearcă mai târziu. |
| La configurare: *Site-ul a răspuns neașteptat* | Site-ul poate fi în mentenanță sau s-a schimbat. Jurnalul arată ce a trimis. Dacă persistă, [deschide un issue](https://github.com/TepesLucian/deseuriclujnapoca/issues). |
| Programul pare vechi | Caută în [jurnal](#jurnal) erori de la această integrare. Cât timp site-ul nu merge, calendarele păstrează ultimul program cunoscut. Pentru o verificare imediată, rulează acțiunea **Actualizează entitatea** (*Update entity*) pe una dintre entitățile străzii. |
| Un calendar nu are evenimente | Pentru acel tip de deșeu nu este trecută nicio zi pe site pentru strada ta, sau site-ul folosește un format de zile pe care integrarea nu îl cunoaște încă. În al doilea caz, jurnalul conține un avertisment *cannot understand the … collection days*; te rog raportează-l. |
| Zilele nu corespund realității | Vezi [presupunerile](#cum-este-citit-programul). Compară cu site-ul și cu [diagnosticul](#diagnostic), apoi deschide un issue. |

### Jurnal

Problemele sunt scrise în jurnalul Home Assistant: **Setări → Sistem → Jurnale** (*Settings → System → Logs*), apoi caută `deseuri_cluj`. Fiecare problemă este scrisă **o singură dată**, nu la fiecare verificare, iar când se rezolvă apare un mesaj. Fiecare mesaj începe cu strada, ca să poți deosebi mai multe străzi. Mesajele din jurnal sunt în engleză, ca să poată fi căutate și raportate ușor.

| Nivel | Mesaj (prescurtat) | Ce înseamnă și ce faci |
| --- | --- | --- |
| error | `Error fetching Str. X (case) schedule data: could not reach e-primariaclujnapoca.ro (no answer within 30 seconds). The calendars keep showing the last known schedule; next try in 30 minutes` | Site-ul nu merge, merge greu sau nu poate fi accesat din rețeaua ta. Nu ai nimic de făcut; reîncearcă singur. Motivul din paranteză spune mai multe, de exemplu o eroare de DNS sau de conexiune. |
| error | `… answered HTTP 503 (a problem on the city's server; usually temporary)` | Serverul primăriei are o problemă. Reîncearcă singur. |
| error | `… answered HTTP 302 (a redirect to …, which is not followed)` | Site-ul s-a mutat sau afișează o pagină de mentenanță. Pentru [confidențialitatea](#confidențialitate) ta, integrarea nu urmează redirecționarea. Dacă persistă, deschide un issue. |
| error | `… the site's answer has no results table, so its page format may have changed (… starting with: '…')` | Site-ul a trimis o pagină pe care integrarea nu o recunoaște. Mesajul arată începutul paginii. Dacă durează mai mult de o zi, deschide un issue cu acest rând. |
| error | `Str. X (case) is no longer listed on https://e-primariaclujnapoca.ro/deseuri/ …` | Strada a dispărut de pe site, poate pentru că a fost redenumită. Verifică site-ul. Apoi șterge strada din Home Assistant și adaug-o din nou. |
| error | `… now has 2 schedules on the site and the one you picked (#3) is gone …` | Primăria a schimbat împărțirea străzii. Șterge strada și adaug-o din nou ca să alegi varianta potrivită. |
| warning | `… you picked schedule #2 for this street, but the site now lists only one; using that one` | Strada nu mai este împărțită. Nu ai nimic de făcut. |
| warning | `… cannot understand the glass collection days '…' …` | Site-ul folosește un format nou de zile, deci acel calendar este gol. Te rog deschide un issue cu acest rând. |
| warning | `The columns of the schedule table on e-primariaclujnapoca.ro have changed …` | S-au schimbat coloanele tabelului de pe site, deci zilele pot ajunge în calendarul greșit. Te rog deschide un issue cu acest rând. |
| warning | `… Using the schedule saved before the restart until the site answers …` | Home Assistant a pornit cât timp site-ul nu mergea. Nu ai nimic de făcut. |
| warning | `Setup: searching for '…' failed: …` | Apare când ecranul de configurare spune *Nu s-a putut accesa* sau *Site-ul a răspuns neașteptat* și arată motivul real. |
| info | `… e-primariaclujnapoca.ro answers again; the schedule is up to date` și `Fetching … schedule data recovered` | Problema s-a rezolvat. |
| info | `… the schedule changed on e-primariaclujnapoca.ro: Sticlă: Miercuri 1-3 → Joi 2-4` | Primăria ți-a schimbat programul. Vezi [Notificări la schimbarea programului](#notificări-la-schimbarea-programului). |
| info | `… checking e-primariaclujnapoca.ro every 6 hours from now on` | Ai schimbat [intervalul de verificare](#opțiuni). |

Mesajele de nivel info apar doar dacă nivelul jurnalului include `info`.

### Jurnal detaliat (debug)

Pentru toate detaliile (fiecare cerere cu rezultatul, mărimea și durata ei, plus fiecare program citit), pornește jurnalul detaliat:

1. **Setări → Dispozitive și servicii → Deșeuri Cluj-Napoca → ⋮ → Activează jurnalul de depanare** (*Enable debug logging*).
2. Reprodu problema, de exemplu rulează acțiunea **Actualizează entitatea** pe unul dintre calendarele străzii sau adaugă o stradă.
3. Întoarce-te în același meniu și alege **Dezactivează jurnalul de depanare** (*Disable debug logging*). Browserul descarcă fișierul de jurnal.

Sau, în `configuration.yaml` (necesită repornire):

```yaml
logger:
  logs:
    custom_components.deseuri_cluj: debug
```

### Diagnostic

**Setări → Dispozitive și servicii → Deșeuri Cluj-Napoca → ⋮** la stradă → **Descarcă diagnosticul** (*Download diagnostics*) îți dă un fișier JSON cu:
- versiunea integrării și setările străzii;
- dacă ultima verificare a reușit, când a fost ultima reușită, ultima eroare și când este următoarea verificare;
- programul exact cum apare pe site și **cum a fost înțeles fiecare text de zi** (zilele săptămânii, săptămânile din lună, orele), ca o citire greșită să fie ușor de văzut;
- programul salvat pentru reporniri și ultima schimbare de program.

Te rog atașează-l când raportezi o problemă. Conține **numele străzii** (nu numărul casei și nici locația). Dacă preferi, șterge-l înainte.

## Dezinstalare

1. **Setări → Dispozitive și servicii → Deșeuri Cluj-Napoca** → ⋮ la fiecare stradă → **Șterge** (*Delete*).
2. Dacă ai instalat cu HACS: **HACS → Deșeuri Cluj-Napoca → ⋮ → Remove**. Altfel șterge folderul `custom_components/deseuri_cluj`.
3. Repornește Home Assistant.

Ștergerea unei străzi șterge și programul ei salvat din `.storage`.

## Dezvoltare

```text
custom_components/deseuri_cluj/
├── __init__.py       pornire / oprire
├── api.py            clientul pentru site și citirea HTML
├── schedule.py       interpretarea zilelor și turelor, generarea datelor (fără importuri HA)
├── coordinator.py    verificarea periodică, alegerea variantei, detectarea schimbărilor
├── changes.py        compară două programe și descrie diferența
├── calendar.py       cele patru entități calendar
├── event.py          entitatea de tip eveniment pentru schimbarea programului
├── entity.py         baza comună a entităților: dispozitiv, disponibilitate
├── diagnostics.py    descărcarea diagnosticului
├── config_flow.py    căutarea străzii și alegerea variantei
├── const.py
├── brand/            pictograma și logo-ul (afișate de HA 2026.3+)
├── strings.json
└── translations/     en, ro, hu
tests/                teste pytest, acoperire 100% a liniilor și ramurilor (test_privacy.py verifică secțiunea Confidențialitate)
scripts/make_icon.py  redesenează pictogramele
```

Rularea testelor (Python 3.13):

```sh
uv venv -p 3.13 .venv
uv pip install -r requirements_test.txt
.venv/bin/pytest --cov=custom_components.deseuri_cluj --cov-branch --cov-report=term-missing
```

Testele folosesc o copie simulată a site-ului care se comportă ca cel real. Pentru a verifica și pe site-ul real (asta face CI-ul săptămânal):

```sh
DESEURI_LIVE=1 .venv/bin/pytest tests/test_live.py
```

`tests/fixtures/site_values.json` conține toate formatele de zile și ture folosite de site la momentul scrierii integrării. Pentru fiecare există un test că este citit corect.

GitHub Actions rulează testele, [validarea HACS](https://github.com/hacs/action) și [hassfest](https://developers.home-assistant.io/blog/2020/04/16/hassfest/) la fiecare push.

Contribuțiile sunt binevenite. Te rog adaugă un test la orice modificare.

## Licență

[MIT](LICENSE) © 2026 Lucian Victor Tepes

Acest proiect nu este afiliat, aprobat sau asociat în vreun fel cu Primăria Cluj-Napoca. Datele despre program aparțin celui care le publică; această integrare doar le afișează.
