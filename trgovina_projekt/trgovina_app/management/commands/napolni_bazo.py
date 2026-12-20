import random
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from trgovina_app.models import Kategorija, Oglas, Transakcija

KATEGORIJE = [
    "Oblačila", "Obutev", "Elektronika", "Šport in rekreacija",
    "Pohištvo", "Knjige", "Igrače", "Glasbeni inštrumenti",
    "Vrt in orodje", "Avtomobilski deli", "Lepota in nega", "Otroška oprema",
]

# Vsak artikel ima kategorije, ki mu dejansko pripadajo. Prej so se dodeljevale
# naključno, zato je npr. kolo pristalo med knjigami in je iskanje po
# kategorijah izgledalo pokvarjeno, čeprav je delovalo pravilno.
ARTIKLI = {
    "Gorsko kolo": ["Šport in rekreacija"],
    "Cestno kolo": ["Šport in rekreacija"],
    "Smuči": ["Šport in rekreacija"],
    "Zimska jakna": ["Oblačila"],
    "Poletna srajca": ["Oblačila"],
    "Poletni sandali": ["Obutev"],
    "Pohodni čevlji": ["Obutev", "Šport in rekreacija"],
    "Prenosnik": ["Elektronika"],
    "Pametni telefon": ["Elektronika"],
    "Slušalke brezžične": ["Elektronika"],
    "Tablica": ["Elektronika"],
    "Trosed": ["Pohištvo"],
    "Jedilna miza": ["Pohištvo"],
    "Pisarniški stol": ["Pohištvo"],
    "Omara": ["Pohištvo"],
    "Roman - Zgodovinski": ["Knjige"],
    "Strokovna knjiga": ["Knjige"],
    "Kuharska knjiga": ["Knjige"],
    "Otroška slikanica": ["Knjige", "Otroška oprema"],
    "Lego kocke": ["Igrače"],
    "Namizna igra": ["Igrače"],
    "Plišasta igrača": ["Igrače"],
    "Kitara akustična": ["Glasbeni inštrumenti"],
    "Klaviatura": ["Glasbeni inštrumenti"],
    "Boben": ["Glasbeni inštrumenti"],
    "Kosilnica": ["Vrt in orodje"],
    "Vrtne škarje": ["Vrt in orodje"],
    "Lestev": ["Vrt in orodje"],
    "Avtomobilske gume": ["Avtomobilski deli"],
    "Strešni nosilec": ["Avtomobilski deli"],
    "Avtosedež za otroka": ["Avtomobilski deli", "Otroška oprema"],
    "Fen za lase": ["Lepota in nega"],
    "Parfum": ["Lepota in nega"],
    "Kozmetični set": ["Lepota in nega"],
    "Voziček za dojenčka": ["Otroška oprema"],
    "Otroška posteljica": ["Otroška oprema"],
    "Otroška oblačila set": ["Otroška oprema", "Oblačila"],
}

PRIDEVNIKI = ["skoraj nov", "rabljen", "kot nov", "malo rabljen", "top stanje", "za rezervne dele"]


class Command(BaseCommand):
    help = "Napolni bazo z demo kategorijami, uporabniki in oglasi za testiranje."

    def add_arguments(self, parser):
        parser.add_argument(
            "--stevilo", type=int, default=40,
            help="Koliko oglasov naj se ustvari (privzeto 40)."
        )
        parser.add_argument(
            "--uporabnik", type=str, default=None,
            help="Uporabniško ime obstoječega uporabnika, ki naj tudi dobi nekaj oglasov."
        )

    @transaction.atomic
    def handle(self, *args, **options):
        stevilo = options["stevilo"]

        self.stdout.write("Brisanje obstoječih oglasov in kategorij...")
        Oglas.objects.all().delete()
        Kategorija.objects.all().delete()

        self.stdout.write("Ustvarjanje kategorij...")
        kategorije = {naziv: Kategorija.objects.create(naziv=naziv) for naziv in KATEGORIJE}

        self.stdout.write("Ustvarjanje demo uporabnikov (geslo: geslo1234)...")
        uporabniki = []
        for ime in ["ana", "bor", "cene", "dora"]:
            uporabnik, ustvarjen = User.objects.get_or_create(username=ime)
            if ustvarjen:
                uporabnik.set_password("geslo1234")
                uporabnik.save()
            uporabniki.append(uporabnik)

        # Po želji dobi nekaj oglasov tudi obstoječi (tvoj) uporabnik.
        moj = None
        if options["uporabnik"]:
            moj = User.objects.filter(username=options["uporabnik"]).first()
            if moj is None:
                self.stdout.write(self.style.WARNING(
                    f"Uporabnika \"{options['uporabnik']}\" ni, nadaljujem brez njega."
                ))
            else:
                uporabniki.append(moj)

        # Vsaka kombinacija artikla in pridevnika se pojavi največ enkrat,
        # da v seznamu ni dveh oglasov z enakim naslovom.
        kombinacije = [(a, p) for a in ARTIKLI for p in PRIDEVNIKI]
        stevilo = min(stevilo, len(kombinacije))
        izbrane = random.sample(kombinacije, k=stevilo)

        self.stdout.write(f"Ustvarjanje {stevilo} oglasov...")
        oglasi = []
        for artikel, pridevnik in izbrane:
            tip = random.choice(["K", "P"])
            lastnik = random.choice(uporabniki)
            oglas = Oglas.objects.create(
                naslov=f"{artikel} ({pridevnik})",
                opis=(f"{'Kupim' if tip == 'K' else 'Prodajam'}: {artikel}, "
                      f"stanje: {pridevnik}. Možen dogovor za ceno."),
                lastnik=lastnik,
                cena=Decimal(random.randrange(500, 50000)) / 100,
                tip=tip,
            )
            oglas.kategorije.set(kategorije[naziv] for naziv in ARTIKLI[artikel])
            oglasi.append(oglas)

        # Nekaj oglasov dobi sklenjen posel, eden pa preklicanega,
        # da sta v zgodovini transakcij vidna oba statusa.
        vzorec = random.sample(oglasi, k=max(2, stevilo // 8))
        prodani, preklicani = vzorec[:-1], vzorec[-1:]

        for oglas in prodani:
            stranke = [u for u in uporabniki if u != oglas.lastnik]
            Transakcija.objects.create(oglas=oglas, stranka=random.choice(stranke), cena=oglas.cena)
            oglas.aktiven = False
            oglas.save()

        for oglas in preklicani:
            stranke = [u for u in uporabniki if u != oglas.lastnik]
            Transakcija.objects.create(
                oglas=oglas, stranka=random.choice(stranke),
                cena=oglas.cena, status="P",
            )
            # Oglas ostane aktiven: posel je bil preklican.

        self.stdout.write(self.style.SUCCESS(
            f"Gotovo: {len(kategorije)} kategorij, {len(uporabniki)} uporabnikov, {stevilo} oglasov "
            f"({len(prodani)} s sklenjenim poslom, {len(preklicani)} s preklicano transakcijo)."
        ))
