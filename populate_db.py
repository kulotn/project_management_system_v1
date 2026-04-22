
import os
import django
import random
from datetime import date, timedelta

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_system.settings')
django.setup()

from django.contrib.auth import get_user_model
from faculty.models import FacultyProfile
from students.models import StudentProfile

User = get_user_model()

def create_populated_data():
    print("Starting data population...")

    # Departments involved
    departments = ['CSE', 'ECE', 'IT', 'ME']
    
    # 1. Faculty Population: 5 per department
    salutations = ['Dr', 'Prof', 'Mr', 'Ms']
    designations = ['AP', 'ASSOC', 'P', 'TF']
    
    faculty_count = 0
    for dept in departments:
        for i in range(1, 6):
            username = f'faculty_{dept.lower()}_{i}'
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=f'{username}@example.com',
                    password='password123',
                    first_name=f'{dept} Faculty',
                    last_name=str(i),
                    role='faculty'
                )
                
                FacultyProfile.objects.create(
                    user=user,
                    emp_id=f'EMP_{dept}_{100+i}',
                    salutation=random.choice(salutations),
                    gender=random.choice(['M', 'F']),
                    date_of_birth=date(1975, 1, 1) + timedelta(days=random.randint(0, 5000)),
                    designation=random.choice(designations),
                    department=dept,
                    date_of_joining=date(2015, 1, 1) + timedelta(days=random.randint(0, 2000)),
                    expertise=f"Expertise in {dept} related subjects"
                )
                faculty_count += 1
    
    print(f"Created {faculty_count} faculty members.")

    # 2. Student Population: 10 UG and 10 PG
    # UG: 5 in CSE, 5 in ECE
    ug_setups = [
        {'dept': 'CSE', 'count': 5, 'branch': 'CSE', 'degree': 'B.E', 'batch': '2023-2027'},
        {'dept': 'ECE', 'count': 5, 'branch': 'ECE', 'degree': 'B.Tech', 'batch': '2023-2027'}
    ]
    
    # PG: 5 in IT, 5 in ME
    pg_setups = [
        {'dept': 'IT', 'count': 5, 'branch': 'IT', 'degree': 'MCA', 'batch': '2024-2026', 'mode': 'SS'},
        {'dept': 'ME', 'count': 5, 'branch': 'ME', 'degree': 'M.E', 'batch': '2024-2026', 'mode': 'REGULAR'}
    ]
    
    student_count = 0
    
    # Process UG
    for setup in ug_setups:
        for i in range(1, setup['count'] + 1):
            username = f'ug_{setup["dept"].lower()}_{i}'
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=f'{username}@example.com',
                    password='password123',
                    first_name=f'UG {setup["dept"]}',
                    last_name=str(i),
                    role='student'
                )
                
                StudentProfile.objects.create(
                    user=user,
                    register_no=f'REG_UG_{setup["dept"]}_{1000+i}',
                    program='UG',
                    degree=setup['degree'],
                    branch=setup['branch'],
                    department=setup['dept'],
                    batch=setup['batch'],
                    section=random.choice(['A', 'B', '1', '2']),
                    study_mode='REGULAR',
                    gender=random.choice(['M', 'F']),
                    date_of_birth=date(2003, 1, 1) + timedelta(days=random.randint(0, 700)),
                    year_of_admission=2023
                )
                student_count += 1

    # Process PG
    for setup in pg_setups:
        for i in range(1, setup['count'] + 1):
            username = f'pg_{setup["dept"].lower()}_{i}'
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=f'{username}@example.com',
                    password='password123',
                    first_name=f'PG {setup["dept"]}',
                    last_name=str(i),
                    role='student'
                )
                
                StudentProfile.objects.create(
                    user=user,
                    register_no=f'REG_PG_{setup["dept"]}_{2000+i}',
                    program='PG',
                    degree=setup['degree'],
                    branch=setup['branch'],
                    department=setup['dept'],
                    batch=setup['batch'],
                    section=random.choice(['A', 'B', '1', '2']),
                    study_mode=setup.get('mode', 'REGULAR'),
                    gender=random.choice(['M', 'F']),
                    date_of_birth=date(2000, 1, 1) + timedelta(days=random.randint(0, 1000)),
                    year_of_admission=2024
                )
                student_count += 1

    print(f"Created {student_count} students.")
    print("Data population complete!")

if __name__ == "__main__":
    create_populated_data()
