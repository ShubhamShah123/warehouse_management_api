# Populating the stock operations.
import random
from datetime import datetime, timedelta, time

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from warehouse.models import Pallet, Product, WarehouseLocation, StockOperation, OccupancyHistory

class Command(BaseCommand):
	help = 'Generating 90 days of stock operations...'

	def handle(self, *args, **kwargs):
		generator = random.Random(42)
		self.stdout.write('Generating the operations...')

		pallets = list(Pallet.objects.all().order_by('pallet_number'))
		products = list(Product.objects.all().order_by('id'))
		locations = list(WarehouseLocation.objects.filter(location_type='STORAGE').order_by('code'))
		technician = User.objects.get(username='EVAL_TECHNICIAN_USERNAME')

		if len(pallets) != 24:
			self.stdout.write(self.style.ERROR('Expected 24 pallets'))
			return

		if len(products) < 1:
			self.stdout.write(self.style.ERROR('No products'))
			return

		if len(locations) != 24:
			self.stdout.write(self.style.ERROR('Expected 24 storage locations'))
			return

		today = timezone.localdate()
		start_date = today - timedelta(days=89)

		dates = [start_date + timedelta(days=i) for i in range(90)]

		occupancy_targets = [8]
		current_count = 8

		for i in range(1,90):
			days_remaining = 89-i
			minimum = max(0, current_count - 3, 10 - (3 * days_remaining))
			maximum = min(24, current_count + 3, 10 + (3 * days_remaining))
			current_count = generator.randint(minimum, maximum)
			occupancy_targets.append(current_count)
		occupancy_targets[-1] = 10

		with transaction.atomic():
			StockOperation.objects.all().delete()
			OccupancyHistory.objects.all().delete()

			for pallet in pallets:
				pallet.product = None
				pallet.quantity = 0
				pallet.current_location = None

			Pallet.objects.bulk_update(pallets, ['product', 'quantity', 'current_location'])

			empty_pallets = pallets.copy()
			occupied_pallets = []

			total_loads = 0
			total_unloads = 0

			# Generating load and unload operations
			for i, history_date in enumerate(dates):
				target_cnt = occupancy_targets[i]
				current_count = len(occupied_pallets)
				difference = target_cnt - current_count
				event_count = abs(difference)

				# Operations during working hours
				for event_index in range(event_count):
					event_time = timezone.make_aware(
						datetime.combine(history_date, time(9, 0)) + timedelta(minutes=event_index*5),
						timezone.get_current_timezone()
					)

					if difference > 0:
						pallet = generator.choice(empty_pallets)
						product = generator.choice(products)
						free_location = [location for location in locations if not any(p.current_location_id == location.id for p in occupied_pallets)]

						location = generator.choice(free_location)
						quantity = generator.randint(1, pallet.capacity)

						operation = StockOperation.objects.create(
							pallet=pallet,
							operation_type='LOAD',
							location=location,
							product_name=product.product_name,
							barcode=product.barcode,
							quantity=quantity,
							performed_by=technician
						)

						StockOperation.objects.filter(pk=operation.pk).update(performed_at=event_time)
						pallet.product = product
						pallet.quantity = quantity
						pallet.current_location = location

						empty_pallets.remove(pallet)
						occupied_pallets.append(pallet)

						total_loads += 1
					else:
						pallet = generator.choice(occupied_pallets)
						product = pallet.product
						quantity = pallet.quantity
						location = pallet.current_location

						operation = StockOperation.objects.create(
							pallet=pallet,
							operation_type='UNLOAD',
							location=location,
							product_name=product.product_name,
							barcode=product.barcode,
							quantity=quantity,
							performed_by=technician
						)

						StockOperation.objects.filter(pk=operation.pk).update(performed_at=event_time)
						pallet.product = None
						pallet.quantity = 0
						pallet.current_location = None

						occupied_pallets.remove(pallet)
						empty_pallets.append(pallet)
						

						total_unloads += 1
				occupied_count = len(occupied_pallets)        
				free_count = 24 - occupied_count

				OccupancyHistory.objects.create(
					history_date=history_date,
					occupied_count=occupied_count,
					free_count=free_count,
					source='SAMPLE'
				)

				Pallet.objects.bulk_update(pallets, ['product', 'quantity', 'current_location'])
		
			if len(occupied_pallets) != 10:
				raise ValueError('Final occupied pallet count is not 10.')

			if len(empty_pallets) != 14:
				raise ValueError('Final empty pallet count is not 14.')
			
		self.stdout.write(self.style.SUCCESS('\nWarehouse history generated successfully!'))

		self.stdout.write(f'Total LOAD operations: {total_loads}')
		self.stdout.write(f'Total UNLOAD operations: {total_unloads}')

		self.stdout.write(f'Total stock operations: {StockOperation.objects.count()}')

		self.stdout.write(f'Total occupancy records: {OccupancyHistory.objects.count()}')

		self.stdout.write(f'Final loaded pallets: {Pallet.objects.filter(product__isnull=False).count()}')

		self.stdout.write(f'Final empty pallets: {Pallet.objects.filter(product__isnull=True).count()}')
		