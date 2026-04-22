from django.db import models
from django.conf import settings

class StudentProfile(models.Model):
    PROGRAM_CHOICES = (
        ('UG', 'Undergraduate'),
        ('PG', 'Postgraduate'),
    )
    
    DEGREE_UG_CHOICES = (
        ('B.E', 'B.E'),
        ('B.Tech', 'B.Tech'),
    )
    
    DEGREE_PG_CHOICES = (
        ('M.Tech', 'M.Tech'),
        ('M.E', 'M.E'),
        ('MCA', 'MCA'),
        ('MSc', 'MSc'),
    )

    MODE_CHOICES = (
        ('REGULAR', 'Regular'),
        ('SS', 'Self-Supporting'),
    )

    SECTION_CHOICES = (
        ('1', 'Batch 1'),
        ('2', 'Batch 2'),
        ('A', 'Section A'),
        ('B', 'Section B'),
        ('C', 'Section C'),
    )
    
    BRANCH_CHOICES = (
        # UG - B.Tech
        ('IT', 'Information Technology'),
        ('AI&DS', 'Artificial Intelligence & Data Science'), # Also for M.Tech/M.E
        
        # PG - MCA (As requested: "branch regular and Self-supporting")
        ('MCA-REG', 'MCA Regular'), 
        ('MCA-SS', 'MCA Self-Supporting'),
        
        # PG - M.E / M.Tech
        ('CSE', 'Computer Science & Engineering'),
        ('ECE', 'Electronics & Communication Engineering'),
        ('ME', 'Mechanical Engineering'),
        ('CE', 'Civil Engineering'),
        ('EEE', 'Electrical & Electronics Engineering'),
        ('BE', 'Biomedical Engineering'),
        ('AE', 'Aerospace Engineering'),
        ('CH', 'Chemical Engineering'),
        ('PE', 'Production Engineering'),
        ('Data Science', 'Data Science'),
    )
    
    DEPARTMENT_CHOICES = (
        ('IST', 'Information Science and Technology'),
        ('CSE', 'Computer Science & Engineering'),
        ('ECE', 'Electronics & Communication Engineering'),
        ('ME', 'Mechanical Engineering'),
        ('CE', 'Civil Engineering'),
        ('EEE', 'Electrical & Electronics Engineering'),
        ('BE', 'Biomedical Engineering'),
        ('AE', 'Aerospace Engineering'),
        ('CH', 'Chemical Engineering'),
        ('PE', 'Production Engineering'),
    )
    
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    COUNTRIES = (
        ('IN', 'India'),
        ('US', 'United States'),
        ('UK', 'United Kingdom'),
        ('CA', 'Canada'),
        ('AU', 'Australia'),
        ('NZ', 'New Zealand'),
        ('SG', 'Singapore'),
        ('MY', 'Malaysia'),
        ('PK', 'Pakistan'),
        ('BD', 'Bangladesh'),
        ('LK', 'Sri Lanka'),
        ('AF', 'Afghanistan'),
        ('IR', 'Iran'),
        ('NP', 'Nepal'),
        ('BT', 'Bhutan'),
        ('MM', 'Myanmar'),
        ('TH', 'Thailand'),
        ('VN', 'Vietnam'),
        ('ID', 'Indonesia'),
        ('PH', 'Philippines'),
        ('JP', 'Japan'),
        ('CN', 'China'),
        ('KR', 'South Korea'),
        ('DE', 'Germany'),
        ('FR', 'France'),
        ('IT', 'Italy'),
        ('ES', 'Spain'),
        ('NL', 'Netherlands'),
        ('SE', 'Sweden'),
        ('CH', 'Switzerland'),
        ('AE', 'United Arab Emirates'),
        ('SA', 'Saudi Arabia'),
        ('QA', 'Qatar'),
        ('ZA', 'South Africa'),
        ('EG', 'Egypt'),
        ('NG', 'Nigeria'),
        ('BZ', 'Brazil'),
        ('MX', 'Mexico'),
        ('AR', 'Argentina'),
    )
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile')
    register_no = models.CharField(max_length=20, unique=True, null=True, blank=True)
    
    # Personal Information
    father_name = models.CharField(max_length=100, blank=True, null=True)
    mother_name = models.CharField(max_length=100, blank=True, null=True)
    nationality = models.CharField(max_length=2, choices=COUNTRIES, default='IN')
    mother_tongue = models.CharField(max_length=50, blank=True, null=True)
    community = models.CharField(max_length=50, blank=True, null=True)
    caste = models.CharField(max_length=50, blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    mobile_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    
    # Academic Information
    program = models.CharField(max_length=10, choices=PROGRAM_CHOICES, default='UG')
    degree = models.CharField(max_length=10, blank=True, null=True)
    branch = models.CharField(max_length=50, choices=BRANCH_CHOICES, blank=True, null=True)
    department = models.CharField(max_length=50, choices=DEPARTMENT_CHOICES, default='CSE')
    batch = models.CharField(max_length=10, help_text="e.g., 2024-2028")
    section = models.CharField(max_length=5, choices=SECTION_CHOICES, default='1', help_text="Section or Batch Number")
    study_mode = models.CharField(max_length=10, choices=MODE_CHOICES, default='REGULAR')
    year_of_admission = models.IntegerField(blank=True, null=True)
    
    # Profile Picture
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.register_no})"
