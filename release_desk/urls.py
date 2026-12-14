"""
URL configuration for Release Desk.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Health check
    path('health/', include('apps.core.urls')),
    
    # API
    path('api/v1/tenants/', include('apps.tenants.urls')),
    path('api/v1/users/', include('apps.users.urls')),
    path('api/v1/events/', include('apps.events.urls')),
    path('api/v1/contacts/', include('apps.contacts.urls')),
    path('api/v1/cases/', include('apps.cases.urls')),
    path('api/v1/payments/', include('apps.payments.urls')),
    path('api/v1/actions/', include('apps.actions.urls')),
    path('api/v1/audit/', include('apps.audit.urls')),
    
    # Webhooks (no authentication required, verified internally)
    path('webhooks/', include('apps.webhooks.urls')),
    
    # PWA and frontend
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('dashboard/', TemplateView.as_view(template_name='dashboard.html'), name='dashboard'),
    path('approvals/', TemplateView.as_view(template_name='approvals.html'), name='approvals'),
]

# Admin site customization
admin.site.site_header = 'Release Desk Administration'
admin.site.site_title = 'Release Desk Admin'
admin.site.index_title = 'Release Desk Management'

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug toolbar
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
