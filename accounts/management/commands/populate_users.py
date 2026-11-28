# Populating users
from django.core.management.base import BaseCommand
from accounts.models import User

class Command(BaseCommand):
	help = 'Creating the demo users for each role'

	def handle(self, *args, **kwargs):
		self.stdout.write('Populating the users...')
		users = [
			{
				'username': 'EVAL_ADMIN_USERNAME',
				'password': 'EVAL_ADMIN_PASSWORD',
				'first_name': 'Admin_Fname',
				'last_name': 'Admin_Lname',
				'role': 'ADMIN',
				'is_active': True
			},
			{
				'username': 'EVAL_AUDITOR_USERNAME',
				'password': 'EVAL_AUDITOR_PASSWORD',
				'first_name': 'Auditor_Fname',
				'last_name': 'Auditor_Lname',
				'role': 'AUDITOR',
				'is_active': True
			},
			{
				'username': 'EVAL_TECHNICIAN_USERNAME',
				'password': 'EVAL_TECHNICIAN_PASSWORD',
				'first_name': 'Technician_Fname',
				'last_name': 'Technician_Lname',
				'role': 'TECHNICIAN',
				'is_active': True
			}
		]

		created_cnt = 0
		for user_data in users:
			username, password = user_data['username'], user_data['password']
			if not User.objects.filter(username=username).exists():
				User.objects.create_user(
					username=username,
					password=password,
					first_name=user_data['first_name'],
					last_name=user_data['last_name'],
					role=user_data['role'],
					is_active=user_data['is_active']
				)
				created_cnt += 1
				self.stdout.write(f"Created User: {username}")
			else:
				self.stdout.write(f"User already exists: {username}")

		self.stdout.write(self.style.SUCCESS(f'Created {created_cnt} users.'))