from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('suppliers.urls')),
    path('api/', include('medicines.urls')),
    path('api/', include('stock.urls')),
]