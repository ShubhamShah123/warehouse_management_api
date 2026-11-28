# Populating the Shuttles table.

# Libraries needed
from django.core.management.base import BaseCommand
from warehouse.models import Shuttle

# Command class
class Command(BaseCommand):
	help = "Populates the shuttles table."

	def handle(self, *args, **kwargs):
		self.stdout.write('Populating the Shuttles')
		shuttle, created = Shuttle.objects.get_or_create(
			shuttle_number = 'SH_001',
			defaults={
				'status': 'IDLE',
				'battery_percentage': 100
			}
		)

		self.stdout.write('Created shuttle: SH_001' if created else 'Shuttle SH_001 already exists')
		self.stdout.write(self.style.SUCCESS('Populating Shuttle Done!'))
		