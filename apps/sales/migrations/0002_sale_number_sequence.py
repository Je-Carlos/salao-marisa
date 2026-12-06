from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("sales", "0001_initial")]
    operations = [
        migrations.RunSQL(
            "CREATE SEQUENCE sale_number_sequence START WITH 1",
            "DROP SEQUENCE sale_number_sequence",
        )
    ]
