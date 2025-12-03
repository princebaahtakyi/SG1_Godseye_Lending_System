# admin/django_admin/urls.py
from django.contrib import admin
from django.urls import path, include
from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    # API endpoint for creating loans (Streamlit will call this)
    path("api/loans/create/", core_views.create_loan, name="api_create_loan"),
]