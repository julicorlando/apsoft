from django.db import migrations


def criar(apps, schema_editor):
    apps.get_model("convites", "Convite").objects.get_or_create(slug="oliver", defaults={"nome": "Chá de Fraldas do Oliver"})


class Migration(migrations.Migration):
    dependencies = [("convites", "0001_initial")]
    operations = [migrations.RunPython(criar, migrations.RunPython.noop)]
