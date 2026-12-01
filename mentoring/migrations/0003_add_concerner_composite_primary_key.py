from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('mentoring', '0002_remove_concerner_unique_demande_competence_and_more'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                ALTER TABLE concerner
                ADD CONSTRAINT concerner_pkey
                PRIMARY KEY (id_demande_accompagnement, id_competence);
            """,
            reverse_sql="""
                ALTER TABLE concerner
                DROP CONSTRAINT concerner_pkey;
            """
        ),
    ]