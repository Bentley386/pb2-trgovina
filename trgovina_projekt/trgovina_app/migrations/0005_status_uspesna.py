from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Preimenovanje prikaza statusa "Aktivna" -> "Uspešna", da se beseda "aktiven"
    uporablja samo se pri oglasu. V bazi ostaneta shranjeni crki "A" in "P",
    spremeni se samo besedilo, ki ga vidi uporabnik.
    """

    dependencies = [
        ("trgovina_app", "0004_transakcija_nelastnik_status"),
    ]

    operations = [
        migrations.AlterField(
            model_name="transakcija",
            name="status",
            field=models.CharField(
                choices=[("A", "Uspešna"), ("P", "Preklicana")],
                default="A",
                max_length=1,
                verbose_name="Status transakcije",
            ),
        ),
    ]
