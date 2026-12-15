from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0007_order_customer_timezone'),
    ]

    operations = [
        migrations.AlterField(
            model_name='customeraddress',
            name='phone',
            field=models.CharField(max_length=20),
        ),
        migrations.AlterField(
            model_name='order',
            name='phone',
            field=models.CharField(max_length=20),
        ),
    ]
