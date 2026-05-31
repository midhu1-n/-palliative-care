from django.contrib import admin
from django.urls import path
from django.views.generic import TemplateView, RedirectView
from django.conf import settings
from django.conf.urls.static import static
from api.views import patient_list, patient_detail, visit_list, allocation_list, visit_detail, translate_text, get_analytics, inventory_list, inventory_detail, allocation_detail, inventory_history, export_patients, export_visits, correct_medical_text, predict_condition, settings_view, get_doctors, assign_doctor, doctor_assigned_patients, update_image_summary, update_patient_medications, doctor_login, clear_doctor_notification, batch_schedule_visits
import api.views
from django.utils import timezone
import json

urlpatterns = [
    path('admin/', admin.site.urls),
    path('admin', RedirectView.as_view(url='/admin/', permanent=True)),
    path('api/patients', patient_list),
    path('api/patients/<int:pk>', patient_detail),
    path('api/patients/<int:patient_id>/visits', visit_list),
    path('api/patients/<int:patient_id>/allocations', allocation_list),
    
    # New Endpoints
    path('api/visits', visit_list), # For listing all / creating generally
    path('api/visits/batch', batch_schedule_visits), # For Map Routing Batch Scheduling
    path('api/visits/<int:pk>', visit_detail), # For updating a specific visit
    path('api/translate', translate_text),
    path('api/export', export_patients),
    path('api/export-visits', export_visits),
    path('api/analytics', get_analytics),
    path('api/inventory', inventory_list),
    path('api/inventory/<int:pk>', inventory_detail),
    path('api/allocations/<int:pk>', allocation_detail),
    path('api/inventory/<int:pk>/history', inventory_history),
    path('api/correct-text', correct_medical_text),
    path('api/predict-condition', predict_condition),
    path('api/settings', settings_view),
    path('settings', TemplateView.as_view(template_name='settings.html'), name='settings'),
    
    # Doctor APIs
    path('api/doctors', get_doctors),
    path('api/patients/<int:patient_id>/assign-doctor', assign_doctor),
    path('api/doctors/<int:doctor_id>/patients', doctor_assigned_patients),
    path('api/visit-images/<int:image_id>/summary', update_image_summary),
    path('api/patients/<int:patient_id>/medications', update_patient_medications),
    path('api/patients/<int:patient_id>/clear-doctor-update', clear_doctor_notification),
    path('api/assigned-doctor-login', doctor_login),
    
    # Patient Auth & Requests
    path('api/patient-signup', api.views.patient_signup),
    path('api/patient-login', api.views.patient_login),
    path('api/patient-dashboard', api.views.get_patient_dashboard),
    path('api/request-visit', api.views.create_visit_request),
    path('api/request-material', api.views.create_material_request),
    path('api/head-nurse-requests', api.views.head_nurse_requests),
    path('api/visits/<int:visit_id>/upload-image', api.views.upload_visit_image),
    path('api/patients/<int:patient_id>/images', api.views.get_patient_images),
    path('api/patients/<int:patient_id>/analysis', api.views.patient_analysis),
    
    path('patient-signup.html', TemplateView.as_view(template_name='patient_signup.html')),
    path('patient-dashboard.html', TemplateView.as_view(template_name='patient_dashboard.html')),
    
    # Doctor Pages
    path('doctor_login.html', TemplateView.as_view(template_name='doctor_login.html')),
    path('doctor_dashboard.html', TemplateView.as_view(template_name='doctor_dashboard.html')),
    path('assigned_doctor_dashboard.html', TemplateView.as_view(template_name='assigned_doctor_dashboard.html')),
    path('patient_details_doctor.html', TemplateView.as_view(template_name='patient_details_doctor.html')),
    
    # Landing Page
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
] + static('/', document_root=settings.BASE_DIR.parent) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
