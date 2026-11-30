from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import LoginView, ProfileView, UserListView, UserDetailView,PasswordChangeAcknowledge


urlpatterns = [
    path('login', LoginView.as_view(), name='login'),
    path('token/refresh', TokenRefreshView.as_view(), name='refresh_token'),
    path('profile', ProfileView.as_view(), name='profile'),
    path('users', UserListView.as_view(), name='user_list'),
    path('users/<int:user_id>', UserDetailView.as_view(), name='user_detail'),
    path('users/<int:user_id>/status',UserDetailView.as_view(),name='user_status'),
    path('password-change/acknowledge',PasswordChangeAcknowledge.as_view(), name='password_change_ack')
]