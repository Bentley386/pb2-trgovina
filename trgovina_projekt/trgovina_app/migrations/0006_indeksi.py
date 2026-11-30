from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Indeksi na stolpcih, po katerih se oglasi najpogosteje filtrirajo in urejajo
    (aktivnost + datum objave, tip oglasa). Podatki se ne spremenijo, spremeni se
    le nacin, kako baza do njih pride.
    """

    dependencies = [
        ("trgovina_app", "0005_status_uspesna"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="oglas",
            index=models.Index(
                fields=["aktiven", "-datum_cas"],
                name="oglas_aktiven_datum_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="oglas",
            index=models.Index(fields=["tip"], name="oglas_tip_idx"),
        ),
    ]
