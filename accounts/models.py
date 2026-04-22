from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('hod', 'HOD'),
        ('coordinator', 'Project Coordinator'),
        ('faculty', 'Faculty'),
        ('student', 'Student'),
        ('external', 'External Examiner'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    
    def __str__(self):
        return f"{self.username} ({self.role})"

class OTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.code}"

class FacultyQuota(models.Model):
    """Global settings for Faculty Project Capacity per Category"""
    ug_limit = models.PositiveIntegerField(default=3, help_text="Max UG projects per faculty")
    pg_limit = models.PositiveIntegerField(default=2, help_text="Max PG projects per faculty")
    mca_reg_limit = models.PositiveIntegerField(default=2, help_text="Max MCA Regular projects per faculty")
    mca_ss_limit = models.PositiveIntegerField(default=2, help_text="Max MCA Self-Supporting projects per faculty")

    def __str__(self):
        return "Global Faculty Quota Settings"

    class Meta:
        verbose_name_plural = "Faculty Quota Settings"

class CoordinatorAssignment(models.Model):
    coordinator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='managed_sections')
    program = models.CharField(max_length=10, choices=(('UG', 'Undergraduate'), ('PG', 'Postgraduate')))
    degree = models.CharField(max_length=10, blank=True, null=True, help_text="e.g. B.E, B.Tech, MCA")
    branch = models.CharField(max_length=50, blank=True, null=True)
    
    from students.models import StudentProfile
    department = models.CharField(max_length=50, choices=StudentProfile.DEPARTMENT_CHOICES)
    
    batch = models.CharField(max_length=10, help_text="Academic Year e.g. 2024-2028")
    section = models.CharField(max_length=5, blank=True, null=True, help_text="Specific Section/Batch e.g. 1 or A. Leave blank for all.")
    study_mode = models.CharField(max_length=10, choices=(('REGULAR', 'Regular'), ('SS', 'Self-Supporting')), default='REGULAR')
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('coordinator', 'program', 'degree', 'branch', 'department', 'batch', 'section', 'study_mode')

    def __str__(self):
        mode_str = f" ({self.study_mode})" if self.program == 'PG' else ""
        sec_str = f" - Sec {self.section}" if self.section else ""
        deg_str = f" {self.degree}" if self.degree else ""
        branch_str = f" | {self.branch}" if self.branch else ""
        return f"{self.coordinator.username} -> {self.program}{deg_str}{mode_str}{branch_str} | {self.department} | {self.batch}{sec_str}"

class BatchCommitteeMember(models.Model):
    """
    Faculty members assigned by Admin to a specific batch committee.
    These are the ONLY eligible reviewers for projects in this batch.
    """
    faculty = models.ForeignKey('faculty.FacultyProfile', on_delete=models.CASCADE, related_name='batch_committee_memberships')
    program = models.CharField(max_length=10, choices=(('UG', 'Undergraduate'), ('PG', 'Postgraduate')))
    degree = models.CharField(max_length=10, blank=True, null=True, help_text="e.g. B.E, B.Tech, MCA")
    branch = models.CharField(max_length=50, blank=True, null=True)
    
    from students.models import StudentProfile
    department = models.CharField(max_length=50, choices=StudentProfile.DEPARTMENT_CHOICES)
    
    batch = models.CharField(max_length=10, help_text="Academic Year e.g. 2024-2028")
    section = models.CharField(max_length=5, blank=True, null=True, help_text="Specific Section/Batch e.g. 1 or A. Leave blank for all.")
    study_mode = models.CharField(max_length=10, choices=(('REGULAR', 'Regular'), ('SS', 'Self-Supporting')), default='REGULAR')
    
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='committee_assignments_made')
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('faculty', 'program', 'degree', 'branch', 'department', 'batch', 'section', 'study_mode')
        verbose_name = "Batch Committee Member"
        verbose_name_plural = "Batch Committee Members"

    def __str__(self):
        return f"{self.faculty.user.username} -> {self.batch} {self.department} Committee"
