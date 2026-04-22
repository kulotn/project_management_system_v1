from django import forms
from .models import Project

class ProjectProposalForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['title', 'domain', 'description', 'ppt_file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project Title'}),
            'domain': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. IoT, AI/ML, Web Dev'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Abstract / Problem Statement'}),
            'ppt_file': forms.FileInput(attrs={'class': 'form-control'}),
        }
