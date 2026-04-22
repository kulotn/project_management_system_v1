import os
import django
import sys

# Setup Django environment
sys.path.append(r'c:\Users\HP\.gemini\antigravity\scratch\project_management_system')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_management_system.settings')
django.setup()

from students.models import StudentProfile
from faculty.models import FacultyProfile
from accounts.models import User

def clear_data():
    print("Starting data cleanup...")
    
    # Delete Profiles (Deleting User usually deletes profile via CASCADE, but let's be thorough)
    # We will delete Users with role 'student' or 'faculty'
    
    print("Deleting Student Users and Profiles...")
    student_count, _ = User.objects.filter(role='student').delete()
    print(f"Deleted {student_count} student records.")
    
    print("Deleting Faculty Users and Profiles...")
    faculty_count, _ = User.objects.filter(role='faculty').delete()
    print(f"Deleted {faculty_count} faculty records.")
    
    # Verify
    s_count = StudentProfile.objects.count()
    f_count = FacultyProfile.objects.count()
    
    if s_count == 0 and f_count == 0:
        print("\nSUCCESS: All student and faculty data has been cleared.")
    else:
        print(f"\nWARNING: Some data remains. Students: {s_count}, Faculty: {f_count}")

if __name__ == '__main__':
    clear_data()
