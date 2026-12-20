# Trgovina (oglasnik)

Django aplikacija za oglasnik (kupim/prodajam), narejena pri predmetu Podatkovne baze 2.

## Struktura

- `trgovina/` – nastavitve projekta (settings, urls)
- `trgovina_app/` – glavna aplikacija
  - `models.py` – `Kategorija`, `Oglas`, `Transakcija`
  - `views.py`, `urls.py` – pogledi in poti
  - `forms.py` – obrazec za dodajanje/urejanje oglasa
  - `templates/` – HTML predloge (Bulma CSS)
  - `admin.py` – registracija modelov v skrbniškem vmesniku

## Podatkovni model

- **Kategorija**: naziv (npr. "Šport", "Elektronika")
- **Oglas**: naslov, opis, cena, tip (Kupim/Prodajam), lastnik, kategorije, ali je še
  aktiven, uporabniki, ki jim je oglas všeč
- **Transakcija**: zabeleži sklenjen posel za oglas – `stranka` (tisti, ki se je na
  oglas odzval), cena, datum in `status` (Uspešna / Preklicana)

![Shema podatkovnega modela](model.svg)

Djangov `User` je narisan s črtkano črto, ker ga nismo pisali sami – pride z Djangom.

### Tabele v bazi

Modeli so trije, tabel pa je pet: vsaka povezava več na več potrebuje svojo **vmesno
tabelo**, ki jo Django ustvari sam in je v `models.py` ni videti.

| Tabela | Od kod | Kaj hrani |
|---|---|---|
| `trgovina_app_kategorija` | model `Kategorija` | naziv kategorije |
| `trgovina_app_oglas` | model `Oglas` | naslov, opis, cena, tip, datum, ogledi, aktiven, lastnik |
| `trgovina_app_transakcija` | model `Transakcija` | oglas, stranka, cena, datum, status |
| `trgovina_app_oglas_kategorije` | vmesna tabela | pare oglas – kategorija |
| `trgovina_app_oglas_priljubljen_pri` | vmesna tabela | pare oglas – uporabnik |

Poleg teh so v bazi še Djangove tabele (`auth_user`, `auth_permission`,
`django_migrations` …), ki jih nismo pisali sami.

### Povezave med tabelami

| Povezava | Vrsta | Kako je izvedena |
|---|---|---|
| uporabnik – oglas | 1 : N | `ForeignKey` v `Oglas.lastnik`; en uporabnik ima več oglasov |
| oglas – kategorija | M : N | `ManyToManyField`, prek vmesne tabele |
| oglas – uporabnik (všečki) | M : N | `ManyToManyField` `priljubljen_pri`, prek vmesne tabele |
| oglas – transakcija | 1 : N, a največ ena uspešna | `ForeignKey` + pogojni `UniqueConstraint` |
| uporabnik – transakcija | 1 : N | `ForeignKey` v `Transakcija.stranka` |

### Omejitve v bazi

- cena oglasa in cena transakcije ne moreta biti negativni (`CheckConstraint`),
  poleg tega isto preverja še `MinValueValidator` v modelu
- en oglas ima lahko največ **eno uspešno** transakcijo (`UniqueConstraint` s pogojem
  `status="A"`); po preklicu je oglas spet na voljo
- indeksa na `(aktiven, datum_cas)` in `tip`, ker se po teh stolpcih najpogosteje
  filtrira in ureja

### Ali je oglas še na voljo

Polje `Oglas.aktiven` in obstoj uspešne transakcije v resnici povesta isto, torej gre za
podvojen podatek. Ta podvojitev ostaja, odpravljena pa je možnost, da bi postala
neskladna: `aktiven` spreminjata izključno sklenitev in preklic posla, lastnik ga ne
more nastavljati ročno (polja ni v obrazcu), oglasa s sklenjenim poslom pa sploh ni
mogoče urejati. Oglas brez kupca lastnik umakne tako, da ga izbriše.

Čistejša rešitev bi bila polje `aktiven` odstraniti in stanje računati iz transakcij;
ohranjeno je zato, ker ga je mogoče prebrati brez dodatne poizvedbe, kar seznami
oglasov pogosto potrebujejo.

### Opomba o poimenovanju

Beseda "kupec" bi bila zavajajoča, saj je pri oglasu tipa "Kupim" kupec ravno **lastnik**
oglasa. Zato sta udeleženca posla `oglas.lastnik` in `stranka`. Iz istega razloga se
pogled imenuje `oglas_skleni_posel` in ne `oglas_kupi`.
Iz istega razloga ima model `Oglas` metode `besedilo_gumba()`, `glagol()` in
`zakljucek()`, ki glede na tip oglasa vrnejo "Kupi"/"Prodaj" oz. "Prodano"/"Kupljeno".

## Zagon projekta

```bash
cd trgovina_projekt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Stran je nato na voljo na `http://127.0.0.1:8000/`, skrbniški vmesnik pa na
`http://127.0.0.1:8000/admin/`.

**Pomembno:** preden lahko dodajaš oglase, moraš v adminu ustvariti vsaj eno Kategorijo
(vsak oglas mora imeti vsaj eno kategorijo).

### Testni podatki

Za hitro polnjenje baze z demo kategorijami, uporabniki in oglasi (za testiranje):

```bash
python manage.py napolni_bazo                         # 40 oglasov
python manage.py napolni_bazo --stevilo 100
python manage.py napolni_bazo --uporabnik verkaberka  # nekaj oglasov dobi tudi ta uporabnik
```

Kategorije se dodelijo glede na artikel (kolo gre med šport, knjiga med knjige), zato so
testni podatki smiselni tudi pri iskanju po kategorijah. Ustvari se tudi ena preklicana
transakcija, da sta vidna oba statusa.

Pozor: ta ukaz izbriše obstoječe oglase in kategorije preden ustvari nove. Uporabniki
ostanejo; demo uporabniki `ana`, `bor`, `cene`, `dora` imajo geslo `geslo1234`.

## Funkcionalnosti

- pregled najnovejših oglasov
- iskanje oglasov po naslovu, tipu (Kupim/Prodajam) in kategorijah; vsi trije pogoji so
  neobvezni in se lahko poljubno kombinirajo, izbere se lahko več kategorij hkrati;
  rezultati so razdeljeni na strani (`Paginator`)
- dodajanje oglasa in urejanje **lastnih** oglasov (vsak prijavljen uporabnik);
  kategorije se izbirajo s kljukicami, vsaj ena je obvezna
- brisanje lastnega oglasa; oglasa s **sklenjenim** poslom ni mogoče izbrisati
  (preklicane transakcije brisanja ne zadržujejo)
- sklenitev posla ("Kupi" oz. "Prodaj", odvisno od tipa oglasa) in preklic transakcije,
  ki ga lahko opravita oba udeleženca
- oglasa s sklenjenim poslom ni mogoče urejati; edina pot nazaj je preklic transakcije
- označevanje oglasov kot priljubljenih ("Všeč mi je") in pregled seznama "Moji priljubljeni"
- pregled lastnih objavljenih oglasov ("Moji oglasi"), razvrščenih po statusu
- štetje ogledov oglasa z izrazom `F()` (en sam stavek SQL, zato brez `transaction.atomic`);
  ogled se ne šteje, kadar oglas odpre lastnik ali skrbnik, da števec meri zanimanje kupcev
- pregled vseh svojih transakcij ("Zgodovina transakcij"), z vidnim nasprotnim udeležencem
- registracija in prijava uporabnikov

### Pravice skrbnika

Uporabljene so Djangove pravice, ki jih vsak model dobi samodejno (`add`, `change`,
`delete`, `view`). Navaden uporabnik jih nima, superuser pa vse:

- `view_transakcija` – v Zgodovini transakcij lahko preklopi med svojimi in
  transakcijami vseh uporabnikov
- `change_oglas` in `delete_oglas` – lahko ureja in briše tudi tuje oglase
- število ogledov oglasa je izpisano samo skrbniku (`user.is_staff` v predlogi)

Navaden uporabnik sme urejati in brisati samo svoje oglase, preklicati pa samo
transakcijo, v kateri je udeležen. Pravic za dodajanje oglasa namenoma **ni**: oglas
lahko objavi vsak registriran uporabnik, kar je bistvo oglasnika.

## Nastavitve

Jezik je slovenski (`LANGUAGE_CODE = 'sl-si'`), časovni pas `Europe/Ljubljana`.
