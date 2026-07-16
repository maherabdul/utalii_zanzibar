from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Zanzibar Utalii Admin'
admin.site.site_title = 'Zanzibar Utalii Admin'
admin.site.index_title = 'Manage Zanzibar Utalii'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),
]