from django.db import models
from django.conf import settings
from students.models import StudentProfile
from faculty.models import FacultyProfile

class Team(models.Model):
    name = models.CharField(max_length=100, unique=True, help_text="e.g. 'Team Alpha' or 'Project ID'")
    program = models.CharField(max_length=10, choices=StudentProfile.PROGRAM_CHOICES)
    batch = models.CharField(max_length=10)
    members = models.ManyToManyField(StudentProfile, related_name='teams')
    leader = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='led_team', null=True)
    max_members = models.IntegerField(default=4, help_text="Total members allowed including leader (3 or 4)")
    is_locked = models.BooleanField(default=False, help_text="True when team is finalized and request is closed")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class TeamMemberRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )
    
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='member_requests')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='team_invitations')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.team.name} -> {self.student.user.username} ({self.status})"

class Project(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    team = models.OneToOneField(Team, on_delete=models.CASCADE, related_name='project')
    title = models.CharField(max_length=200)
    description = models.TextField()
    domain = models.CharField(max_length=100)
    ppt_file = models.FileField(upload_to='project_documents/', blank=True, null=True)
    guide_remarks = models.TextField(blank=True, null=True, help_text="Feedback from the guide")
    
    submission_date = models.DateTimeField(auto_now=True, help_text="Last updated/submitted")
    approval_date = models.DateTimeField(blank=True, null=True)

    guide = models.ForeignKey(FacultyProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects_guided')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    def __str__(self):
        return self.title

class GuideRequest(models.Model):
    STATUS_CHOICES = (
        ('requested', 'Requested'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )
    
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='guide_requests')
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name='guide_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.team.name} -> {self.faculty.user.username} ({self.status})"

class DiscussionMessage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender.username}: {self.text[:20]}..."
