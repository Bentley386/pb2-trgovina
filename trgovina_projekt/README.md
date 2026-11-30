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
- **Transakcija**: zabeleži sklenjen posel za oglas – `nelastnik` (stranka, torej tisti,
  ki se je na oglas odzval), cena, datum in `status` (Uspešna / Preklicana)

### Omejitve v bazi

- cena oglasa in cena transakcije ne moreta biti negativni (`CheckConstraint`),
  poleg tega isto preverja še `MinValueValidator` v modelu
- en oglas ima lahko največ **eno uspešno** transakcijo (`UniqueConstraint` s pogojem
  `status="A"`); po preklicu je oglas spet na voljo

### Opomba o poimenovanju

Beseda "kupec" bi bila zavajajoča, saj je pri oglasu tipa "Kupim" kupec ravno **lastnik**
oglasa. Zato sta v transakciji udeleženca `oglas.lastnik` in `nelastnik` (stranka).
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
python manage.py napolni_bazo            # 40 oglasov
python manage.py napolni_bazo --stevilo 100
```

Pozor: ta ukaz izbriše obstoječe oglase in kategorije preden ustvari nove.

## Funkcionalnosti

- pregled najnovejših oglasov
- iskanje oglasov po naslovu, tipu (Kupim/Prodajam) in kategorijah; vsi trije pogoji so
  neobvezni in se lahko poljubno kombinirajo, izbere se lahko več kategorij hkrati
- dodajanje oglasa in urejanje **lastnih** oglasov (vsak prijavljen uporabnik);
  kategorije se izbirajo s kljukicami, vsaj ena je obvezna
- ročna označitev oglasa kot prodanega (pri urejanju) ali preko sklenitve posla
- sklenitev posla ("Kupi" oz. "Prodaj", odvisno od tipa oglasa) in preklic transakcije
- označevanje oglasov kot priljubljenih ("Všeč mi je") in pregled seznama "Moji priljubljeni"
- pregled lastnih objavljenih oglasov ("Moji oglasi"), razvrščenih po statusu
- pregled vseh svojih transakcij ("Zgodovina transakcij"), z vidnim nasprotnim udeležencem
- registracija in prijava uporabnikov

## Nastavitve

Jezik je slovenski (`LANGUAGE_CODE = 'sl-si'`), časovni pas `Europe/Ljubljana`.
