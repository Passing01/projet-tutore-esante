from django.db import models
from django.contrib.auth.models import User
import uuid

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    specialty = models.CharField(max_length=100, verbose_name="Spécialité")
    phone = models.CharField(max_length=20, verbose_name="Téléphone")
    hospital_clinic = models.CharField(max_length=150, verbose_name="Structure de Santé", default="CHU Bogodogo")
    bio = models.TextField(blank=True, verbose_name="Biographie / Présentation")
    profile_picture = models.ImageField(upload_to='doctors/', blank=True, null=True, verbose_name="Photo de profil")
    is_active_doctor = models.BooleanField(default=True, verbose_name="Actif")

    def __str__(self):
        return f"Dr. {self.user.first_name} {self.user.last_name} ({self.specialty})"

class Patient(models.Model):
    GENDER_CHOICES = [('M', 'Masculin'), ('F', 'Féminin')]
    BLOOD_CHOICES = [('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'), ('AB+', 'AB+'), ('AB-', 'AB-'), ('O+', 'O+'), ('O-', 'O-')]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile')
    date_of_birth = models.DateField(verbose_name="Date de naissance")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name="Genre")
    phone = models.CharField(max_length=20, verbose_name="Téléphone")
    address = models.CharField(max_length=255, verbose_name="Adresse")
    blood_type = models.CharField(max_length=3, choices=BLOOD_CHOICES, blank=True, null=True)
    allergies = models.TextField(blank=True)
    medical_history = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"

class DoctorSlot(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='slots')
    date = models.DateField(verbose_name="Date")
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    is_booked = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.date} ({self.start_time} - {self.end_time})"
    
    class Meta:
        ordering = ['date', 'start_time']

class Appointment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('CONFIRMED', 'Confirmé'),
        ('COMPLETED', 'Effectué'),
        ('CANCELLED', 'Annulé'),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments')
    slot = models.OneToOneField(DoctorSlot, on_delete=models.SET_NULL, null=True, related_name='appointment')
    reason = models.TextField(verbose_name="Motif de consultation")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING', verbose_name="Statut")
    doctor_notes = models.TextField(blank=True, verbose_name="Notes médicales")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rdv de {self.patient} avec {self.doctor}"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medical_records')
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='written_records')
    date = models.DateField(auto_now_add=True)
    diagnosis = models.TextField(verbose_name="Diagnostic")
    treatment_plan = models.TextField(verbose_name="Plan de traitement")
    vitals_bp = models.CharField(max_length=20, blank=True)
    vitals_temp = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True)
    vitals_weight = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    lab_requests = models.TextField(blank=True, verbose_name="Demandes de Laboratoire")
    imaging_requests = models.TextField(blank=True, verbose_name="Demandes d'Imagerie")
    lab_results = models.TextField(blank=True, verbose_name="Résultats d'examens")
    notes = models.TextField(blank=True)

class Prescription(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.SET_NULL, null=True, blank=True, related_name='prescription')
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='prescriptions')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='prescriptions')
    date_prescribed = models.DateField(auto_now_add=True)
    medications = models.TextField()
    instructions = models.TextField(blank=True)
    qr_code_signature = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_dispensed = models.BooleanField(default=False)

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    body = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    link = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

class PublicHealthArticle(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    category = models.CharField(max_length=20)
    summary = models.TextField()
    content = models.TextField()
    published_date = models.DateField(auto_now_add=True)
    image_url = models.URLField(blank=True, null=True)
    author = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, blank=True)
    is_urgent = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
