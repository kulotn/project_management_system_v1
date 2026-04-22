from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User
from students.models import StudentProfile

class StudentRegistrationForm(UserCreationForm):
    department = forms.ChoiceField(choices=[('', '--- Select Dept ---')] + list(StudentProfile.DEPARTMENT_CHOICES), widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_department'}))
    program = forms.ChoiceField(choices=[('', '--- Select Program ---')] + list(StudentProfile.PROGRAM_CHOICES), widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_program'}))
    degree = forms.ChoiceField(choices=[('', '--- Select Degree ---')], widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_degree'}))
    branch = forms.ChoiceField(choices=[('', '--- Select Branch ---')], widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_branch'}))
    batch = forms.ChoiceField(choices=[('', '--- Select Batch ---')], widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_batch'}))
    section = forms.ChoiceField(choices=[('', '--- Select Section/Batch ---')], widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_section'}))
    study_mode = forms.ChoiceField(choices=[('', '--- Select Mode ---')] + list(StudentProfile.MODE_CHOICES), widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_study_mode'}))

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'department', 'program', 'degree', 'branch', 'batch', 'section', 'study_mode')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from students.models import StudentProfile
        # Populate for validation
        all_degrees = list(StudentProfile.DEGREE_UG_CHOICES) + list(StudentProfile.DEGREE_PG_CHOICES)
        self.fields['degree'].choices = [('', '--- Select Degree ---')] + all_degrees
        self.fields['branch'].choices = [('', '--- Select Branch ---')] + list(StudentProfile.BRANCH_CHOICES)
        
        batches = ['2021-2025', '2022-2026', '2023-2027', '2024-2028', '2025-2029']
        self.fields['batch'].choices = [('', '--- Select Batch ---')] + [(b, b) for b in batches]
        self.fields['section'].choices = [('', '--- Select Section/Batch ---')] + list(StudentProfile.SECTION_CHOICES)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'student'
        if commit:
            user.save()
            from students.models import StudentProfile
            StudentProfile.objects.create(
                user=user,
                department=self.cleaned_data['department'],
                program=self.cleaned_data['program'],
                degree=self.cleaned_data['degree'],
                branch=self.cleaned_data['branch'],
                batch=self.cleaned_data['batch'],
                section=self.cleaned_data['section'],
                study_mode=self.cleaned_data['study_mode']
            )
        return user

class FacultyRegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'faculty'
        if commit:
            user.save()
        return user

from .models import CoordinatorAssignment, BatchCommitteeMember

class CoordinatorAssignmentForm(forms.ModelForm):
    class Meta:
        model = CoordinatorAssignment
        fields = ['coordinator', 'program', 'degree', 'branch', 'department', 'batch', 'section', 'study_mode']
        widgets = {
            'coordinator': forms.Select(attrs={'class': 'form-select'}),
            'program': forms.Select(attrs={'class': 'form-select', 'id': 'id_program'}),
            'degree': forms.Select(attrs={'class': 'form-select', 'id': 'id_degree'}),
            'branch': forms.Select(attrs={'class': 'form-select', 'id': 'id_branch'}),
            'study_mode': forms.Select(attrs={'class': 'form-select', 'id': 'id_study_mode'}),
            'batch': forms.Select(attrs={'class': 'form-select', 'id': 'id_batch'}),
            'department': forms.Select(attrs={'class': 'form-select', 'id': 'id_department'}),
            'section': forms.Select(attrs={'class': 'form-select'}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import User
        self.fields['coordinator'].queryset = User.objects.filter(role__in=['faculty', 'coordinator', 'hod', 'admin'])
        
        from students.models import StudentProfile
        self.fields['program'].choices = [('', '--- Select Program ---')] + list(StudentProfile.PROGRAM_CHOICES)
        self.fields['study_mode'].choices = [('', '--- Select Mode ---')] + list(StudentProfile.MODE_CHOICES)
        self.fields['department'].choices = [('', '--- Select Dept ---')] + list(StudentProfile.DEPARTMENT_CHOICES)
        
        # Populate all choices server-side to ensure validation passes.
        # JS will handle the cascading visibility.
        all_degrees = list(StudentProfile.DEGREE_UG_CHOICES) + list(StudentProfile.DEGREE_PG_CHOICES)
        self.fields['degree'].choices = [('', '--- Select Degree ---')] + all_degrees
        self.fields['branch'].choices = [('', '--- Select Branch ---')] + list(StudentProfile.BRANCH_CHOICES)
        
        batches = ['2021-2025', '2022-2026', '2023-2027', '2024-2028', '2025-2029']
        self.fields['batch'].choices = [('', '--- Select Batch ---')] + [(b, b) for b in batches]
        self.fields['section'].choices = [('', '--- Select Section/Batch ---')] + list(StudentProfile.SECTION_CHOICES)


class BatchCommitteeMemberForm(forms.ModelForm):
    faculty = forms.ModelMultipleChoiceField(
        queryset=None,  # Populated in __init__
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '8'}),
        help_text="Hold Ctrl (Windows) or Command (Mac) to select multiple faculty members."
    )

    class Meta:
        model = BatchCommitteeMember
        fields = ['faculty', 'program', 'degree', 'branch', 'department', 'batch', 'section', 'study_mode']
        widgets = {
            'program': forms.Select(attrs={'class': 'form-select', 'id': 'id_program_comm'}),
            'degree': forms.Select(attrs={'class': 'form-select', 'id': 'id_degree_comm'}),
            'branch': forms.Select(attrs={'class': 'form-select', 'id': 'id_branch_comm'}),
            'study_mode': forms.Select(attrs={'class': 'form-select', 'id': 'id_study_mode_comm'}),
            'batch': forms.Select(attrs={'class': 'form-select', 'id': 'id_batch_comm'}),
            'department': forms.Select(attrs={'class': 'form-select', 'id': 'id_department_comm'}),
            'section': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from faculty.models import FacultyProfile
        self.fields['faculty'].queryset = FacultyProfile.objects.all()
        
        from students.models import StudentProfile
        self.fields['program'].choices = [('', '--- Select Program ---')] + list(StudentProfile.PROGRAM_CHOICES)
        self.fields['study_mode'].choices = [('', '--- Select Mode ---')] + list(StudentProfile.MODE_CHOICES)
        self.fields['department'].choices = [('', '--- Select Dept ---')] + list(StudentProfile.DEPARTMENT_CHOICES)
        
        all_degrees = list(StudentProfile.DEGREE_UG_CHOICES) + list(StudentProfile.DEGREE_PG_CHOICES)
        self.fields['degree'].choices = [('', '--- Select Degree ---')] + all_degrees
        self.fields['branch'].choices = [('', '--- Select Branch ---')] + list(StudentProfile.BRANCH_CHOICES)
        
        batches = ['2021-2025', '2022-2026', '2023-2027', '2024-2028', '2025-2029']
        self.fields['batch'].choices = [('', '--- Select Batch ---')] + [(b, b) for b in batches]
        self.fields['section'].choices = [('', '--- Select Section/Batch ---')] + list(StudentProfile.SECTION_CHOICES)
