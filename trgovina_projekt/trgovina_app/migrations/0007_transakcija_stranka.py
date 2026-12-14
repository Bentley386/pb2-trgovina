from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """
    Preimenovanje polja "nelastnik" v "stranka": beseda "stranka" se uporablja
    ze na sami strani, udelezenca posla sta torej "lastnik" in "stranka".
    Hkrati se povezava z uporabnika nanje imenuje "transakcije" namesto "nakupi",
    saj je lahko stranka tudi prodajalec (pri oglasu tipa "Kupim").

    RenameField ohrani obstojece podatke (ALTER TABLE ... RENAME COLUMN).
    """

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("trgovina_app", "0006_indeksi"),
    ]

    operations = [
        migrations.RenameField(
            model_name="transakcija",
            old_name="nelastnik",
            new_name="stranka",
        ),
        migrations.AlterField(
            model_name="transakcija",
            name="stranka",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="transakcije",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Stranka",
            ),
        ),
    ]
