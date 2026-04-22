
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

def create_sample_data():
    print("Starting data population...")

    # --- Create Faculty ---
    departments = ['CSE', 'ECE', 'ME', 'CE', 'EEE', 'IT']
    designations = ['AP', 'ASSOC', 'P', 'TF']
    salutations = ['Dr', 'Prof', 'Mr', 'Ms']

    for i in range(1, 11):
        username = f'faculty{i}'
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email=f'faculty{i}@example.com',
                password='password123',
                first_name=f'Faculty',
                last_name=str(i),
                role='faculty'
            )
            
            FacultyProfile.objects.create(
                user=user,
                emp_id=f'EMP{1000+i}',
                salutation=random.choice(salutations),
                gender=random.choice(['M', 'F']),
                date_of_birth=date(1970, 1, 1) + timedelta(days=random.randint(0, 7000)),
                designation=random.choice(designations),
                department=random.choice(departments),
                date_of_joining=date(2010, 1, 1) + timedelta(days=random.randint(0, 4000)),
                expertise="Data Science, Machine Learning, Web Development, IoT"
            )
            print(f"Created Faculty: {username}")

    # --- Create Students ---
    programs = ['UG', 'PG']
    branches = ['CSE', 'ECE', 'ME', 'IT', 'EEE']
    degrees_ug = ['B.E', 'B.Tech']
    degrees_pg = ['M.E', 'M.Tech', 'MCA']
    batches = ['2023-2027', '2024-2028', '2022-2024']
    sections = ['A', 'B', '1', '2']

    for i in range(1, 11):
        username = f'student{i}'
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email=f'student{i}@example.com',
                password='password123',
                first_name=f'Student',
                last_name=str(i),
                role='student'
            )
            
            prog = random.choice(programs)
            if prog == 'UG':
                deg = random.choice(degrees_ug)
                mode = 'REGULAR'
            else:
                deg = random.choice(degrees_pg)
                mode = random.choice(['REGULAR', 'SS'])

            branch = random.choice(branches)
            
            StudentProfile.objects.create(
                user=user,
                register_no=f'REG{2000+i}',
                program=prog,
                degree=deg,
                branch=branch,
                department=branch, # Often same as branch in this setup
                batch=random.choice(batches),
                section=random.choice(sections),
                study_mode=mode,
                gender=random.choice(['M', 'F']),
                date_of_birth=date(2000, 1, 1) + timedelta(days=random.randint(0, 2000)),
                year_of_admission=2024
            )
            print(f"Created Student: {username}")

    print("Data population complete!")

if __name__ == "__main__":
    create_sample_data()
