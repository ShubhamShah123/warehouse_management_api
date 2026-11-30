from django.shortcuts import render

# Create your views here.

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, UserCreateSerializer, UserUpdateSerializer, UserStatusSerializer

from .models import User
from .permissions import IsAdminUser

class LoginView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		serializer = LoginSerializer(
			data=request.data,
			context={'request': request}
		)

		serializer.is_valid(raise_exception=True)
		user = serializer.validated_data['user']
		refresh = RefreshToken.for_user(user)

		return Response({
			'message': 'Login successful.',
			'access': str(refresh.access_token),
			'refresh': str(refresh),
			'user': {
				'id': user.id,
				'username': user.username,
				'first_name': user.first_name,
				'last_name': user.last_name,
				'role': user.role,
				'password_changed_by_admin': user.password_changed_by_admin,
			}
		}, status=status.HTTP_200_OK)


class ProfileView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		user = request.user
		if not user.is_active:
			return Response({'message': 'Your account is deactivated.'},status=status.HTTP_403_FORBIDDEN)
		return Response({
			"id": user.id,
			"username": user.username,
			"first_name": user.first_name,
			"last_name": user.last_name,
			"role": user.role,
			"is_active": user.is_active,
			"password_changed_by_admin": user.password_changed_by_admin
		}, status=status.HTTP_200_OK)


class PasswordChangeAcknowledge(APIView):
	permission_classes = [IsAuthenticated]
	def post(self, request):
		user = request.user
		user.password_changed_by_admin = False
		user.save(update_fields=['password_changed_by_admin'])
		return Response({'message': 'Password Changed By ADMIN'}, status=status.HTTP_200_OK)

class UserListView(APIView):
	permission_classes = [IsAdminUser]
	# Gets the list of users
	def get(self, request):
		if request.user.role != 'ADMIN':
			return Response({'error': 'No permission to access the list of uers'}, status=status.HTTP_403_FORBIDDEN)
		
		users = User.objects.exclude(role='ADMIN').values('id', 'username', 'role', 'is_active', 'first_name', 'last_name')

		return Response({
			'count': users.count(),
			'results': list(users)
		}, status=status.HTTP_200_OK)

	# Post: To Create a new user
	def post(self, request):
		serializer = UserCreateSerializer(data = request.data)
		serializer.is_valid(raise_exception=True)

		user = serializer.save()

		return Response({
			'message': 'User created successfully.',
			'user': {
				'id': user.id,
				'username': user.username,
				'first_name': user.first_name,
				'last_name': user.last_name,
				'role': user.role,
				'is_active': user.is_active
			}
		}, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
	permission_classes = [IsAdminUser]

	# Getting the single user details
	def get(self, request, user_id):
		try:
			user = User.objects.get(id=user_id)
		except User.DoesNotExist:
			return Response({'message': 'User not found'},
			                status=status.HTTP_404_NOT_FOUND)
		return Response({
			'id': user.id,
			'username': user.username,
			'first_name': user.first_name,
			'last_name': user.last_name,
			'role': user.role,
			'is_active': user.is_active
		},status=status.HTTP_200_OK)

	# Updating single user data
	def put(self, request, user_id):
		try:
			user = User.objects.get(id=user_id)
		except User.DoesNotExist:
			return Response({'message': 'User not found'},
							status=status.HTTP_404_NOT_FOUND)

		serializer = UserUpdateSerializer(user, data=request.data)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response({'message': 'User updated successfully.','user': serializer.data},
									status=status.HTTP_200_OK)

	# Updating is_active
	def patch(self, request, user_id):
		try:
			user = User.objects.get(id=user_id)
		except User.DoesNotExist:
			return Response({'message': 'User not found'},
							status=status.HTTP_404_NOT_FOUND)

		serializer = UserStatusSerializer(user, data=request.data)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response({'message': 'User updated successfully.','user': {'id': user.id, 'username': user.username, 'is_active': user.is_active}},
									status=status.HTTP_200_OK)

		