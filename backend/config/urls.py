# backend/config/urls.py
from django.contrib import admin
from django.views.generic import TemplateView
from django.urls import path, re_path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse

# Import the SPA view from backend/views.py
from .views import spa_view, ExternalAuthView # <-- Note 'backend' prefix
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

def health_check(request):
    return JsonResponse({'status': 'healthy', 'service': 'videokyc-backend'})

urlpatterns = [
    path('health/', health_check, name='health_check'),
    path('admin/', admin.site.urls),
    
    path('kycvideocall/api/auth/token/', ExternalAuthView.as_view(), name='external_token_obtain_pair'),
    path('kycvideocall/api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('kycvideocall/api/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    path('kycvideocall/api/users/', include('users.urls')),
    path('kycvideocall/sessions/', include('sessions.urls')),
    path('kycvideocall/api/sessions/', include('sessions.urls')),
    path('kycvideocall/api/verification/', include('verification.urls')),
    path('kycvideocall/api/recording/', include('recording.urls')),
    path('kycvideocall/api/transcript/', include('transcript.urls')),
    path('kycvideocall/api/audit/', include('audit.urls')),
    path('kycvideocall/api/risk/', include('risk.urls')),
]

if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# ✅ Catch-all SPA (must come LAST)
urlpatterns += [
    re_path(r'^kycvideocall/.*$', spa_view, name='spa'),
]


# # backend/config/urls.py
# from django.contrib import admin
# from django.urls import path, re_path, include
# from django.conf import settings
# from django.conf.urls.static import static
# from django.http import JsonResponse
# from .views import spa_view 
# from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

# def health_check(request):
#     return JsonResponse({'status': 'healthy', 'service': 'videokyc-backend'})

# # Grouped routes that must be prefixed for Rancher Ingress compatibility
# kyc_patterns = [
#     # Auth APIs
#     path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
#     path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
#     path('api/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),

#     # App APIs
#     path('api/users/', include('users.urls')),
#     path('api/sessions/', include('sessions.urls')),
#     path('api/verification/', include('verification.urls')),
#     path('api/recording/', include('recording.urls')),
#     path('api/transcript/', include('transcript.urls')),
#     path('api/audit/', include('audit.urls')),
#     path('api/risk/', include('risk.urls')),

#     # Frontend SPA Catch-all (This handles /kycvideocall/login, /kycvideocall/dashboard, etc.)
#     re_path(r'^.*$', spa_view, name='spa'),
# ]

# urlpatterns = [
#     path('health/', health_check, name='health_check'),
#     path('admin/', admin.site.urls),
    
#     # This is the master prefix that Rancher recognizes
#     path('kycvideocall/', include(kyc_patterns)),
# ]

# if settings.DEBUG:
#     import debug_toolbar
#     urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
#     urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)