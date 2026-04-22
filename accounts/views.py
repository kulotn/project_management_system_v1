from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from .forms import StudentRegistrationForm, FacultyRegistrationForm
from students.models import StudentProfile
from faculty.models import FacultyProfile
from django.contrib import messages
from .models import OTP, User
import random
import string
from django.core.mail import send_mail

def logout_view(request):
    logout(request)
    return redirect('login')

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')

def register_student(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            StudentProfile.objects.create(user=user)
            login(request, user)
            return redirect('dashboard')
    else:
        form = StudentRegistrationForm()
    return render(request, 'registration/register.html', {'form': form, 'title': 'Student Registration'})

def register_faculty(request):
    if request.method == 'POST':
        form = FacultyRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            FacultyProfile.objects.create(user=user)
            login(request, user)
            return redirect('dashboard')
    else:
        form = FacultyRegistrationForm()
    return render(request, 'registration/register.html', {'form': form, 'title': 'Faculty Registration'})

@login_required
def dashboard(request):
    role = request.active_role
    if role == 'student':
        return render(request, 'student_dashboard.html')
    elif role == 'admin':
        return redirect('coordinator_dashboard')  # Admin goes to admin dashboard
    elif role in ['coordinator', 'committee']:
        return redirect('coordinator_dashboard')
    elif role in ['guide', 'faculty']:
        return render(request, 'faculty_dashboard.html')
        
    return render(request, 'dashboard.html', {'role': role})

@login_required
def switch_role(request, role):
    # Basic security check: Faculty can switch between faculty/coordinator/guide roles
    # For now, allow faculty to switch roles they are entitled to.
    # We can refine this later if needed.
    allowed_roles = ['student', 'faculty', 'coordinator', 'admin', 'hod', 'external']
    if request.user.role == 'faculty' and role in ['guide', 'committee', 'coordinator', 'faculty']:
        request.session['active_role'] = role
        messages.success(request, f"Switched view to {role.title()}")
    elif request.user.role == 'admin': # Admin can view as any role
        request.session['active_role'] = role
        messages.success(request, f"Switched view to {role.title()}")
    else:
        messages.error(request, "You are not authorized to switch to this role.")
        
    return redirect('dashboard')

def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        user = User.objects.filter(email=email).first()
        if user:
            code = ''.join(random.choices(string.digits, k=6))
            OTP.objects.filter(user=user).delete()
            OTP.objects.create(user=user, code=code)
            
            send_mail(
                'Password Reset Verification Code',
                f'Your verification code is: {code}. This code is also available in the Admin panel under OTPs.',
                'noreply@pms.com',
                [email],
                fail_silently=False,
            )
            
            request.session['reset_email'] = email
            messages.info(request, "A verification code has been sent to your email.")
            return redirect('verify_otp')
        else:
            messages.error(request, "This email address is not registered.")
    
    return render(request, 'registration/forgot_password.html')

def verify_otp(request):
    email = request.session.get('reset_email')
    if not email:
        return redirect('forgot_password')
    
    if request.method == 'POST':
        code = request.POST.get('code')
        user = User.objects.filter(email=email).first()
        otp_record = OTP.objects.filter(user=user, code=code).first()
        
        if otp_record:
            request.session['otp_verified'] = True
            otp_record.delete()
            return redirect('reset_password_confirm')
        else:
            messages.error(request, "Invalid or expired verification code.")
            
    return render(request, 'registration/verify_otp.html', {'email': email})

def reset_password_confirm(request):
    if not request.session.get('otp_verified'):
        return redirect('forgot_password')
        
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password == confirm_password:
            email = request.session.get('reset_email')
            user = User.objects.filter(email=email).first()
            user.set_password(password)
            user.save()
            
            del request.session['reset_email']
            del request.session['otp_verified']
            
            messages.success(request, "Password has been successfully reset. Please log in.")
            return redirect('login')
            messages.error(request, "Passwords do not match.")
            
    return render(request, 'registration/reset_password_confirm.html')

@login_required
def manage_assignments(request):
    """
    View to manage Coordinator and Committee Assignments by Batch.
    Accessible to Admin and Project Coordinators.
    """
    if request.user.role != 'admin':
        messages.error(request, "Access denied. Admin only.")
        return redirect('dashboard')

    from .forms import CoordinatorAssignmentForm, BatchCommitteeMemberForm
    from .models import CoordinatorAssignment, BatchCommitteeMember
    from django.db.models import Q

    coord_assignments = CoordinatorAssignment.objects.all().order_by('-assigned_at')
    committee_assignments = BatchCommitteeMember.objects.all().order_by('-assigned_at')
    
    coord_form = CoordinatorAssignmentForm()
    committee_form = BatchCommitteeMemberForm()

    if request.method == 'POST':
        if 'assign_coordinator' in request.POST:
            coord_form = CoordinatorAssignmentForm(request.POST)
            if coord_form.is_valid():
                coord_form.save()
                messages.success(request, "Coordinator assigned successfully.")
                return redirect('manage_assignments')
            else:
                messages.error(request, "Error assigning coordinator.")
        
        elif 'assign_committee' in request.POST:
            committee_form = BatchCommitteeMemberForm(request.POST)
            if committee_form.is_valid():
                # Bulk Creation Logic
                faculties = committee_form.cleaned_data['faculty']
                data = committee_form.cleaned_data
                
                count = 0
                for fac in faculties:
                    # check for existing to avoidUniqueConstraint errors manually or use get_or_create
                    obj, created = BatchCommitteeMember.objects.get_or_create(
                        faculty=fac,
                        program=data['program'],
                        degree=data['degree'],
                        branch=data['branch'],
                        department=data['department'],
                        batch=data['batch'],
                        section=data['section'],
                        study_mode=data['study_mode'],
                        defaults={'assigned_by': request.user}
                    )
                    if created:
                        count += 1
                
                if count > 0:
                    messages.success(request, f"{count} committee members assigned successfully.")
                else:
                    messages.info(request, "Selected members were already assigned to this batch.")
                    
                return redirect('manage_assignments')
            else:
                 messages.error(request, "Error assigning committee member.")

    from students.models import StudentProfile
    return render(request, 'accounts/manage_assignments.html', {
        'coord_assignments': coord_assignments,
        'committee_assignments': committee_assignments,
        'coord_form': coord_form,
        'committee_form': committee_form,
        'department_choices': StudentProfile.DEPARTMENT_CHOICES
    })

@login_required
def delete_assignment(request, type_code, id):
    if request.user.role != 'admin':
        messages.error(request, "Access denied. Admin only.")
        return redirect('dashboard')
        
    from .models import CoordinatorAssignment, BatchCommitteeMember
    
    if type_code == 'coord':
        CoordinatorAssignment.objects.filter(id=id).delete()
        messages.success(request, "Coordinator assignment removed.")
    elif type_code == 'comm':
        BatchCommitteeMember.objects.filter(id=id).delete()
        messages.success(request, "Committee member removed.")
        
    return redirect('manage_assignments')

@login_required
def committee_member_list(request):
    """
    Read-only view for Faculty, Students, and Coordinators to view relevant committee members.
    """
    user = request.user
    role = getattr(request, 'active_role', user.role)
    
    from .models import BatchCommitteeMember, CoordinatorAssignment
    from django.db.models import Q
    
    committee_members = BatchCommitteeMember.objects.none()
    
    if role == 'admin':
        committee_members = BatchCommitteeMember.objects.all()
        
    elif role == 'coordinator':
        # Show members for batches managed by this coordinator
        my_scopes = CoordinatorAssignment.objects.filter(coordinator=user)
        if my_scopes.exists():
            scope_filter = Q()
            for s in my_scopes:
                q = Q(
                    program=s.program,
                    degree=s.degree,
                    branch=s.branch,
                    department=s.department,
                    batch=s.batch
                )
                if s.section:
                    q &= Q(section=s.section)
                if s.study_mode:
                    q &= Q(study_mode=s.study_mode)
                scope_filter |= q
            committee_members = BatchCommitteeMember.objects.filter(scope_filter)
            
    elif role == 'faculty':
        # Show members in the faculty's department
        if hasattr(user, 'faculty_profile'):
            dept = user.faculty_profile.department
            committee_members = BatchCommitteeMember.objects.filter(department=dept)
            
    elif role == 'student':
        # Show members assigned to the student's specific batch
        if hasattr(user, 'student_profile'):
             sp = user.student_profile
             committee_members = BatchCommitteeMember.objects.filter(
                 program=sp.program,
                 degree=sp.degree,
                 branch=sp.branch,
                 batch=sp.batch
             )
             # Optional matches for section/mode
             if sp.section:
                 committee_members = committee_members.filter(Q(section=sp.section) | Q(section__isnull=True) | Q(section=''))
             if sp.mode_of_study:
                 committee_members = committee_members.filter(Q(study_mode=sp.mode_of_study) | Q(study_mode__isnull=True) | Q(study_mode=''))

    return render(request, 'accounts/committee_list.html', {
        'committee_members': committee_members.order_by('-assigned_at')
    })

@login_required
def edit_assignment(request, type_code, id):
    if request.user.role != 'admin':
        messages.error(request, "Access denied. Admin only.")
        return redirect('dashboard')

    from .models import CoordinatorAssignment, BatchCommitteeMember
    from .forms import CoordinatorAssignmentForm, BatchCommitteeMemberEditForm
    from students.models import StudentProfile

    instance = None
    form = None
    title = ""

    if type_code == 'coord':
        instance = CoordinatorAssignment.objects.filter(id=id).first()
        if not instance:
            messages.error(request, "Assignment not found.")
            return redirect('manage_assignments')
        
        if request.method == 'POST':
            form = CoordinatorAssignmentForm(request.POST, instance=instance)
            if form.is_valid():
                form.save()
                messages.success(request, "Coordinator assignment updated.")
                return redirect('manage_assignments')
        else:
            form = CoordinatorAssignmentForm(instance=instance)
        title = "Edit Coordinator Assignment"

    elif type_code == 'comm':
        instance = BatchCommitteeMember.objects.filter(id=id).first()
        if not instance:
            messages.error(request, "Assignment not found.")
            return redirect('manage_assignments')
            
        if request.method == 'POST':
            form = BatchCommitteeMemberEditForm(request.POST, instance=instance)
            if form.is_valid():
                form.save()
                messages.success(request, "Committee member assignment updated.")
                return redirect('manage_assignments')
        else:
            form = BatchCommitteeMemberEditForm(instance=instance)
        title = "Edit Committee Member"

    else:
        messages.error(request, "Invalid assignment type.")
        return redirect('manage_assignments')

    return render(request, 'accounts/edit_assignment_account.html', {
        'form': form,
        'title': title,
        'type_code': type_code,
        'department_choices': StudentProfile.DEPARTMENT_CHOICES 
    })
