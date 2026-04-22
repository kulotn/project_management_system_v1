from django.db import models
from projects.models import Project
from faculty.models import FacultyProfile
from students.models import StudentProfile

class ReviewPhase(models.Model):
    title = models.CharField(max_length=100, help_text="e.g. Zeroth Review, Mid-term Review")
    description = models.TextField(blank=True, null=True)
    
    # Division Scoping
    # Division Scoping
    program = models.CharField(max_length=10, choices=StudentProfile.PROGRAM_CHOICES, default='UG')
    
    # Combine UG and PG degrees for the choices
    ALL_DEGREE_CHOICES = StudentProfile.DEGREE_UG_CHOICES + StudentProfile.DEGREE_PG_CHOICES
    degree = models.CharField(max_length=10, blank=True, null=True, choices=ALL_DEGREE_CHOICES, help_text="e.g. B.Tech, MCA")
    
    study_mode = models.CharField(max_length=10, choices=StudentProfile.MODE_CHOICES, default='REGULAR')
    batch = models.CharField(max_length=10, default='2024-2028', help_text="Academic Year e.g. 2024-2028")
    department = models.CharField(max_length=50, choices=StudentProfile.DEPARTMENT_CHOICES, blank=True, null=True)
    branch = models.CharField(max_length=50, choices=StudentProfile.BRANCH_CHOICES, blank=True, null=True)
    section = models.CharField(max_length=5, blank=True, null=True, choices=StudentProfile.SECTION_CHOICES, help_text="Section/Batch 1 or 2")

    deadline = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    guide_weightage = models.PositiveIntegerField(default=50, help_text="Weightage in % for Guide")
    committee_weightage = models.PositiveIntegerField(default=50, help_text="Weightage in % for Committee")
    is_marks_published = models.BooleanField(default=False, help_text="If true, students can see their marks")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class ReviewSubmission(models.Model):
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('locked', 'Locked'),
    ]
    
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='review_submissions')
    phase = models.ForeignKey(ReviewPhase, on_delete=models.CASCADE, related_name='submissions')
    submission_file = models.FileField(upload_to='review_submissions/', blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted', help_text="Submission status")
    
    faculty_attachment = models.FileField(upload_to='faculty_feedback_docs/', blank=True, null=True)
    overall_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    overall_feedback = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('project', 'phase')

    def __str__(self):
        return f"{self.project.title} - {self.phase.title}"

class CommitteeAssignment(models.Model):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name='committee_assignments')
    team = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='committee_assignments')
    assigned_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, related_name='assignments_made')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('faculty', 'team')

    def __str__(self):
        return f"{self.faculty.user.username} -> {self.team.title}"
