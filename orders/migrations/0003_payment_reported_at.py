# SS_PAYMENT_REPORT_V1
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('orders', '0002_payment_delivery')]

    operations = [
        migrations.AddField(
            model_name='order',
            name='payment_reported_at',
            field=models.DateTimeField(
                blank=True, null=True,
                verbose_name='Khách báo đã chuyển tiền lúc',
            ),
        ),
    ]
