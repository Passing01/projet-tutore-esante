from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('article/<slug:slug>/', views.article_detail, name='article_detail'),
    
    path('register/patient/', views.register_patient, name='register_patient'),
    path('register/doctor/', views.register_doctor, name='register_doctor'),
    
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/patient/', views.patient_dashboard, name='patient_dashboard'),
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    
    path('slots/manage/', views.manage_doctor_slots, name='manage_doctor_slots'),
    
    path('appointment/doctors/', views.book_appointment_doctors, name='book_appointment_doctors'),
    path('appointment/book/<int:doctor_id>/', views.book_appointment, name='book_appointment'),
    path('appointment/<int:pk>/status/<str:status>/', views.change_appointment_status, name='change_appointment_status'),
    
    path('record/add/<int:patient_id>/', views.add_medical_record, name='add_medical_record'),
    path('patient/<int:patient_id>/history/', views.patient_history, name='patient_history'),
    path('patient/appointments/', views.patient_appointments, name='patient_appointments'),
    path('patient/records/', views.patient_records, name='patient_records'),
    path('patient/prescriptions/', views.patient_prescriptions, name='patient_prescriptions'),
    path('doctor/appointments/', views.doctor_appointments, name='doctor_appointments'),
    path('prescription/create/<int:appointment_id>/', views.create_prescription, name='create_prescription'),
    path('prescription/view/<str:qr_code_signature>/', views.prescription_detail, name='prescription_detail'),
    
    path('messages/', views.messages_inbox, name='messages_inbox'),
]
