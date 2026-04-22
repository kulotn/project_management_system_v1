import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_system.settings')
django.setup()

from faculty.models import FacultyProfile

def update_departments():
    count = FacultyProfile.objects.update(department='IST')
    print(f"Updated {count} faculty profiles to department 'IST'.")

if __name__ == "__main__":
    update_departments()
