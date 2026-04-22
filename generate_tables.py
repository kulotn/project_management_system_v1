
import os
import django
import pandas as pd

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_system.settings')
django.setup()

from students.models import StudentProfile
from faculty.models import FacultyProfile

def generate_tables():
    print("### Faculty Data")
    faculty = FacultyProfile.objects.all().select_related('user')
    faculty_data = []
    for f in faculty:
        faculty_data.append({
            'Username': f.user.username,
            'Name': f"{f.salutation}. {f.user.first_name} {f.user.last_name}",
            'Department': f.department,
            'Designation': f.designation,
            'Emp ID': f.emp_id
        })
    df_faculty = pd.DataFrame(faculty_data)
    print(df_faculty.to_markdown(index=False))

    print("\n### Student Data")
    students = StudentProfile.objects.all().select_related('user')
    student_data = []
    for s in students:
        student_data.append({
            'Username': s.user.username,
            'Register No': s.register_no,
            'Program': s.program,
            'Department': s.department,
            'Batch': s.batch
        })
    df_students = pd.DataFrame(student_data)
    print(df_students.to_markdown(index=False))

if __name__ == "__main__":
    generate_tables()
