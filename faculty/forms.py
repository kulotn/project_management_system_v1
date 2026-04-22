from django import forms
from .models import FacultyProfile
import datetime

class FacultyProfileForm(forms.ModelForm):
    class Meta:
        model = FacultyProfile
        fields = ['emp_id', 'salutation', 'gender', 'date_of_birth', 
                  'mobile', 'address', 'designation', 'designation_other', 
                  'department', 'date_of_joining', 'previous_experience_years', 
                  'expertise', 'profile_pic']
        widgets = {
            'emp_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employee ID'}),
            'salutation': forms.Select(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_dob', 'onchange': 'calculateAge()'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number', 'pattern': '[0-9]{10}'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Street Address'}),
            'designation': forms.Select(attrs={'class': 'form-control', 'id': 'id_designation', 'onchange': 'toggleDesignationOther()'}),
            'designation_other': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Specify designation', 'id': 'id_designation_other', 'style': 'display:none;'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'date_of_joining': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'id_doj', 'onchange': 'calculateExperience()'}),
            'previous_experience_years': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'id': 'id_prev_exp', 'onchange': 'calculateExperience()'}),
            'expertise': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Comma separated subject expertise (e.g., IoT, Machine Learning, Web Development, Database Design)'}),
            'profile_pic': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['salutation'].empty_label = None
        self.fields['gender'].empty_label = "Select Gender"
        self.fields['designation'].empty_label = None
        self.fields['department'].empty_label = "Select Department"
    
    def clean_mobile(self):
        mobile = self.cleaned_data.get('mobile')
        if mobile and len(mobile) != 10:
            raise forms.ValidationError("Mobile number must be exactly 10 digits.")
        return mobile
    
    def clean_designation_other(self):
        designation = self.cleaned_data.get('designation')
        designation_other = self.cleaned_data.get('designation_other')
        if designation == 'OTHER' and not designation_other:
            raise forms.ValidationError("Please specify the designation for 'Others'.")
        return designation_other
