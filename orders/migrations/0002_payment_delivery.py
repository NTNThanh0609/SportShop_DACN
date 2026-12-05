from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="payment_method",
            field=models.CharField(
                max_length=10,
                default="cod",
                choices=[
                    ("cod", "COD - Thanh to\u00e1n khi nh\u1eadn h\u00e0ng"),
                    ("bank", "Chuy\u1ec3n kho\u1ea3n ng\u00e2n h\u00e0ng"),
                    ("momo", "V\u00ed MoMo"),
                ],
                verbose_name="Ph\u01b0\u01a1ng th\u1ee9c thanh to\u00e1n",
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="payment_status",
            field=models.CharField(
                max_length=16,
                default="unpaid",
                choices=[
                    ("unpaid", "Ch\u01b0a thanh to\u00e1n"),
                    ("pending", "Ch\u1edd thanh to\u00e1n / x\u00e1c nh\u1eadn"),
                    ("paid", "\u0110\u00e3 thanh to\u00e1n"),
                    ("refund_due", "C\u1ea7n ho\u00e0n ti\u1ec1n"),
                ],
                verbose_name="Tr\u1ea1ng th\u00e1i thanh to\u00e1n",
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="estimated_delivery_from",
            field=models.DateField(
                null=True, blank=True, verbose_name="Giao d\u1ef1 ki\u1ebfn t\u1eeb ng\u00e0y"
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="estimated_delivery_to",
            field=models.DateField(
                null=True, blank=True, verbose_name="Giao d\u1ef1 ki\u1ebfn \u0111\u1ebfn ng\u00e0y"
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="payment_confirmed_at",
            field=models.DateTimeField(
                null=True, blank=True, verbose_name="X\u00e1c nh\u1eadn thanh to\u00e1n l\u00fac"
            ),
        ),
    ]
