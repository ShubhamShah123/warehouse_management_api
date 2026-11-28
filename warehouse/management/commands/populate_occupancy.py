# Populating the Occupancy table.

# Libraries needed
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from warehouse.models import OccupancyHistory

# Command class
class Command(BaseCommand):
	help = "Populates the 90 days of sample occupancy table."

	def handle(self, *args, **kwargs):
		self.stdout.write('Populating the occupancy history...')
		today = timezone.localdate()
		generator = random.Random(42)
		created_cnt = 0

		for days_ago in range(89, -1, -1):
			history_date = today - timedelta(days=days_ago)
			occupied_count = generator.randint(5, 20)
			free_count = 24 - occupied_count

			record, created = OccupancyHistory.objects.get_or_create(
				history_date=history_date,
				defaults={
					'occupied_count': occupied_count,
					'free_count': free_count,
					'source': 'SAMPLE'
				}
			)

			if created: created_cnt += 1

		self.stdout.write(self.style.SUCCESS(f'Succfully created {created_cnt} history records!'))
		