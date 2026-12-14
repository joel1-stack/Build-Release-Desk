"""
URL configuration for Release Desk.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import FileResponse
from rest_framework.routers import DefaultRouter

# Import viewsets
from apps.cases.views import CaseViewSet
from apps.contacts.views import ContactViewSet
from apps.events.views import EventViewSet
from apps.payments.views import PaymentViewSet
from apps.actions.views import ProposedActionViewSet, ApprovalViewSet
from apps.audit.views import AuditLogViewSet

# Import function-based views
from apps.users import views as user_views

# Create API router
router = DefaultRouter()
router.register('cases', CaseViewSet, basename='case')
router.register('contacts', ContactViewSet, basename='contact')
router.register('events', EventViewSet, basename='event')
router.register('payments', PaymentViewSet, basename='payment')
router.register('actions', ProposedActionViewSet, basename='action')
router.register('approvals', ApprovalViewSet, basename='approval')
router.register('audit-logs', AuditLogViewSet, basename='auditlog')

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API v1 - Auth
    path('api/v1/auth/register/', user_views.register, name='register'),
    path('api/v1/auth/login/', user_views.login, name='login'),
    path('api/v1/auth/logout/', user_views.logout, name='logout'),
    path('api/v1/auth/me/', user_views.me, name='me'),
    
    # API v1 - Dashboard
    path('api/v1/dashboard/overview/', user_views.overview, name='overview'),
    
    # API v1 - Resource endpoints
    path('api/v1/', include(router.urls)),
    
    # Webhooks (no authentication required, verified internally)
    path('webhooks/', include('apps.webhooks.urls')),
    
    # PWA frontend - serve single-page app
    path('app/', lambda request: FileResponse(open(settings.BASE_DIR / 'static/app/index.html', 'rb')), name='app'),
    
    # Legacy PWA templates (kept for backward compatibility)
    path('', lambda request: FileResponse(open(settings.BASE_DIR / 'templates/index.html', 'rb')) 
         if (settings.BASE_DIR / 'templates/index.html').exists() 
         else FileResponse(open(settings.BASE_DIR / 'static/app/index.html', 'rb')), name='home'),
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
