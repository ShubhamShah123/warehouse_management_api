from datetime import date, datetime, timedelta

from django.utils import timezone
from django.shortcuts import render

from django.db import transaction, IntegrityError

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .models import WarehouseLocation, Pallet, Product, OccupancyHistory, StockOperation, Shuttle

# Create your views here.

# Helper function
def get_occupied_locations(selected_date):
	operations = StockOperation.objects.filter(performed_at__date__lte=selected_date).select_related('pallet', 'location').order_by('pallet_id', '-performed_at', '-id')
	latest_pallet_operation = {}
	for op in operations:
		if op.pallet_id not in latest_pallet_operation:
			latest_pallet_operation[op.pallet_id] = op

	occ_locations = {}

	for p_id, op in latest_pallet_operation.items():
		if op.operation_type == 'LOAD':
			if op.location.location_type == 'STORAGE':
				occ_locations[op.location_id] = {
					'id': p_id,
					'pallet_number': op.pallet.pallet_number,
					'product_name': op.product_name,
					'barcode': op.barcode,
					'quantity': op.quantity
				}
	return occ_locations

def update_occupancy_history():
	today = timezone.localdate()

	total_locations = WarehouseLocation.objects.filter(location_type='STORAGE').count()
	occupied_count = Pallet.objects.filter(current_location__location_type='STORAGE').count()
	OccupancyHistory.objects.update_or_create(
		history_date=today,
		defaults={
			"occupied_count": occupied_count,
			"free_count": total_locations - occupied_count,
			"source": "ACTUAL"
		}
	)

def reserve_shuttle():
	with transaction.atomic():
		shuttle = Shuttle.objects.select_for_update().filter(status='IDLE').order_by('id').first()
		if shuttle is None:
			return None

		shuttle.status = 'BUSY'
		shuttle.save(update_fields=['status', 'updated_at'])

		return shuttle

def release_shuttle(shuttle):
	if shuttle is not None:
		with transaction.atomic():
			shuttle = Shuttle.objects.select_for_update().get(id=shuttle.id)
			shuttle.status = 'IDLE'
			shuttle.save(update_fields=['status', 'updated_at'])

# Dashboard View
class DashboardView(APIView):
	"""
	First designed this for Auditor for read-only access
	Now making changes for Technician again for read-only access but he/she cannot send the 
	date to get past data only the current data he/she will get.
	"""
	permission_classes = [IsAuthenticated]

	def get(self, request):
		role = request.user.role

		# only admin and auditor and not technician
		if role not in ['ADMIN', 'AUDITOR', 'TECHNICIAN']:
			return Response({'error': 'No permission to access the dashboard.'}, status=status.HTTP_403_FORBIDDEN)

		# Read the date parameter
		today = timezone.localdate()
		query_date = request.query_params.get('date')

		if role == 'TECHNICIAN' and query_date:
			return Response({'error': 'Technicians are not authorized to view past data.'}, status=status.HTTP_403_FORBIDDEN)

		if role in ['ADMIN', 'AUDITOR'] and query_date:
			try:
				selected_date = date.fromisoformat(query_date)
			except ValueError:
				return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
		else:
			selected_date = today
		
		if selected_date > today:
			return Response({'error': 'Future dates not supported'}, status=status.HTTP_400_BAD_REQUEST)

		# Total Storage Locations
		total_locations = WarehouseLocation.objects.filter(location_type='STORAGE').count()

		if selected_date == today:
			# Occupied locations
			occupied = WarehouseLocation.objects.filter(location_type='STORAGE', pallet__isnull=False).distinct().count()
			free = total_locations - occupied
		else:
			history = OccupancyHistory.objects.filter(history_date=selected_date).first()
			if history is None:
				return Response({'error': f'No history for the date: {selected_date}'}, status=status.HTTP_404_NOT_FOUND)
			occupied = history.occupied_count
			free = history.free_count
		occupied_percentage = (round((occupied / total_locations) * 100, 2) if total_locations > 0 else 0)

		return Response({
			'date': selected_date,
			'total_storage_locations': total_locations,
			'occupied_locations': occupied,
			'free_locations': free,
			'occupied_percentage': occupied_percentage
		})

# History Data
class OccpancyHistoryView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		if request.user.role not in ['ADMIN', 'AUDITOR']:
			return Response({'error': 'No permission to access the dashboard.'}, status=status.HTTP_403_FORBIDDEN)

		try:
			days = int(request.query_params.get('days', 7))
			
		except ValueError:
			return Response({'error': 'Date must be a valid integer.'}, status=status.HTTP_400_BAD_REQUEST)

		if days < 1 or days > 90:
			return Response({'error': 'Days must be between 1 and 90'}, status=status.HTTP_400_BAD_REQUEST)

		query_date = request.query_params.get('query_date')

		if query_date:
			try:
				end_date = datetime.strptime(query_date, '%Y-%m-%d').date()
			except ValueError:
				return Response({'error': 'Date must be in YYYY-MM-DD format.'}, status=status.HTTP_400_BAD_REQUEST)
		else:
			end_date = timezone.localdate()

		start_date = end_date - timedelta(days=days-0)
			

		# Get the data
		history_data = OccupancyHistory.objects.filter(history_date__range=(start_date, end_date)).order_by('history_date')
		
		total_locations = WarehouseLocation.objects.filter(location_type='STORAGE').count()
		results = []
		for data in history_data:
			occupied_percentage = (round((data.occupied_count / total_locations) * 100, 2) if total_locations > 0 else 0)
			results.append({
				'date': data.history_date,
				'occupied_locations': data.occupied_count,
				'free_locations': data.free_count,
				'occupied_percentage': occupied_percentage
			})

		return Response({
			'requested_days': days,
			'start_date': start_date,
			'end_date': end_date,
			'total_locations': total_locations,
			'history_data': results
		})

# WarehouseLocationsView
class StorageLocationView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		role = request.user.role
		if  role not in ['ADMIN', 'AUDITOR', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the storage locations.'}, status=status.HTTP_403_FORBIDDEN)

		query_date = request.query_params.get('date')

		if role == 'TECHNICIAN' and query_date:
			return Response({'error': 'Technicians are not authorized to view past data.'}, status=status.HTTP_403_FORBIDDEN)

		today = timezone.localdate()
				
		# Find the latest operation in db
		latest_operation = StockOperation.objects.order_by('-performed_at').first()

		

		if latest_operation is None:
			return Response({'error': 'No operation history available.'}, status=status.HTTP_404_NOT_FOUND)

		# Read the date
		
		if role == 'TECHNICIAN':
			selected_date = today

		elif role in ['ADMIN', 'AUDITOR'] and query_date:
			try:
				selected_date = date.fromisoformat(query_date)
			except ValueError:
				return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
		else:
			selected_date = timezone.localdate(latest_operation.performed_at) if latest_operation else today 

		if selected_date > timezone.localdate():
			return Response({'error': 'Future dates not supported'}, status=status.HTTP_400_BAD_REQUEST)

		operations = StockOperation.objects.all()

		if role in ['ADMIN', 'AUDITOR']:		
			operations = operations.filter(performed_at__date__lte=selected_date)

		operations = operations.select_related('pallet', 'location').order_by('pallet_id', '-performed_at', '-id')

		latest_pallet_operation = {}
		for op in operations:
			if op.pallet_id not in latest_pallet_operation:
				latest_pallet_operation[op.pallet_id] = op

		occ_locations = {}

		for p_id, op in latest_pallet_operation.items():
			if op.operation_type == 'LOAD' and op.location and op.location.location_type == 'STORAGE':
				occ_locations[op.location_id] = {
					'id': p_id,
					'pallet_number': op.pallet.pallet_number,
					'product_name': op.product_name,
					'barcode': op.barcode,
					'quantity': op.quantity
				}

		# Get all locations
		locations = WarehouseLocation.objects.order_by('row', 'column')
		results = []
		for loc in locations:
			pallet = occ_locations.get(loc.id)
			results.append({
				'id': loc.id,
				'code': loc.code,
				'row': loc.row,
				'column': loc.column,
				'location_type': loc.location_type,
				'is_occupied': pallet is not None,
				'pallet': pallet
			})

		return Response({
			'date': selected_date,
			'total_locations': len(results),
			'occupied_locations': len(occ_locations),
			'free_locations': sum(1 for loc in results if loc['location_type'] == 'STORAGE' and not loc['is_occupied']),
			'locations': results
		})

# Location Detail View
class LocationDetailView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request, location_id):
		if request.user.role not in ['ADMIN', 'AUDITOR']:
			return Response({'error': 'No permission to view the storage locations.'}, status=status.HTTP_403_FORBIDDEN)

		try:
			location = WarehouseLocation.objects.get(id=location_id)
		except WarehouseLocation.DoesNotExist:
			return Response({'error': 'No location found.'}, status=status.HTTP_404_NOT_FOUND)

		latest_op = StockOperation.objects.order_by('-performed_at').first()
		if latest_op is None:
			return Response({'error': 'No Stock opeation history found.'}, status=status.HTTP_404_NOT_FOUND)

		latest_date = timezone.localdate(latest_op.performed_at)

		query_date = request.query_params.get('date')
		if query_date:
			try:
				selected_date = date.fromisoformat(query_date)
			except ValueError:
				return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
		else:
			selected_date = latest_date

		if selected_date > timezone.localdate():
			return Response({'error': 'Future dates not supported'}, status=status.HTTP_400_BAD_REQUEST)

		occ_locations = get_occupied_locations(selected_date)
		pallet = occ_locations.get(location.id)
		return Response({
			'date': selected_date,
			'location': {
				'id': location.id,
				'code': location.code,
				'row': location.row,
				'column': location.column,
				'location_type': location.location_type,
				'is_occupied': pallet is not None
			},
			'pallet': pallet
		})

# Shuttles Details
class ShuttleDetailsView(APIView):
	permission_classes = [IsAuthenticated]
	def get(self, request):
		shuttles = Shuttle.objects.all().order_by('id')

		if not shuttles.exists():
			return Response({'error': 'No shuttle information available'}, status=status.HTTP_404_NOT_FOUND)

		shuttles_data = []

		for shuttle_info in shuttles:
			shuttles_data.append({
			'id': shuttle_info.id,
			'shuttle_number': shuttle_info.shuttle_number,
			'status': shuttle_info.status,
			'battery_percentage': shuttle_info.battery_percentage,
			'updated_at': shuttle_info.updated_at
		})


		return Response({
			'total_shuttles': len(shuttles_data),
			'shuttles': shuttles_data
		})

# Getting the list of pallets
class PalletListView(APIView):
	permission_classes = [IsAuthenticated]
	def get(self, request):
		if request.user.role not in ['ADMIN', 'AUDITOR', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the storage locations.'}, status=status.HTTP_403_FORBIDDEN)
		pallets = Pallet.objects.order_by('pallet_number')
		results = [{'id': pal.id, 'pallet_number': pal.pallet_number} for pal in pallets]

		return Response({'total_pallets': len(results), 'pallets': results})

# Getting the details of a single pallet
class PalletDetailView(APIView):
	permission_classes = [IsAuthenticated]
	def get(self, request, pallet_id):
		role = request.user.role
		if role not in ['ADMIN', 'AUDITOR', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the storage locations.'}, status=status.HTTP_403_FORBIDDEN)
		
		query_date = request.query_params.get('date')

		if role == 'TECHNICIAN' and query_date:
			return Response({'error': 'Technicians are not authorized to view past data.'}, status=status.HTTP_403_FORBIDDEN)
		
		try:
			pallet = Pallet.objects.select_related('product').get(id=pallet_id)
		except Pallet.DoesNotExist:
			return Response({'error': 'No Pallet found.'}, status=status.HTTP_404_NOT_FOUND)

		latest_op = StockOperation.objects.order_by('-performed_at').first()
		if latest_op is None:
			return Response({'error': 'No Stock opeation history found.'}, status=status.HTTP_404_NOT_FOUND)

		latest_date = timezone.localdate(latest_op.performed_at)

		
		if role in ['ADMIN', 'AUDITOR'] and query_date:
			try:
				selected_date = date.fromisoformat(query_date)
			except ValueError:
				return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
		else:
			selected_date = latest_date

		if selected_date > timezone.localdate():
			return Response({'error': 'Future dates not supported'}, status=status.HTTP_400_BAD_REQUEST)

		operation = StockOperation.objects.filter(pallet_id=pallet_id, performed_at__date__lte=selected_date).order_by('-performed_at', '-id').first()

		is_occupied = (operation is not None and operation.operation_type == 'LOAD' and operation.location.location_type == 'STORAGE')
		loc_details = None
		if is_occupied:
			loc_details = {
				'id': operation.location_id,
				'code': operation.location.code,
				'row': operation.location.row,
				'column': operation.location.column
			}
		return Response({
			'date': selected_date,
			'id': pallet.id,
			'pallet_number': pallet.pallet_number,
			'product_name': operation.product_name if operation else None,
			'barcode': operation.barcode if operation else None,
			'quantity': operation.quantity if operation else 0,
			'capacity': pallet.capacity,
			'is_occupied': is_occupied,
			'location': loc_details
		})

# Available Pallets
class AvailablePalletsView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		if request.user.role not in ['ADMIN', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the available pallets.'}, status=status.HTTP_403_FORBIDDEN)

		pallets = Pallet.objects.filter(current_location__isnull=True).order_by('pallet_number')
		results = []
		for pal in pallets:
			results.append({
				'id': pal.id,
				'pallet_number': pal.pallet_number,
				'capacity': pal.capacity
			})
		return Response({
			'total_pallets': len(results),
			'pallets': results
		})

# Available Products
class AvailableProductsView(APIView):
	permission_classes = [IsAuthenticated]
	def get(self, request):
		if request.user.role not in ['ADMIN', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the available products.'}, status=status.HTTP_403_FORBIDDEN)

		products = Product.objects.all().order_by('product_name')
		results = []
		for prod in products:
			results.append({
				'id': prod.id,
				'product_name': prod.product_name,
				'barcode': prod.barcode,
				'unit_price': prod.unit_price
			})

		return Response({
			'total_products': len(results),
			'products': results
		})

# Available Storage Locations
class AvailableStorageLocationView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		if request.user.role not in ['ADMIN', 'TECHNICIAN']:
			return Response({'error': 'No permission to view the available storage locations.'}, status=status.HTTP_403_FORBIDDEN)

		locations = WarehouseLocation.objects.filter(location_type='STORAGE',pallet__isnull=True).order_by('row', 'column')

		results = []

		for loc in locations:
			results.append({
                'id': loc.id,
                'code': loc.code,
                'row': loc.row,
                'column': loc.column
            })

		return Response({
            'total_locations': len(results),
            'locations': results
        })

# Loading Pallet API
"""
The request body we get from frontend:
{
    "pallet_id": 2,
    "pallet_number": "PL_002",
    "product_id": 3,
    "product_name": "Keyboard",
    "barcode": "BC100003",
    "quantity": 10,
    "destination_id": 7,
    "destination_code": "B2"
}
"""
class LoadPalletView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		if request.user.role not in ['ADMIN', 'TECHNICIAN']:
			return Response({'error': 'No permission to load the pallets.'}, status=status.HTTP_403_FORBIDDEN)

		pallet_id = request.data.get("pallet_id")
		pallet_number = request.data.get("pallet_number")
		product_id = request.data.get("product_id")
		product_name = request.data.get("product_name")
		barcode = request.data.get("barcode")
		quantity = request.data.get("quantity")
		destination_id = request.data.get("destination_id")
		destination_code = request.data.get("destination_code")

		required_fields =[pallet_id, pallet_number, product_id, product_name,
						barcode, quantity, destination_id, destination_code]

		if any(val is None or val == "" for val in required_fields) or quantity is None:
			return Response({'error': 'All fields required.'}, status=status.HTTP_400_BAD_REQUEST)

		# Validating quantity
		try:
			if isinstance(quantity, bool): raise ValueError
			quantity = int(quantity)

			if quantity <= 0: raise ValueError
		except (ValueError, TypeError):
			return Response({'error': 'Quantity must be a positive number'}, status=status.HTTP_400_BAD_REQUEST)


		shuttle = reserve_shuttle()
		if shuttle is None:
			return Response({'error': 'NO shuttle is currently available'}, status=status.HTTP_409_CONFLICT)

		try:
			with transaction.atomic():
				# Locking the destination
				location = WarehouseLocation.objects.select_for_update().get(id=destination_id) 
				
				if location.location_type != 'STORAGE':
					return Response({'error': 'Destination must be a storage location.'}, status=status.HTTP_400_BAD_REQUEST)

				if location.code != destination_code:
					return Response({'error': 'Destination code do no match with the ID.'}, status=status.HTTP_400_BAD_REQUEST)

				# Lock the pallet
				pallet = Pallet.objects.select_for_update().get(id=pallet_id)

				if pallet.pallet_number != pallet_number:
					return Response({'error': 'Pallet number and ID do not match.'}, status=status.HTTP_400_BAD_REQUEST)

				if pallet.current_location_id is not None:
					return Response({'error': f'Pallet {pallet_number} already in storage.'}, status=status.HTTP_409_CONFLICT)

				if Pallet.objects.filter(current_location=location).exists():
					return Response({'error': 'Destination already occupied.'}, status=status.HTTP_409_CONFLICT)

				# Finding the product and validating the details
				product = Product.objects.get(id=product_id)

				if (product.product_name != product_name or product.barcode != barcode):
					return Response({'error': 'Product details do not match.'}, status=status.HTTP_400_BAD_REQUEST)

				if quantity > pallet.capacity:
					return Response({'error': f'Quantity exceeds the capacity of {pallet.capacity}'}, status=status.HTTP_400_BAD_REQUEST)

				# Updating pallet
				pallet.product = product
				pallet.quantity = quantity
				pallet.current_location = location
				pallet.save()

				# Creating the operation history
				StockOperation.objects.create(
					pallet=pallet,
					operation_type='LOAD',
					location=location,
					product_name=product.product_name,
					barcode=product.barcode,
					quantity=quantity,
					performed_by=request.user
				)

				update_occupancy_history()

				return Response({
					"message": "Pallet loaded successfully.",
					"pallet_id": pallet.id,
					"pallet_number": pallet.pallet_number,
					"product_id": product.id,
					"product_name": product.product_name,
					"barcode": product.barcode,
					"quantity": quantity,
					"location_id": location.id,
					"location_code": location.code,
				}, status=status.HTTP_200_OK)
				
		except WarehouseLocation.DoesNotExist:
			return Response({'error': 'Destination location not found.'}, status=status.HTTP_404_NOT_FOUND)

		except Pallet.DoesNotExist:
			return Response({'error': 'Pallet not found.'}, status=status.HTTP_404_NOT_FOUND)

		except Product.DoesNotExist:
			return Response({'error': 'Product not found.'}, status=status.HTTP_404_NOT_FOUND)

		except IntegrityError:
			return Response({'error': 'Pallet or Destination was changed. Please Refresh.'}, status=status.HTTP_409_CONFLICT)

		finally:
			release_shuttle(shuttle)


# Unloading API
"""
This is what we getting from front end:
{
    "id": 2,
    "code": "B1",
    "row": 1,
    "column": 2,
    "location_type": "STORAGE",
    "is_occupied": true,
    "pallet": {
        "id": 16,
        "pallet_number": "PL_016",
        "product_name": "Laptop",
        "barcode": "BC100001",
        "quantity": 39
    }
}
"""
class UnloadPalletView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		if request.user.role not in ['ADMIN', 'TECHNICIAN']:
			return Response({'error': 'No permission to load the pallets.'}, status=status.HTTP_403_FORBIDDEN)

		location_id = request.data.get("id")
		location_code = request.data.get("code")

		if not location_id or not location_code:
			return Response({'error': 'Location ID and Location code are needed.'}, status=status.HTTP_400_BAD_REQUEST)

		shuttle = reserve_shuttle()
		if shuttle is None:
			return Response({'error': 'NO shuttle is currently available'}, status=status.HTTP_409_CONFLICT)

		try:
			with transaction.atomic():
				# Locking and getting the location details
				location = WarehouseLocation.objects.select_for_update().get(id=location_id)

				if location.code != location_code:
					return Response({'error': 'Location ID and Location code do not match.'}, status=status.HTTP_400_BAD_REQUEST)

				if location.location_type != 'STORAGE':
					return Response({'error': 'Only storage location can be unloaded.'}, status=status.HTTP_400_BAD_REQUEST)

				# Get the pallet details at the location
				pallet = Pallet.objects.select_for_update().filter(current_location = location).first()

				if pallet is None:
					return Response({'error': 'Location is empty.'}, status=status.HTTP_409_CONFLICT)

				product = pallet.product
				if product is None or pallet.quantity <= 0:
					return Response({'error': 'Pallet data incomplete. Cannot unload'}, status=status.HTTP_400_BAD_REQUEST)

				# Get details before clearing
				unload_qty = pallet.quantity

				# Make the operation history
				StockOperation.objects.create(
					pallet=pallet,
                    operation_type="UNLOAD",
                    location=location,
                    product_name=product.product_name,
                    barcode=product.barcode,
                    quantity=unload_qty,
                    performed_by=request.user,
				)

				# Clearing the pallet
				pallet.current_location = None
				pallet.product = None
				pallet.quantity = 0
				pallet.save()

				update_occupancy_history()

				return Response(
					{
						"message": "Pallet unloaded successfully.",
						"pallet_id": pallet.id,
						"pallet_number": pallet.pallet_number,
						"product_name": product.product_name,
						"barcode": product.barcode,
						"quantity": unload_qty,
						"location_id": location.id,
						"location_code": location.code,
						"status": "FREE",
					},
					status=status.HTTP_200_OK,
				)
				
		except WarehouseLocation.DoesNotExist:
			return Response({'error': 'Destination location not found.'}, status=status.HTTP_404_NOT_FOUND)

		except IntegrityError:
			return Response({'error': 'Location was changed by another operation. Please Refresh.'}, status=status.HTTP_409_CONFLICT)
		
		finally:
			release_shuttle(shuttle)

# 