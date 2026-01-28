"""URL configuration for CRM application."""
from django.urls import path
from crm import views

urlpatterns = [
    # Authentication
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # Dashboard (main - role-agnostic)
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # Role-based Dashboards
    path('dashboard/uploader/', views.uploader_dashboard_view, name='uploader_dashboard'),
    path('dashboard/reviewer/', views.reviewer_dashboard_view, name='reviewer_dashboard'),
    path('dashboard/scheduler/', views.scheduler_dashboard_view, name='scheduler_dashboard'),

    # Clients
    path('clients/', views.client_list_view, name='client_list'),
    path('clients/new/', views.client_create_view, name='client_create'),
    path('clients/<str:client_id>/', views.client_detail_view, name='client_detail'),

    # Applications
    path('applications/', views.application_list_view, name='application_list'),
    path('clients/<str:client_id>/applications/new/', views.application_create_view, name='application_create'),
    path('applications/<str:app_id>/', views.application_detail_view, name='application_detail'),

    # Tasks
    path('tasks/', views.task_list_view, name='task_list'),
    path('tasks/<str:task_id>/complete/', views.task_complete_view, name='task_complete'),

    # Appointments
    path('appointments/', views.appointment_list_view, name='appointment_list'),
    path('clients/<str:client_id>/appointments/new/', views.appointment_create_view, name='appointment_create'),

    # Documents - Original (URL-based)
    path('clients/<str:client_id>/documents/upload-old/', views.document_upload_view, name='document_upload_old'),

    # Documents - New (Drag & Drop with PDF extraction)
    path('clients/<str:client_id>/documents/upload/', views.document_upload_new_view, name='document_upload'),
    path('applications/<str:app_id>/documents/upload/<str:client_id>/', views.document_upload_new_view, name='document_upload_app'),

    # API - Dashboard
    path('api/dashboard/stats/', views.api_dashboard_stats, name='api_dashboard_stats'),
    path('api/documents/expiring/', views.api_expiring_documents, name='api_expiring_documents'),

    # API - Document Processing
    path('api/documents/extract/', views.api_document_extract, name='api_document_extract'),
    path('api/documents/save/', views.api_document_save, name='api_document_save'),
    path('api/documents/<str:doc_id>/approve/', views.api_document_approve, name='api_document_approve'),
    path('api/documents/<str:doc_id>/reject/', views.api_document_reject, name='api_document_reject'),
]
