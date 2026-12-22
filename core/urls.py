"""
URL configuration for InterXAI project.
"""

from django.contrib import admin
from django.urls import path, include
from interview.ai_proxy import CompleteAPIView, UploadAPIView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('users.urls')),
    path('api/organization/', include('organization.urls')),
    path('api/interview/', include('interview.urls')),
    path('api/ai/complete/', CompleteAPIView.as_view(), name='ai-complete'),
    path('api/ai/upload/', UploadAPIView.as_view(), name='ai-upload'),
]
