from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Patient, Doctor, DoctorSlot, Appointment, MedicalRecord, Prescription, Message

class PatientRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label="Prénom")
    last_name = forms.CharField(max_length=30, required=True, label="Nom de famille")
    email = forms.EmailField(required=True, label="Adresse Email")
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label="Date de naissance"
    )
    gender = forms.ChoiceField(
        choices=Patient.GENDER_CHOICES,
        label="Genre"
    )
    phone = forms.CharField(max_length=20, label="Numéro de Téléphone")
    address = forms.CharField(max_length=255, label="Adresse (Ville / Quartier)")
    blood_type = forms.ChoiceField(
        choices=Patient.BLOOD_CHOICES,
        required=False,
        label="Groupe Sanguin"
    )
    allergies = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        label="Allergies (si applicables)"
    )
    medical_history = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="Antécédents médicaux"
    )
    emergency_contact = forms.CharField(
        max_length=150,
        required=False,
        label="Contact d'urgence (Nom & Téléphone)"
    )

    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Patient.objects.create(
                user=user,
                date_of_birth=self.cleaned_data['date_of_birth'],
                gender=self.cleaned_data['gender'],
                phone=self.cleaned_data['phone'],
                address=self.cleaned_data['address'],
                blood_type=self.cleaned_data['blood_type'],
                allergies=self.cleaned_data['allergies'],
                medical_history=self.cleaned_data['medical_history'],
                emergency_contact=self.cleaned_data['emergency_contact']
            )
        return user


class DoctorRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label="Prénom")
    last_name = forms.CharField(max_length=30, required=True, label="Nom de famille")
    email = forms.EmailField(required=True, label="Adresse Email")
    specialty = forms.CharField(max_length=100, label="Spécialité Médicale")
    phone = forms.CharField(max_length=20, label="Numéro de Téléphone Professionnel")
    hospital_clinic = forms.CharField(
        max_length=150,
        initial="CHU Bogodogo",
        label="Structure de Santé d'affectation"
    )
    bio = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False,
        label="Biographie / Présentation succincte"
    )

    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Doctor.objects.create(
                user=user,
                specialty=self.cleaned_data['specialty'],
                phone=self.cleaned_data['phone'],
                hospital_clinic=self.cleaned_data['hospital_clinic'],
                bio=self.cleaned_data['bio']
            )
        return user


class DoctorSlotForm(forms.ModelForm):
    class Meta:
        model = DoctorSlot
        fields = ['date', 'start_time', 'end_time']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        }


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['slot', 'reason']
        labels = {
            'slot': 'Créneau disponible',
            'reason': 'Motif de la consultation',
        }
        widgets = {
            'reason': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Veuillez décrire vos symptômes...'}),
        }

    def __init__(self, *args, **kwargs):
        doctor = kwargs.pop('doctor', None)
        super().__init__(*args, **kwargs)
        if doctor:
            self.fields['slot'].queryset = DoctorSlot.objects.filter(doctor=doctor, is_booked=False).order_by('date', 'start_time')
            self.fields['slot'].label_from_instance = lambda obj: f"{obj.date} de {obj.start_time.strftime('%H:%M')} à {obj.end_time.strftime('%H:%M')}"


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ['diagnosis', 'treatment_plan', 'vitals_bp', 'vitals_temp', 'vitals_weight', 'lab_requests', 'imaging_requests', 'lab_results', 'notes']
        labels = {
            'diagnosis': 'Diagnostic',
            'treatment_plan': 'Plan de traitement',
            'vitals_bp': 'Tension Artérielle (ex: 12/8)',
            'vitals_temp': 'Température (°C)',
            'vitals_weight': 'Poids (kg)',
            'lab_requests': 'Demandes de Laboratoire',
            'imaging_requests': "Demandes d'Imagerie (Radio, Écho, Scanner...)",
            'lab_results': "Résultats d'examens (Labo / Imagerie)",
            'notes': 'Notes cliniques additionnelles',
        }
        widgets = {
            'diagnosis': forms.Textarea(attrs={'rows': 3}),
            'treatment_plan': forms.Textarea(attrs={'rows': 3}),
            'lab_requests': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Ex: NFS, Glycémie, CRP...'}),
            'imaging_requests': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Ex: Radio thorax, Échographie abdominale...'}),
            'lab_results': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Saisir les résultats reçus...'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['medications', 'instructions']
        labels = {
            'medications': 'Médicaments prescrits & Posologie',
            'instructions': 'Conseils d\'usage',
        }
        widgets = {
            'medications': forms.Textarea(attrs={'rows': 5}),
            'instructions': forms.Textarea(attrs={'rows': 3}),
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['receiver', 'body']
        labels = {
            'receiver': 'Destinataire',
            'body': 'Votre message',
        }
        widgets = {
            'body': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Écrivez ici...'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            if hasattr(user, 'doctor_profile'):
                patient_users = User.objects.filter(patient_profile__isnull=False)
                self.fields['receiver'].queryset = patient_users
                self.fields['receiver'].label_from_instance = lambda obj: f"Patient: {obj.first_name} {obj.last_name}"
            elif hasattr(user, 'patient_profile'):
                doctor_users = User.objects.filter(doctor_profile__isnull=False)
                self.fields['receiver'].queryset = doctor_users
                self.fields['receiver'].label_from_instance = lambda obj: f"Dr. {obj.first_name} {obj.last_name} ({obj.doctor_profile.specialty})"
