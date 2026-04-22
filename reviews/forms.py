from django import forms
from .models import ReviewPhase, ReviewSubmission, CommitteeAssignment
from evaluation.models import Criteria
from students.models import StudentProfile

class ReviewPhaseForm(forms.ModelForm):
    class Meta:
        model = ReviewPhase
        fields = ['title', 'description', 'program', 'degree', 'study_mode', 'batch', 'department', 'branch', 'section', 'deadline', 'is_active', 'guide_weightage', 'committee_weightage']
        widgets = {
            'deadline': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'program': forms.Select(attrs={'class': 'form-select', 'id': 'id_program'}),
            'degree': forms.Select(attrs={'class': 'form-select', 'id': 'id_degree'}),
            'study_mode': forms.Select(attrs={'class': 'form-select', 'id': 'id_study_mode'}),
            'batch': forms.Select(attrs={'class': 'form-select', 'id': 'id_batch'}),
            'department': forms.Select(attrs={'class': 'form-select', 'id': 'id_department'}),
            'branch': forms.Select(attrs={'class': 'form-select', 'id': 'id_branch'}),
            'section': forms.Select(attrs={'class': 'form-select', 'id': 'id_section'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'guide_weightage': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'committee_weightage': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['program'].choices = [('', '--- Select Program ---')] + list(StudentProfile.PROGRAM_CHOICES)
        self.fields['study_mode'].choices = [('', '--- Select Mode ---')] + list(StudentProfile.MODE_CHOICES)
        self.fields['department'].choices = [('', '--- Select Dept ---')] + list(StudentProfile.DEPARTMENT_CHOICES)
        
        # Populate relative choices to satisfy Django's validation while keeping JS cascading logic
        # Combine all possible degrees and branches from StudentProfile
        all_degrees = list(StudentProfile.DEGREE_UG_CHOICES) + list(StudentProfile.DEGREE_PG_CHOICES)
        self.fields['degree'].choices = [('', '--- Select Degree ---')] + all_degrees
        
        # Branch choices already include all possibilities (UG-BE, UG-BTech, PG-MCA, PG-ME etc.)
        self.fields['branch'].choices = [('', '--- Select Branch ---')] + list(StudentProfile.BRANCH_CHOICES)

        # Batches list remains the same for now
        batches = ['2021-2025', '2022-2026', '2023-2027', '2024-2028', '2025-2029']
        self.fields['batch'].choices = [('', '--- Select Batch ---')] + [(b, b) for b in batches]

class ReviewSubmissionForm(forms.ModelForm):
    class Meta:
        model = ReviewSubmission
        fields = ['submission_file']
        widgets = {
            'submission_file': forms.FileInput(attrs={'class': 'form-control'}),
        }

class CriteriaForm(forms.ModelForm):
    class Meta:
        model = Criteria
        fields = ['phase', 'name', 'max_marks']
        widgets = {
            'phase': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'max_marks': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class CommitteeAssignmentForm(forms.ModelForm):
    class Meta:
        model = CommitteeAssignment
        fields = ['faculty', 'team']
        widgets = {
            'faculty': forms.Select(attrs={'class': 'form-select'}),
            'team': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # We allow the view to override these querysets
        # Initializing them here ensures the fields exist and are standard
        pass
