from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """
    Uskladitev modela Transakcija z bazo:
    - polje "kupec" se preimenuje v "nelastnik" (ime "kupec" je bilo dvoumno,
      saj je pri oglasu tipa "Kupim" kupec ravno lastnik oglasa),
    - doda se polje "status" (Aktivna / Preklicana),
    - enolicnost transakcije velja odslej samo za aktivne transakcije,
      da je oglas po preklicu lahko spet predmet nove transakcije.
    """

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("trgovina_app", "0003_cena_ni_negativna"),
    ]

    operations = [
        # RenameField ohrani obstojece podatke (ALTER TABLE ... RENAME COLUMN).
        migrations.RenameField(
            model_name="transakcija",
            old_name="kupec",
            new_name="nelastnik",
        ),
        migrations.AlterField(
            model_name="transakcija",
            name="nelastnik",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="nakupi",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Nelastnik",
            ),
        ),
        migrations.AddField(
            model_name="transakcija",
            name="status",
            field=models.CharField(
                choices=[("A", "Aktivna"), ("P", "Preklicana")],
                default="A",
                max_length=1,
                verbose_name="Status transakcije",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="transakcija",
            name="enolicnost_transakcije_oglasa",
        ),
        migrations.AddConstraint(
            model_name="transakcija",
            constraint=models.UniqueConstraint(
                condition=models.Q(("status", "A")),
                fields=("oglas",),
                name="enolicnost_aktivne_transakcije_oglasa",
            ),
        ),
    ]
