from django.db import models
from django.contrib.auth.models import User

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    name = models.CharField(max_length=200)
    contact_number = models.CharField(max_length=15, blank=True, null=True)

    def __str__(self):
        return f"Dr. {self.name}"

class Patient(models.Model):
    # Core Details - Updated Models
    full_name = models.CharField(max_length=200)
    gender = models.CharField(max_length=20, choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    dob = models.DateField()
    age = models.IntegerField()
    address = models.TextField()
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    
    # Medical Details
    condition = models.CharField(max_length=50, choices=[('Bedridden', 'Bedridden'), ('Not Bedridden', 'Not Bedridden')])
    disease = models.CharField(max_length=200)
    
    # Status
    is_expired = models.BooleanField(default=False)
    current_status = models.CharField(max_length=50, default='Stable', choices=[('Stable', 'Stable'), ('Moderate', 'Moderate'), ('Severe', 'Severe')])
    
    # Vitals (Latest)
    latest_bp = models.CharField(max_length=20, blank=True, null=True)
    latest_sugar = models.CharField(max_length=20, blank=True, null=True)
    latest_pulse = models.CharField(max_length=20, blank=True, null=True)

    # Registration Info
    registration_date = models.DateField(auto_now_add=True)
    
    # Guardian / Contact
    guardian_name = models.CharField(max_length=200)
    guardian_phone = models.CharField(max_length=15)
    relative_name = models.CharField(max_length=200, blank=True, null=True, help_text="Relative staying with patient")
    
    # User / Auth
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='patient_profile')
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)
    approval_status = models.CharField(max_length=20, default='Pending', choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')])

    # Assigned Doctor
    assigned_doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, blank=True, related_name='patients')
    doctor_suggestions = models.TextField(blank=True, null=True, help_text="Doctor's medication/prescription suggestions")
    doctor_suggestions_updated_at = models.DateTimeField(blank=True, null=True, help_text="When the suggestions were last updated")
    doctor_suggested_date = models.DateField(blank=True, null=True, help_text="Doctor's suggested date for next visit")
    has_doctor_update = models.BooleanField(default=False, help_text="Flag for Head Nurse notification")

    # AI Analysis Cache
    ai_general_summary = models.TextField(blank=True, null=True)
    ai_image_analysis = models.TextField(blank=True, null=True)
    ai_trend_analysis = models.TextField(blank=True, null=True)
    ai_medications = models.TextField(blank=True, null=True) # JSON String
    ai_summary_generated_at = models.DateTimeField(blank=True, null=True)

class VisitRequest(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='visit_requests')
    request_date = models.DateField(auto_now_add=True) # Date request was made
    requested_date = models.DateField(null=True, blank=True) # Date patient wants the visit
    reason = models.TextField()
    is_approved = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    head_nurse_notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Visit Request from {self.patient.full_name} for {self.requested_date}"

class MaterialRequest(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='material_requests')
    request_date = models.DateField(auto_now_add=True)
    material_name = models.CharField(max_length=200)
    quantity = models.IntegerField(default=1)
    reason = models.TextField(blank=True, null=True)
    is_approved = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    head_nurse_notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Material Request: {self.material_name} ({self.quantity}) - {self.patient.full_name}"

    def __str__(self):
        return f"{self.id} - {self.full_name}"

class Visit(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='visits')
    
    # Scheduling & Timing
    scheduled_date = models.DateField(null=True, blank=True)
    visit_date = models.DateField(null=True, blank=True) # Actual date of visit
    time_spent = models.CharField(max_length=50, blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    
    # Details
    service_performed = models.TextField(blank=True, null=True)
    condition_assessment = models.CharField(max_length=50, blank=True, null=True, choices=[('Stable', 'Stable'), ('Moderate', 'Moderate'), ('Severe', 'Severe')])
    
    # Vitals
    bp = models.CharField(max_length=20, blank=True, null=True)
    sugar = models.CharField(max_length=20, blank=True, null=True)
    pulse = models.CharField(max_length=20, blank=True, null=True)
    
    # Bilingual Voice Data
    symptoms_malayalam = models.TextField(blank=True, null=True)
    symptoms_english = models.TextField(blank=True, null=True)
    notes_malayalam = models.TextField(blank=True, null=True)
    notes_english = models.TextField(blank=True, null=True)
    service_malayalam = models.TextField(blank=True, null=True)
    service_english = models.TextField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        # Auto-update patient status based on visit assessment
        super().save(*args, **kwargs)
        if self.condition_assessment:
            # Update current_status (Clinical Status), NOT condition (Mobility)
            # Normalize Active -> Stable just in case
            status = self.condition_assessment
            if status == 'Active':
                status = 'Stable'
            
            self.patient.current_status = status
            self.patient.save()
            
        # Update Latest Vitals
        if self.bp or self.sugar or self.pulse:
            if self.bp: self.patient.latest_bp = self.bp
            if self.sugar: self.patient.latest_sugar = self.sugar
            if self.pulse: self.patient.latest_pulse = self.pulse
            self.patient.save()


class AppSettings(models.Model):
    openai_api_key = models.CharField(max_length=255, blank=True, null=True)
    gemini_api_key = models.CharField(max_length=255, blank=True, null=True)
    ollama_api_url = models.CharField(max_length=255, default='http://127.0.0.1:11434', help_text="URL of the local Ollama instance")
    ollama_model = models.CharField(max_length=100, default='alibayram/medgemma:latest', help_text="The Ollama model to use (e.g., alibayram/medgemma:latest)")
    ai_provider = models.CharField(max_length=50, default='OPENAI', choices=[('OPENAI', 'OpenAI'), ('GEMINI', 'Gemini'), ('OLLAMA', 'Ollama')])

    def save(self, *args, **kwargs):
        # Ensure singleton
        if not self.pk and AppSettings.objects.exists():
            raise ValidationError('There is already an active settings instance')
        return super(AppSettings, self).save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

class MaterialAllocation(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='allocations')
    material_name = models.CharField(max_length=200)
    inventory_item = models.ForeignKey('Inventory', on_delete=models.SET_NULL, null=True, blank=True)
    allocation_date = models.DateField()
    is_returnable = models.BooleanField(default=False)
    return_date = models.DateField(null=True, blank=True)
    is_damaged = models.BooleanField(default=False)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.material_name} for {self.patient.full_name}"

class Inventory(models.Model):
    item_name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=[('Government', 'Government'), ('Sponsorship', 'Sponsorship')])
    count = models.IntegerField(default=0)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.item_name} ({self.category})"

class VisitImage(models.Model):
    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='visit_images/')
    image_type = models.CharField(max_length=50, choices=[
        ('X-Ray', 'X-Ray'), 
        ('Lab Report', 'Lab Report'), 
        ('Prescription', 'Prescription'), 
        ('Wound', 'Wound'),
        ('Other', 'Other')
    ])
    summary = models.TextField(blank=True, null=True) # AI Summary
    nurse_summary = models.TextField(blank=True, null=True) # Head Nurse Manual Summary
    doctor_summary = models.TextField(blank=True, null=True) # Assigned Doctor Corrections/Suggestions
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.image_type} for Visit {self.visit.id}"
