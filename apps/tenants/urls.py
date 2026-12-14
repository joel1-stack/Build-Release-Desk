from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'workspaces', views.TenantViewSet, basename='tenant')

urlpatterns = [
    path('', include(router.urls)),
    path('switch/', views.SwitchTenantView.as_view(), name='switch-tenant'),
]
