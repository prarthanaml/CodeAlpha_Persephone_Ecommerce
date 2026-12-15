from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0006_notification'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='customer_timezone',
            field=models.CharField(default='UTC', max_length=64),
        ),
    ]
