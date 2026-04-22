from django.db import models
from django.conf import settings
from datetime import datetime, date

class FacultyProfile(models.Model):
    SALUTATION_CHOICES = (
        ('Prof', 'Prof.'),
        ('Dr', 'Dr.'),
        ('Mr', 'Mr.'),
        ('Ms', 'Ms.'),
    )
    
    DESIGNATION_CHOICES = (
        ('AP', 'Assistant Professor'),
        ('ASSOC', 'Associate Professor'),
        ('P', 'Professor'),
        ('TF', 'Teaching Fellow'),
        ('VP', 'Visiting Professor'),
        ('POP', 'Professor of Practice'),
        ('EP', 'Emeritus Professor'),
        ('OTHER', 'Others'),
    )
    
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='faculty_profile')
    
    # Personal Information
    emp_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    salutation = models.CharField(max_length=10, choices=SALUTATION_CHOICES, default='Prof')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    age = models.IntegerField(blank=True, null=True, editable=False)
    mobile = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    
    # Academic/Professional Information
    designation = models.CharField(max_length=50, choices=DESIGNATION_CHOICES, default='AP')
    designation_other = models.CharField(max_length=100, blank=True, null=True, help_text="If designation is 'Others', specify here")
    
    from students.models import StudentProfile
    department = models.CharField(max_length=50, choices=StudentProfile.DEPARTMENT_CHOICES, default='CSE')
    date_of_joining = models.DateField(blank=True, null=True)
    previous_experience_years = models.IntegerField(default=0, help_text="Years of experience before joining")
    total_years_of_experience = models.IntegerField(blank=True, null=True, editable=False)
    
    # Skills and Expertise
    expertise = models.TextField(help_text="Comma separated subject expertise", blank=True)
    # capacity field removed in favor of Global FacultyQuota
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    
    def calculate_age(self):
        """Calculate age from date of birth"""
        if self.date_of_birth:
            today = date.today()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None
    
    def calculate_years_of_experience(self):
        """Calculate total years of experience from date of joining + previous experience"""
        if self.date_of_joining:
            today = date.today()
            years_since_joining = today.year - self.date_of_joining.year - ((today.month, today.day) < (self.date_of_joining.month, self.date_of_joining.day))
            return years_since_joining + self.previous_experience_years
        return self.previous_experience_years
    
    def save(self, *args, **kwargs):
        """Auto-calculate age and years of experience on save"""
        self.age = self.calculate_age()
        self.total_years_of_experience = self.calculate_years_of_experience()
        super().save(*args, **kwargs)

    @property
    def pending_requests_count(self):
        """Count of guide requests with status 'requested'"""
        return self.guide_requests.filter(status='requested').count()

    @property
    def pending_proposals_count(self):
        """Count of guided projects with status 'pending'"""
        return self.projects_guided.filter(status='pending').count()

    def __str__(self):
        return f"{self.salutation} {self.user.first_name} {self.user.last_name}"
