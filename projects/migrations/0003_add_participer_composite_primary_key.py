from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0002_remove_participer_unique_participation_etudiant_equipe_and_more'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE participer
                ADD CONSTRAINT participer_pkey
                PRIMARY KEY (id_etudiant, id_equipe);
            """,
            reverse_sql="""
                ALTER TABLE participer
                DROP CONSTRAINT participer_pkey;
            """
        ),
    ]