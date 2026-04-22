import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_system.settings')
django.setup()

from reviews.models import ReviewPhase
from accounts.models import CoordinatorAssignment
from django.contrib.auth import get_user_model

User = get_user_model()

print("--- Review Phases ---")
for rp in ReviewPhase.objects.all():
    print(f"ID: {rp.id}, Title: {rp.title}, Program: {rp.program}, Batch: {rp.batch}, Degree: {rp.degree}, Branch: {rp.branch}, Dept: {rp.department}, Active: {rp.is_active}")

print("\n--- Coordinator Assignments ---")
for ca in CoordinatorAssignment.objects.all():
    print(f"User: {ca.coordinator.username}, Program: {ca.program}, Batch: {ca.batch}, Degree: {ca.degree}, Branch: {ca.branch}, Dept: {ca.department}")

print("\n--- Student Profiles ---")
from students.models import StudentProfile
for sp in StudentProfile.objects.all()[:10]:
    print(f"User: {sp.user.username}, Program: {sp.program}, Batch: {sp.batch}, Degree: {sp.degree}, Branch: {sp.branch}, Dept: {sp.department}, Section: {sp.section}")

print("\n--- Users ---")
for user in User.objects.all():
    print(f"User: {user.username}, Role: {user.role}")
