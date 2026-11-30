
from django.urls import path

from .views import DashboardView, OccpancyHistoryView, StorageLocationView, LocationDetailView
from .views import ShuttleDetailsView, PalletListView, PalletDetailView
from .views import AvailableStorageLocationView, AvailableProductsView, AvailablePalletsView
from .views import UnloadPalletView, LoadPalletView

urlpatterns = [
    path('dashboard/summary',DashboardView.as_view(),name='dashboard-summary' ),
    path('dashboard/history',OccpancyHistoryView.as_view(),name='dashboard-history' ),
    path('dashboard/locations',StorageLocationView.as_view(),name='dashboard-locations' ),
    path('dashboard/locations/<int:location_id>',LocationDetailView.as_view(),name='dashboard-location-detail' ),
    path('dashboard/shuttle',ShuttleDetailsView.as_view(),name='dashboard-shuttle-details' ),
    path('dashboard/pallets',PalletListView.as_view(),name='dashboard-pallets' ),
    path('dashboard/pallets/<int:pallet_id>',PalletDetailView.as_view(),name='dashboard-pallet-details' ),

    path('available-pallets', AvailablePalletsView.as_view()),
    path('products', AvailableProductsView.as_view()),
    path('available-locations', AvailableStorageLocationView.as_view()),

    path("unload-pallet", UnloadPalletView.as_view(), name="unload-pallet"),
    path("load-pallet", LoadPalletView.as_view(), name="load-pallet"),
]