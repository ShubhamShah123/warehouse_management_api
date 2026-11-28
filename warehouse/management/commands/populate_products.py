
# Populating the products table

from django.core.management.base import BaseCommand
from warehouse.models import Product


class Command(BaseCommand):
    help = 'Populates the products table.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Populating Products...')

        products = [
            {
                "product_name": "Laptop",
                "barcode": "BC100001",
                "unit_price": "55000.00"
            },
            {
                "product_name": "Wireless Mouse",
                "barcode": "BC100002",
                "unit_price": "800.00"
            },
            {
                "product_name": "Keyboard",
                "barcode": "BC100003",
                "unit_price": "1500.00"
            },
            {
                "product_name": "Monitor",
                "barcode": "BC100004",
                "unit_price": "12000.00"
            },
            {
                "product_name": "USB Cable",
                "barcode": "BC100005",
                "unit_price": "250.00"
            },
            {
                "product_name": "Headphones",
                "barcode": "BC100006",
                "unit_price": "2000.00"
            },
            {
                "product_name": "Webcam",
                "barcode": "BC100007",
                "unit_price": "3500.00"
            },
            {
                "product_name": "SSD",
                "barcode": "BC100008",
                "unit_price": "4500.00"
            },
            {
                "product_name": "RAM",
                "barcode": "BC100009",
                "unit_price": "3000.00"
            },
            {
                "product_name": "Printer",
                "barcode": "BC100010",
                "unit_price": "15000.00"
            }
        ]

        created_count = 0

        for product_data in products:
            product, created = Product.objects.update_or_create(
                barcode=product_data["barcode"],
                defaults={
                    "product_name": product_data["product_name"],
                    "unit_price": product_data["unit_price"]
                }
            )

            if created:
                created_count += 1

            self.stdout.write(
                f"{'Created' if created else 'Updated'}: "
                f"{product.product_name} | {product.barcode}"
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully created {created_count} new products. "
                f"Total products: {Product.objects.count()}"
            )
        )
