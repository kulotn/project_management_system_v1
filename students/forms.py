from django import forms
from .models import StudentProfile
import datetime

class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['register_no', 'father_name', 'mother_name', 'nationality', 'mother_tongue', 
                  'community', 'caste', 'gender', 'date_of_birth', 'mobile_number', 'address',
                  'program', 'degree', 'branch', 'department', 'batch', 'section', 'study_mode', 'year_of_admission', 'profile_pic']
        widgets = {
            'register_no': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'father_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Father\'s Full Name'}),
            'mother_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mother\'s Full Name'}),
            'nationality': forms.Select(attrs={'class': 'form-control'}),
            'mother_tongue': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Tamil, English, Hindi'}),
            'community': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Community'}),
            'caste': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Caste'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'mobile_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number', 'pattern': '[0-9]{10}'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Street Address (Optional)'}),
            'program': forms.Select(attrs={'class': 'form-select', 'id': 'id_program'}),
            'degree': forms.Select(attrs={'class': 'form-select', 'id': 'id_degree'}),
            'branch': forms.Select(attrs={'class': 'form-select', 'id': 'id_branch'}),
            'department': forms.Select(attrs={'class': 'form-select', 'id': 'id_department'}),
            'batch': forms.Select(attrs={'class': 'form-select', 'id': 'id_batch'}),
            'section': forms.Select(attrs={'class': 'form-select', 'id': 'id_section'}),
            'study_mode': forms.Select(attrs={'class': 'form-select', 'id': 'id_study_mode'}),
            'year_of_admission': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 2024', 'min': '2000', 'max': datetime.datetime.now().year}),
            'profile_pic': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import StudentProfile
        self.fields['program'].choices = [('', '--- Select Program ---')] + list(StudentProfile.PROGRAM_CHOICES)
        self.fields['study_mode'].choices = [('', '--- Select Mode ---')] + list(StudentProfile.MODE_CHOICES)
        self.fields['department'].choices = [('', '--- Select Dept ---')] + list(StudentProfile.DEPARTMENT_CHOICES)
        
        # Populate relative choices to satisfy Django's validation while keeping JS cascading logic
        all_degrees = list(StudentProfile.DEGREE_UG_CHOICES) + list(StudentProfile.DEGREE_PG_CHOICES)
        self.fields['degree'].choices = [('', '--- Select Degree ---')] + all_degrees
        self.fields['branch'].choices = [('', '--- Select Branch ---')] + list(StudentProfile.BRANCH_CHOICES)
        
        batches = ['2021-2025', '2022-2026', '2023-2027', '2024-2028', '2025-2029']
        self.fields['batch'].choices = [('', '--- Select Batch ---')] + [(b, b) for b in batches]
        
        self.fields['section'].choices = [('', '--- Select Section/Batch ---')] + list(StudentProfile.SECTION_CHOICES)
    
    def clean_mobile_number(self):
        mobile = self.cleaned_data.get('mobile_number')
        if mobile and len(mobile) != 10:
            raise forms.ValidationError("Mobile number must be exactly 10 digits.")
        return mobile
    
    def clean_year_of_admission(self):
        year = self.cleaned_data.get('year_of_admission')
        if year and (year < 2000 or year > datetime.datetime.now().year):
            raise forms.ValidationError(f"Year of admission must be between 2000 and {datetime.datetime.now().year}.")
        return year
