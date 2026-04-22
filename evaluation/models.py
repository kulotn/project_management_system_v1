from django.db import models
from reviews.models import ReviewSubmission

class Criteria(models.Model):
    phase = models.ForeignKey('reviews.ReviewPhase', on_delete=models.CASCADE, related_name='criteria', null=True)
    name = models.CharField(max_length=100)
    max_marks = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.phase.title} - {self.name} (Max: {self.max_marks})"

class PointGrade(models.Model):
    submission = models.ForeignKey(ReviewSubmission, on_delete=models.CASCADE, related_name='grades')
    criteria = models.ForeignKey(Criteria, on_delete=models.CASCADE)
    student = models.ForeignKey('students.StudentProfile', on_delete=models.CASCADE, related_name='point_grades', null=True)
    evaluator = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='evaluations', null=True)
    evaluator_category = models.CharField(max_length=20, choices=(('guide', 'Guide'), ('committee', 'Committee')), default='guide')
    marks_obtained = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        unique_together = ('submission', 'criteria', 'evaluator', 'student')

    def __str__(self):
        return f"{self.submission} - {self.student.user.username} - {self.evaluator.username} ({self.evaluator_category}) - {self.criteria.name}: {self.marks_obtained}"
