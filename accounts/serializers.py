from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import User

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

class LoginSerializer(serializers.Serializer):
	username = serializers.CharField()
	password = serializers.CharField(write_only=True)

	def validate(self, attrs):
		username = attrs.get('username')
		password = attrs.get('password')

		user = get_user_model()

		try:
			existing_user = User.objects.get(username=username)
		except User.DoesNotExist:
			existing_user = None
		# end try

		user = authenticate(
			request=self.context.get('request'),
			username=username,
			password=password
		)

		if not user: 
			if existing_user:
				if not existing_user.is_active:
					raise AuthenticationFailed('This accout is not active')
				if existing_user.password_changed_by_admin:
					raise AuthenticationFailed('Password changed by administrator. Please contact the administrator for new password.')
			raise AuthenticationFailed('Invalid username or password')

		if not user.is_active: raise AuthenticationFailed('This accout is not active')

		attrs['user'] = user
		return attrs

class UserCreateSerializer(serializers.ModelSerializer):
	password = serializers.CharField(write_only=True, validators=[validate_password])

	class Meta:
		model = User
		fields = ['username', 'password', 'first_name', 'last_name', 'role']

	def create(self, validated_data):
		password = validated_data.pop('password')

		user = User(**validated_data)

		# Option 1: Store hashed password (recommended)
		hashed_password = user.set_password(password)

		# Option 2: Store plaintext password (not recommended)
		# text_password = user.password = password

		user.save()
		return user

class UserUpdateSerializer(serializers.ModelSerializer):
	password = serializers.CharField(write_only=True, required=False, allow_blank=False)
	class Meta:
		model = User
		fields = ['first_name', 'last_name', 'role', 'is_active', 'password']

	def update(self, instance, validated_data):
		password = validated_data.pop('password', None)
		for key, val in validated_data.items():
			setattr(instance, key, val)
		if password:
			instance.set_password(password)
			instance.password_changed_by_admin = True
		instance.save()
		return instance
			

class UserStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['is_active']