from django.core.validators import MinValueValidator
from django.db import models
from django.contrib.auth.models import User


class Kategorija(models.Model):
    naziv = models.CharField(max_length=50, unique=True, verbose_name="Naziv kategorije")

    def __str__(self):
        return self.naziv

    class Meta:
        ordering = ["naziv"]
        verbose_name_plural = "Kategorije"


class Oglas(models.Model):

    TIPI_OGLASOV = {
        "K" : "Kupim",
        "P" : "Prodajam"
    }

    naslov = models.CharField(max_length=200, verbose_name="Naslov oglasa", help_text="Do 200 znakov")
    opis = models.CharField(max_length=5000, blank=True, default="", verbose_name="Opis oglasa", help_text="Do 5000 znakov")
    lastnik = models.ForeignKey(User, on_delete=models.CASCADE, related_name="oglasi", verbose_name="Lastnik oglasa")
    datum_cas = models.DateTimeField(auto_now_add=True, verbose_name="Datum in čas objave oglasa")
    cena = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0, message="Cena ne sme biti negativna!")], verbose_name="Cena", help_text="Cena izdelka v EUR (ne more biti negativna)")
    ogledi = models.IntegerField(default=0, verbose_name="Število ogledov oglasa")
    tip = models.CharField(max_length=20, choices=TIPI_OGLASOV.items(), verbose_name="Tip oglasa")
    aktiven = models.BooleanField(default=True, verbose_name="Ali je oglas še aktiven (ni prodan/kupljen)")
    kategorije = models.ManyToManyField(Kategorija, verbose_name="Kategorije, v katere spada oglas")
    priljubljen_pri = models.ManyToManyField(User, related_name="priljubljeni_oglasi", blank=True, verbose_name="Uporabniki, ki jim je oglas všeč")

    def ima_sklenjen_posel(self):
        """Ali ima oglas uspešno (nepreklicano) transakcijo."""
        return self.transakcije.filter(status="A").exists()

    def besedilo_gumba(self):
        """Napis na gumbu za sklenitev posla: pri oglasu "Kupim" uporabnik prodaja."""
        return "Prodaj" if self.tip == "K" else "Kupi"

    def glagol(self):
        """Isti glagol v nedolocniku - za sporocila uporabniku."""
        return "prodati" if self.tip == "K" else "kupiti"

    def zakljucek(self):
        """Oznaka za zakljucen (neaktiven) oglas."""
        return "Kupljeno" if self.tip == "K" else "Prodano"

    def __str__(self):
        return f"{self.get_tip_display()}: {self.naslov}"

    class Meta:
        ordering = ["-datum_cas"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(cena__gte=0),
                name="cena_oglasa_ni_negativna"
            )
        ]
        # Indeksi na stolpcih, po katerih najpogosteje filtriramo in urejamo.
        # Brez njih mora baza pri vsakem iskanju pregledati celotno tabelo.
        indexes = [
            models.Index(fields=["aktiven", "-datum_cas"], name="oglas_aktiven_datum_idx"),
            models.Index(fields=["tip"], name="oglas_tip_idx"),
        ]
        verbose_name_plural = "Oglasi"


class Transakcija(models.Model):

    STATUS = {
        "A" : "Uspešna",
        "P" : "Preklicana"
    }

    oglas = models.ForeignKey(Oglas, on_delete=models.CASCADE, related_name="transakcije", verbose_name="Oglas")
    nelastnik = models.ForeignKey(User, on_delete=models.CASCADE, related_name="nakupi", verbose_name="Nelastnik")
    cena = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name="Dogovorjena cena")
    datum_cas = models.DateTimeField(auto_now_add=True, verbose_name="Datum in čas transakcije")
    status = models.CharField(max_length=1, choices=STATUS.items(), default="A", verbose_name="Status transakcije")

    def __str__(self):
        return f"Transakcija za \"{self.oglas.naslov}\" med {self.oglas.lastnik} in {self.nelastnik} "

    class Meta:
        ordering = ["-datum_cas"]
        constraints = [
            models.UniqueConstraint(
                fields=["oglas"],
                condition=models.Q(status="A"),
                name="enolicnost_aktivne_transakcije_oglasa"
            ),
            models.CheckConstraint(
                check=models.Q(cena__gte=0),
                name="cena_transakcije_ni_negativna"
            )
        ]
        verbose_name_plural = "Transakcije"

