from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.utils.text import slugify
from django.db.models import Q
from django.contrib.auth.models import User
from datetime import date

from .models import Doctor, Patient, DoctorSlot, Appointment, MedicalRecord, Prescription, Message, PublicHealthArticle, Notification
from .forms import PatientRegisterForm, DoctorRegisterForm, DoctorSlotForm, AppointmentForm, MedicalRecordForm, PrescriptionForm, MessageForm

def create_notification(user, message, link=""):
    Notification.objects.create(user=user, message=message, link=link)

# --- PUBLIC PAGES ---
def home(request):
    urgent_alerts = PublicHealthArticle.objects.filter(is_urgent=True)[:3]
    all_articles = PublicHealthArticle.objects.all()[:6]
    context = {
        'urgent_alerts': urgent_alerts,
        'all_articles': all_articles,
        'stats': {'doctors': Doctor.objects.count() + 12, 'patients': Patient.objects.count() + 185, 'consultations': Appointment.objects.filter(status='COMPLETED').count() + 340}
    }
    return render(request, 'core/home.html', context)

def article_detail(request, slug):
    article = get_object_or_404(PublicHealthArticle, slug=slug)
    related = PublicHealthArticle.objects.exclude(id=article.id)[:3]
    return render(request, 'core/article_detail.html', {'article': article, 'related_articles': related})

# --- REGISTRATION ---
def register_patient(request):
    if request.user.is_authenticated: return redirect('dashboard')
    if request.method == 'POST':
        form = PatientRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"Compte patient créé, bienvenue {user.first_name} !")
            return redirect('dashboard')
    else: form = PatientRegisterForm()
    return render(request, 'registration/register_patient.html', {'form': form})

def register_doctor(request):
    if request.user.is_authenticated: return redirect('dashboard')
    if request.method == 'POST':
        form = DoctorRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"Profil médecin créé, Dr. {user.last_name} !")
            return redirect('dashboard')
    else: form = DoctorRegisterForm()
    return render(request, 'registration/register_doctor.html', {'form': form})

# --- DASHBOARDS ---
@login_required
def dashboard(request):
    if hasattr(request.user, 'doctor_profile'): return redirect('doctor_dashboard')
    elif hasattr(request.user, 'patient_profile'): return redirect('patient_dashboard')
    else: return redirect('admin_dashboard')

@login_required
def patient_dashboard(request):
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    patient = request.user.patient_profile
    appointments = Appointment.objects.filter(patient=patient).select_related('slot')
    base_notifs = Notification.objects.filter(user=request.user)
    notifications = base_notifs.order_by('-created_at')[:5]
    
    context = {
        'patient': patient,
        'upcoming_appointment': appointments.filter(slot__date__gte=date.today(), status='CONFIRMED').order_by('slot__date', 'slot__start_time').first(),
        'notifications': notifications,
        'unread_notifs': base_notifs.filter(is_read=False).count(),
    }
    return render(request, 'core/patient_dashboard.html', context)

@login_required
def doctor_dashboard(request):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    doctor = request.user.doctor_profile
    appointments = Appointment.objects.filter(doctor=doctor).select_related('slot')
    base_notifs = Notification.objects.filter(user=request.user)
    notifications = base_notifs.order_by('-created_at')[:5]

    context = {
        'doctor': doctor,
        'pending_appointments': appointments.filter(status='PENDING', slot__date__gte=date.today()),
        'today_count': appointments.filter(slot__date=date.today()).exclude(status='CANCELLED').count(),
        'upcoming_count': appointments.filter(status='CONFIRMED', slot__date__gt=date.today()).count(),
        'completed_count': appointments.filter(status='COMPLETED').count(),
        'notifications': notifications,
        'unread_notifs': base_notifs.filter(is_read=False).count(),
    }
    return render(request, 'core/doctor_dashboard.html', context)

@login_required
def admin_dashboard(request):
    if not request.user.is_staff: return redirect('home')
    context = {
        'total_doctors': Doctor.objects.count(),
        'total_patients': Patient.objects.count(),
        'total_appointments': Appointment.objects.count(),
        'recent_users': User.objects.all().order_by('-date_joined')[:10]
    }
    return render(request, 'core/admin_dashboard.html', context)

# --- DOCTOR SLOTS MANAGEMENT ---
@login_required
def manage_doctor_slots(request):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    doctor = request.user.doctor_profile
    
    if request.method == 'POST':
        form = DoctorSlotForm(request.POST)
        if form.is_valid():
            slot = form.save(commit=False)
            slot.doctor = doctor
            slot.save()
            messages.success(request, "Créneau ajouté avec succès.")
            return redirect('manage_doctor_slots')
    else:
        form = DoctorSlotForm()

    slots = DoctorSlot.objects.filter(doctor=doctor, date__gte=date.today()).order_by('date', 'start_time')
    return render(request, 'core/manage_slots.html', {'form': form, 'slots': slots})

# --- APPOINTMENT FLOW ---
@login_required
def book_appointment_doctors(request):
    """Etape 1: Liste des docteurs"""
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    doctors = Doctor.objects.filter(is_active_doctor=True)
    return render(request, 'core/book_appointment_doctors.html', {'doctors': doctors})

@login_required
def book_appointment(request, doctor_id):
    """Etape 2: Choix du créneau pour un docteur précis"""
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    doctor = get_object_or_404(Doctor, id=doctor_id)
    patient = request.user.patient_profile

    if request.method == 'POST':
        form = AppointmentForm(request.POST, doctor=doctor)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = patient
            appointment.doctor = doctor
            appointment.save()
            
            # Marquer le créneau comme réservé
            slot = appointment.slot
            slot.is_booked = True
            slot.save()
            
            # Notifier le docteur
            create_notification(doctor.user, f"Nouvelle demande de RDV de {patient} le {slot.date}.")
            
            messages.success(request, "Demande de rendez-vous enregistrée.")
            return redirect('patient_dashboard')
    else:
        form = AppointmentForm(doctor=doctor)

    return render(request, 'core/book_appointment.html', {'form': form, 'doctor': doctor})

@login_required
def change_appointment_status(request, pk, status):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user.doctor_profile)
    
    if status in ['CONFIRMED', 'CANCELLED', 'COMPLETED']:
        appointment.status = status
        appointment.save()
        
        if status == 'CANCELLED':
            appointment.slot.is_booked = False
            appointment.slot.save()
            create_notification(appointment.patient.user, f"Votre RDV du {appointment.slot.date} a été annulé.")
        elif status == 'CONFIRMED':
            create_notification(appointment.patient.user, f"Votre RDV du {appointment.slot.date} a été confirmé.")
            
        messages.success(request, f"Statut mis à jour : {appointment.get_status_display()}.")
    return redirect('doctor_dashboard')

# --- CLINICAL ACTIONS ---
@login_required
def add_medical_record(request, patient_id):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    patient = get_object_or_404(Patient, id=patient_id)
    if request.method == 'POST':
        form = MedicalRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.doctor = request.user.doctor_profile
            record.patient = patient
            record.save()
            create_notification(patient.user, f"Un nouveau diagnostic a été ajouté à votre dossier par Dr. {record.doctor.user.last_name}.")
            messages.success(request, "Dossier médical mis à jour.")
            return redirect('doctor_dashboard')
    else: form = MedicalRecordForm()
    return render(request, 'core/add_medical_record.html', {'form': form, 'patient': patient})

@login_required
def create_prescription(request, appointment_id):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    appointment = get_object_or_404(Appointment, id=appointment_id, doctor=request.user.doctor_profile)
    if hasattr(appointment, 'prescription'): return redirect('prescription_detail', qr_code_signature=appointment.prescription.qr_code_signature)

    if request.method == 'POST':
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.doctor = request.user.doctor_profile
            prescription.patient = appointment.patient
            prescription.appointment = appointment
            prescription.save()
            
            appointment.status = 'COMPLETED'
            appointment.save()
            
            create_notification(appointment.patient.user, "Une nouvelle ordonnance électronique est disponible.")
            messages.success(request, "Ordonnance signée et enregistrée.")
            return redirect('prescription_detail', qr_code_signature=prescription.qr_code_signature)
    else: form = PrescriptionForm()
    return render(request, 'core/create_prescription.html', {'form': form, 'appointment': appointment, 'patient': appointment.patient})

def prescription_detail(request, qr_code_signature):
    prescription = get_object_or_404(Prescription, qr_code_signature=qr_code_signature)
    return render(request, 'core/prescription_detail.html', {'prescription': prescription})

# --- SUB-PAGES FOR SIDEBAR NAV ---
@login_required
def patient_appointments(request):
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    appointments = Appointment.objects.filter(patient=request.user.patient_profile).select_related('slot')
    context = {
        'upcoming_appointments': appointments.filter(slot__date__gte=date.today()).exclude(status='CANCELLED').order_by('slot__date', 'slot__start_time'),
        'past_appointments': appointments.filter(Q(slot__date__lt=date.today()) | Q(status='COMPLETED')).order_by('-slot__date')
    }
    return render(request, 'core/patient_appointments.html', context)

@login_required
def patient_records(request):
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    context = {'medical_records': MedicalRecord.objects.filter(patient=request.user.patient_profile).order_by('-date')}
    return render(request, 'core/patient_records.html', context)

@login_required
def patient_prescriptions(request):
    if not hasattr(request.user, 'patient_profile'): return redirect('dashboard')
    context = {'prescriptions': Prescription.objects.filter(patient=request.user.patient_profile).order_by('-date_prescribed')}
    return render(request, 'core/patient_prescriptions.html', context)

@login_required
def doctor_appointments(request):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    appointments = Appointment.objects.filter(doctor=request.user.doctor_profile).select_related('slot')
    context = {
        'today_appointments': appointments.filter(slot__date=date.today()).exclude(status='CANCELLED').order_by('slot__start_time'),
        'upcoming_appointments': appointments.filter(status='CONFIRMED', slot__date__gt=date.today()).order_by('slot__date', 'slot__start_time'),
        'past_appointments': appointments.filter(status='COMPLETED').order_by('-slot__date')
    }
    return render(request, 'core/doctor_appointments.html', context)

# --- PATIENT HISTORY FOR DOCTOR ---
@login_required
def patient_history(request, patient_id):
    if not hasattr(request.user, 'doctor_profile'): return redirect('dashboard')
    patient = get_object_or_404(Patient, id=patient_id)
    records = MedicalRecord.objects.filter(patient=patient).order_by('-date')
    prescriptions = Prescription.objects.filter(patient=patient).order_by('-date_prescribed')
    # Detect if there is an active appointment today for action buttons
    today_appointment = Appointment.objects.filter(
        patient=patient, doctor=request.user.doctor_profile,
        slot__date=date.today(), status__in=['CONFIRMED', 'COMPLETED']
    ).select_related('slot').first()
    return render(request, 'core/patient_history.html', {
        'patient_obj': patient, 
        'medical_records': records, 
        'prescriptions': prescriptions,
        'today_appointment': today_appointment,
    })

# --- MESSAGING ---
@login_required
def messages_inbox(request):
    """Vue Chat (Messagerie instantanée)"""
    users_chatted = User.objects.filter(
        Q(sent_messages__receiver=request.user) | Q(received_messages__sender=request.user)
    ).distinct()

    chat_user_id = request.GET.get('user_id')
    chat_history = []
    active_chat_user = None

    if chat_user_id:
        active_chat_user = get_object_or_404(User, id=chat_user_id)
        chat_history = Message.objects.filter(
            (Q(sender=request.user) & Q(receiver=active_chat_user)) |
            (Q(sender=active_chat_user) & Q(receiver=request.user))
        ).order_by('timestamp')
        
        # Mark as read
        chat_history.filter(receiver=request.user).update(is_read=True)

    if request.method == 'POST':
        form = MessageForm(request.POST, user=request.user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            msg.save()
            create_notification(msg.receiver, f"Nouveau message de {request.user.first_name} {request.user.last_name}")
            return redirect(f"/messages/?user_id={msg.receiver.id}")
    else:
        form = MessageForm(user=request.user)
        if active_chat_user:
            form.initial['receiver'] = active_chat_user.id

    context = {
        'users_chatted': users_chatted,
        'chat_history': chat_history,
        'active_chat_user': active_chat_user,
        'form': form,
    }
    return render(request, 'core/messages.html', context)
