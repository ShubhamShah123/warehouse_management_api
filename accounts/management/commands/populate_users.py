# Populating users
import os

from django.core.management.base import BaseCommand, CommandError
from accounts.models import User

class Command(BaseCommand):
	help = 'Creating the demo users for each role'

	def handle(self, *args, **kwargs):
		self.stdout.write('Populating the users...')
		users = [
			{
				'username': os.getenv("EVAL_ADMIN_USERNAME"),
				'password': os.getenv('EVAL_ADMIN_PASSWORD'),
				'first_name': 'Admin_Fname',
				'last_name': 'Admin_Lname',
				'role': 'ADMIN',
				'is_active': True
			},
			{
				'username': os.getenv('EVAL_AUDITOR_USERNAME'),
				'password': os.getenv('EVAL_AUDITOR_PASSWORD'),
				'first_name': 'Auditor_Fname',
				'last_name': 'Auditor_Lname',
				'role': 'AUDITOR',
				'is_active': True
			},
			{
				'password': os.getenv('EVAL_TECHNICIAN_PASSWORD'),
				'username': os.getenv('EVAL_TECHNICIAN_USERNAME'),
				'first_name': 'Technician_Fname',
				'last_name': 'Technician_Lname',
				'role': 'TECHNICIAN',
				'is_active': True
			}
		]

		# Validating before the updating the database:
		for user_data in users:
			if not user_data['username'] or not user_data['password']:
				raise CommandError('Missing required EVAL username or password env variable.')

		created_cnt = 0
		updated_cnt = 0

		for user_data in users:
			username, password = user_data['username'], user_data['password']
			user, created = User.objects.get_or_create(
				username=username,
				defaults={
					"first_name": user_data["first_name"],
                    "last_name": user_data["last_name"],
                    "role": user_data["role"],
                    "is_active": user_data["is_active"],
				}
			)
			if created:
				created_cnt += 1
				self.stdout.write(f"Created user: {username}")
			else:
				updated_cnt += 1
				self.stdout.write(f"Updated user: {username}")

			user.first_name = user_data["first_name"]
			user.last_name = user_data["last_name"]
			user.role = user_data["role"]
			user.is_active = user_data["is_active"]
			user.set_password(password)
			user.save()

		self.stdout.write(self.style.SUCCESS(f'Created {created_cnt} users | Updated {updated_cnt} users'))