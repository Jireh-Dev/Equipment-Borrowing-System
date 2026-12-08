from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('equipment/', views.equipment_list, name='equipment_list'),
    path('equipment/add/', views.equipment_create, name='equipment_create'),
    path('equipment/<int:pk>/edit/', views.equipment_update, name='equipment_update'),
    path('equipment/<int:pk>/delete/', views.equipment_delete, name='equipment_delete'),
    path('borrows/', views.borrow_list, name='borrow_list'),
    path('borrows/add/', views.borrow_create, name='borrow_create'),
    path('borrows/<int:pk>/return/', views.borrow_return, name='borrow_return'),
    path('api/equipment/', views.api_equipment_list, name='api_equipment_list'),
    path('api/equipment/create/', views.api_equipment_create, name='api_equipment_create'),
    path('api/borrows/', views.api_borrow_list, name='api_borrow_list'),
]

