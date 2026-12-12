from django.urls import path
from .views import (
    Home,
    create_polling_unit,
    lga_options,
    lga_result,
    polling_unit_options,
    polling_unit_result,
    ward_options,
)

app_name = 'web'

urlpatterns = [
    path('', Home.as_view(), name='home'),
    path('polling-unit-result/', polling_unit_result, name='polling-unit-result'),
    path('lga-result/', lga_result, name='lga-result'),
    path('wards/', ward_options, name='ward-options'),
    path('polling-units/search/', polling_unit_options, name='polling-unit-options'),
    path('lgas/search/', lga_options, name='lga-options'),
    path('polling-unit/create/', create_polling_unit, name='create-polling-unit'),
]
