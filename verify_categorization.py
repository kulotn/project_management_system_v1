import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_system.settings')
django.setup()

from students.models import StudentProfile
from accounts.forms import StudentRegistrationForm
from reviews.forms import ReviewPhaseForm

print("--- StudentProfile Model Verification ---")
print(f"Program Choices: {dict(StudentProfile.PROGRAM_CHOICES)}")
print(f"Degree UG: {dict(StudentProfile.DEGREE_UG_CHOICES)}")
print(f"Degree PG: {dict(StudentProfile.DEGREE_PG_CHOICES)}")
print(f"Branch Choices Count: {len(StudentProfile.BRANCH_CHOICES)}")

print("\n--- Form Initialization Check ---")
reg_form = StudentRegistrationForm()
print(f"Registration Form fields: {list(reg_form.fields.keys())}")

review_form = ReviewPhaseForm()
print(f"Review Phase Form fields: {list(review_form.fields.keys())}")

# Checking for specific branches mentioned in requirements
branches = [c[0] for c in StudentProfile.BRANCH_CHOICES]
important_branches = ['AI&DS', 'MCA-REG', 'MCA-SS', 'ME-AIDS']
print("\n--- Important Branches Presence ---")
for b in important_branches:
    print(f"{b}: {'Present' if b in branches else 'MISSING'}")

print("\n--- Migration Status ---")
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("PRAGMA table_info(students_studentprofile);")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"StudentProfile columns: {columns}")
    
    cursor.execute("PRAGMA table_info(reviews_reviewphase);")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"ReviewPhase columns: {columns}")
