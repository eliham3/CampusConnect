from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0017_add_avoir_interet_composite_primary_key'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE maitriser
                ADD CONSTRAINT maitriser_pkey
                PRIMARY KEY (id_etudiant, id_competence);
            """,
            reverse_sql="""
                ALTER TABLE maitriser
                DROP CONSTRAINT maitriser_pkey;
            """
        ),
    ]