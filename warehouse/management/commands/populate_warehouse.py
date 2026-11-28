# Populating the warehouse location table.

# Libraries needed
from django.core.management.base import BaseCommand
from warehouse.models import WarehouseLocation

# Command class
class Command(BaseCommand):
	help = "Populates the warehouse_location table."

	def handle(self, *args, **kwargs):
		self.stdout.write('Populating the warehouse locations...')
		columns = ['A', 'B', 'C', 'D', 'E']
		created_cnt = 0
		for row in range(1, 6):
			for col_index, col in enumerate(columns, start=1):
				code = f'{col}{row}'
				location_type = 'TRANSFER' if code == 'A1' else 'STORAGE'
				
				location, created = WarehouseLocation.objects.get_or_create(
					code=code,
					defaults={
						'row': row,
						'column': col_index,
						'location_type': location_type
					}
				)

				if created:
					created_cnt += 1
					self.stdout.write(f"Created: {code}")

		self.stdout.write(self.style.SUCCESS(f"Successfully created {created_cnt} new location!"))