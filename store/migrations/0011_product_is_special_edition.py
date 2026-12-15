from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0010_product_is_new_arrival'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='is_special_edition',
            field=models.BooleanField(default=False),
        ),
    ]
