from django.db import migrations


def create_forex_category(apps, schema_editor):
    InstrumentCategory = apps.get_model("instruments", "InstrumentCategory")
    InstrumentCategory.objects.using(schema_editor.connection.alias).get_or_create(
        slug="forex",
        defaults={"name": "Forex", "requires_currency_pair": True},
    )


class Migration(migrations.Migration):
    dependencies = [("instruments", "0001_initial")]
    operations = [migrations.RunPython(create_forex_category, migrations.RunPython.noop)]
