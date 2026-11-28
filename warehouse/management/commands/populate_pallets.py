
# Populating the pallets table
# Seeding 24 sample pallets:
# 10 loaded pallets + 14 empty pallets

from django.core.management.base import BaseCommand
from django.db import transaction
from warehouse.models import Pallet, Product, WarehouseLocation

import random


class Command(BaseCommand):
    help = 'Populates the pallets table.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Populating Pallets...')

        generator = random.Random(42)

        # 10 loaded pallets
        loaded_pallets = [
            {"pallet_number": "PL_001", "barcode": "BC100001", "quantity": 20},
            {"pallet_number": "PL_002", "barcode": "BC100002", "quantity": 50},
            {"pallet_number": "PL_003", "barcode": "BC100003", "quantity": 35},
            {"pallet_number": "PL_004", "barcode": "BC100004", "quantity": 15},
            {"pallet_number": "PL_005", "barcode": "BC100005", "quantity": 45},
            {"pallet_number": "PL_006", "barcode": "BC100006", "quantity": 25},
            {"pallet_number": "PL_007", "barcode": "BC100007", "quantity": 18},
            {"pallet_number": "PL_008", "barcode": "BC100008", "quantity": 40},
            {"pallet_number": "PL_009", "barcode": "BC100009", "quantity": 30},
            {"pallet_number": "PL_010", "barcode": "BC100010", "quantity": 12},
        ]

        # 14 empty pallets
        empty_pallets = [
            f"PL_{i:03d}" for i in range(11, 25)
        ]

        # Get all 24 storage locations
        storage_locations = list(
            WarehouseLocation.objects.filter(location_type='STORAGE')
        )

        if len(storage_locations) != 24:
            self.stdout.write(
                self.style.ERROR(
                    f"Expected 24 storage locations, found {len(storage_locations)}."
                )
            )
            return

        # Retrieve the products using their unique barcodes
        products = {
            product.barcode: product
            for product in Product.objects.all()
        }

        missing_products = [
            item["barcode"]
            for item in loaded_pallets
            if item["barcode"] not in products
        ]

        if missing_products:
            self.stdout.write(
                self.style.ERROR(
                    f"Missing products with barcodes: {missing_products}"
                )
            )
            return

        generator.shuffle(storage_locations)

        # Create all pallets inside one database transaction
        with transaction.atomic():

            # Delete existing pallet records
            deleted_count, _ = Pallet.objects.all().delete()

            self.stdout.write(
                f"Deleted {deleted_count} existing pallet records."
            )

            # Create 10 loaded pallets
            for i, pallet_data in enumerate(loaded_pallets):
                location = storage_locations[i]
                product = products[pallet_data["barcode"]]

                pallet = Pallet.objects.create(
                    pallet_number=pallet_data["pallet_number"],
                    product=product,
                    quantity=pallet_data["quantity"],
                    current_location=location
                )

                self.stdout.write(
                    f"Created {pallet.pallet_number} | "
                    f"{product.product_name} | "
                    f"Quantity: {pallet.quantity} | "
                    f"Location: {location.code}"
                )

            # Create 14 empty pallets
            for pallet_number in empty_pallets:
                pallet = Pallet.objects.create(
                    pallet_number=pallet_number,
                    product=None,
                    quantity=0,
                    current_location=None
                )

                self.stdout.write(
                    f"Created {pallet.pallet_number} | Empty | No location"
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully created {Pallet.objects.count()} pallets."
            )
        )
