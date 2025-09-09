# fuelplanner/urls.py
from django.urls import path
from . import views  # Import views from the current directory

urlpatterns = [
    path('route/', views.route_api, name='route_api'),
    path('', views.route_planner_home, name='route_home')
    # Add other URL patterns for your fuelplanner app here if needed
]