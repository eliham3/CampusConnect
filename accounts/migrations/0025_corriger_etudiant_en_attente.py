
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0024_demandesuppressioncompte_alter_centreinteret_options_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="demandeinscription",
            name="etudiant_en_attente",
            field=models.OneToOneField(
                to="accounts.etudiant",
                on_delete=django.db.models.deletion.SET_NULL,
                null=True,
                blank=True,
                related_name="+",
                editable=False,
            ),
        ),
    ]
