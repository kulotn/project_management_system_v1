from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from .models import Team, Project, GuideRequest, TeamMemberRequest
from .forms import ProjectProposalForm
from students.models import StudentProfile
from faculty.models import FacultyProfile
from django.db.models import Q

@login_required
def create_team(request):
    if request.active_role != 'student':
        messages.error(request, 'Only students can create teams.')
        return redirect('dashboard')
    
    profile, created = StudentProfile.objects.get_or_create(user=request.user)
    
    # Requirement: Only for UG students
    if profile.program == 'PG':
        messages.info(request, 'Team creation is currently disabled for PG students.')
        return redirect('dashboard')
    elif profile.program != 'UG':
        messages.error(request, 'Invalid program. Team creation is only for UG students.')
        return redirect('dashboard')
    
    # Requirement: Allow student to create team only once
    if Team.objects.filter(leader=profile).exists() or Team.objects.filter(members=profile).exists():
        messages.warning(request, 'You are already part of a team.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        max_members = int(request.POST.get('max_members', 4))
        
        if max_members not in [3, 4]:
            messages.error(request, 'Team size must be 3 or 4.')
            return render(request, 'projects/create_team.html')

        try:
            team = Team.objects.create(
                name=name,
                program=profile.program,
                batch=profile.batch,
                leader=profile,
                max_members=max_members
            )
            team.members.add(profile)
            messages.success(request, f'Team "{name}" created successfully!')
            return redirect('manage_team')
        except IntegrityError:
            messages.error(request, 'A team with this name already exists.')
        except Exception as e:
            messages.error(request, f'Error creating team: {e}')
            
    return render(request, 'projects/create_team.html')

from django.core.paginator import Paginator
from django.db.models import Q

@login_required
def faculty_list(request):
    query = request.GET.get('q', '')
    faculties_list = FacultyProfile.objects.all().select_related('user').order_by('user__username')
    
    if query:
        faculties_list = faculties_list.filter(
            Q(user__first_name__icontains=query) | 
            Q(user__last_name__icontains=query) |
            Q(department__icontains=query) |
            Q(expertise__icontains=query)
        )
    
    
    # CALCULATE AVAILABILITY
    # 1. Get Quota Settings
    from accounts.models import FacultyQuota
    quota = FacultyQuota.objects.first()
    if not quota:
        quota = FacultyQuota.objects.create() # defaults 3/2/2/2
        
    # 2. Determine Viewer's Category
    # If admin/coord, show all? Or Show raw counts? User asked "student can see capacity".
    # We will compute "available_slots" specifically for the logged-in student.
    
    student_limit = 0
    student_category = "General"
    is_student = (request.active_role == 'student')
    
    if is_student:
        sp = StudentProfile.objects.get(user=request.user)
        if sp.program == 'UG':
            student_limit = quota.ug_limit
            student_category = "UG"
        elif sp.program == 'PG':
            if sp.degree == 'MCA':
                if sp.study_mode == 'REGULAR':
                    student_limit = quota.mca_reg_limit
                    student_category = "MCA Regular"
                else:
                    student_limit = quota.mca_ss_limit
                    student_category = "MCA Self-Supporting"
            else:
                student_limit = quota.pg_limit
                student_category = "PG"
                
    # 3. Annotate each faculty with their CURRENT count in that category
    # We need to fetch project counts per faculty for ALL categories to be efficient, 
    # but that's complex to annotate. List is paginated (10), so we can compute in python loop.
    
    faculties_data = []
    
    # We need to render a list of faculty objects, but with extra data. 
    # Paginator expects a queryset or list. Let's paginate the queryset first, then process the page.
    
    paginator = Paginator(faculties_list, 10) # 10 per page
    page_number = request.GET.get('page')
    faculties_page = paginator.get_page(page_number)
    
    for faculty in faculties_page:
        # Count projects relevant to student category
        taken = 0
        if is_student:
            if student_category == "UG":
                taken = Project.objects.filter(guide=faculty, status__in=['approved', 'pending'], team__leader__program='UG').count()
            elif student_category == "MCA Regular":
                taken = Project.objects.filter(guide=faculty, status__in=['approved', 'pending'], 
                                               team__leader__degree='MCA', team__leader__study_mode='REGULAR').count()
            elif student_category == "MCA Self-Supporting":
                taken = Project.objects.filter(guide=faculty, status__in=['approved', 'pending'], 
                                               team__leader__degree='MCA', team__leader__study_mode='SS').count()
            elif student_category == "PG":
                taken = Project.objects.filter(guide=faculty, status__in=['approved', 'pending'], 
                                               team__leader__program='PG').exclude(team__leader__degree='MCA').count()
                                               
        # Attach to object (temporary attribute)
        faculty.available_slots = max(0, student_limit - taken)
        faculty.total_limit = student_limit
        faculty.is_full = (taken >= student_limit)
        
    return render(request, 'projects/faculty_list.html', {
        'faculties': faculties_page, 
        'query': query,
        'student_category': student_category if is_student else None
    })

@login_required
def request_guide(request, faculty_id):
    if request.active_role != 'student':
        return redirect('dashboard')
        
    faculty = get_object_or_404(FacultyProfile, id=faculty_id)
    student_profile, created = StudentProfile.objects.get_or_create(user=request.user)
    
    # Check if student is in a team
    team = student_profile.teams.first() 
    if not team:
        if student_profile.program == 'PG':
            # For PG students, team creation is disabled but they work solo.
            # We auto-create a solo team for them.
            team_name = f"PG_{student_profile.user.username}_{student_profile.register_no or ''}"
            # Ensure unique team name if register_no is missing
            if not team_name:
                import uuid
                team_name = f"PG_{student_profile.user.username}_{uuid.uuid4().hex[:6]}"
            
            try:
                team = Team.objects.create(
                    name=team_name,
                    program=student_profile.program,
                    batch=student_profile.batch,
                    leader=student_profile,
                    max_members=1,
                    is_locked=True
                )
                team.members.add(student_profile)
            except IntegrityError:
                # If a team with this name already exists (rare), find it or use a random one
                team = Team.objects.filter(leader=student_profile).first()
                if not team:
                    import uuid
                    team_name = f"PG_{student_profile.user.username}_{uuid.uuid4().hex[:6]}"
                    team = Team.objects.create(
                        name=team_name,
                        program=student_profile.program,
                        batch=student_profile.batch,
                        leader=student_profile,
                        max_members=1,
                        is_locked=True
                    )
                    team.members.add(student_profile)
        else:
            messages.error(request, 'You must create a team first.')
            return redirect('create_team')
        
    # Check if already requested
    if GuideRequest.objects.filter(team=team, status__in=['requested', 'accepted']).exists():
        messages.warning(request, 'You already have a pending or accepted guide request.')
        return redirect('faculty_list')

    # Quota Verification Logic
    from accounts.models import FacultyQuota
    
    # helper to determine category
    quota_settings = FacultyQuota.objects.first()
    if not quota_settings:
        quota_settings = FacultyQuota.objects.create() # ensure it exists
    
    category_limit = 0
    category_label = ""
    
    if student_profile.program == 'UG':
        category_limit = quota_settings.ug_limit
        category_label = "UG"
    elif student_profile.program == 'PG':
        if student_profile.degree == 'MCA':
            if student_profile.study_mode == 'REGULAR':
                category_limit = quota_settings.mca_reg_limit
                category_label = "MCA Regular"
            else:
                category_limit = quota_settings.mca_ss_limit
                category_label = "MCA Self-Supporting"
        else:
            category_limit = quota_settings.pg_limit
            category_label = "PG"
            
    # Count current projects for this faculty in this category
    current_count = Project.objects.filter(
        guide=faculty, 
        status__in=['approved', 'pending']
    ).filter(
        # We need to filter by the Team's characteristics effectively
        # Since Team has program/batch but not direct mode, we check the Leader's profile
        team__leader__program=student_profile.program
    ).count()
    
    # Refined counting for MCA Reg vs SS
    if category_label.startswith("MCA"):
        current_count = Project.objects.filter(
            guide=faculty,
            status__in=['approved', 'pending'],
            team__leader__program='PG',
            team__leader__degree='MCA',
            team__leader__study_mode=student_profile.study_mode
        ).count()
    elif category_label == 'PG':
         # Exclude MCA for generic PG count if separated? 
         # Or assuming PG limit applies to non-MCA PGs
         current_count = Project.objects.filter(
            guide=faculty,
            status__in=['approved', 'pending'],
            team__leader__program='PG'
        ).exclude(team__leader__degree='MCA').count()

    if current_count >= category_limit:
        messages.error(request, f'{faculty.user.username} has reached the project limit ({category_limit}) for {category_label}.')
        return redirect('faculty_list')

    GuideRequest.objects.create(team=team, faculty=faculty)
    messages.success(request, f'Request sent to {faculty.user.username}')
    return redirect('faculty_list')

@login_required
def manage_requests(request):
    if request.active_role not in ['faculty', 'guide', 'admin']:
        return redirect('dashboard')
        
    # Safely get or create profile
    faculty, created = FacultyProfile.objects.get_or_create(user=request.user)
    requests = GuideRequest.objects.filter(faculty=faculty, status='requested')
    return render(request, 'projects/manage_requests.html', {'requests': requests})

@login_required
def respond_request(request, request_id, action):
    if request.active_role not in ['faculty', 'guide', 'admin']:
        return redirect('dashboard')
    
    faculty, created = FacultyProfile.objects.get_or_create(user=request.user)
    req = get_object_or_404(GuideRequest, id=request_id, faculty=faculty)
    
    if action == 'accept':
        req.status = 'accepted'
        req.save()
        # Create Project Stub
        Project.objects.create(team=req.team, title=f"Project {req.team.name}", guide=req.faculty, status='pending')
        messages.success(request, f'Accepted request from {req.team.name}')
    elif action == 'reject':
        req.status = 'rejected'
        req.save()
        messages.info(request, f'Rejected request from {req.team.name}')
        
    return redirect('manage_requests')

@login_required
def submit_proposal(request):
    if request.active_role != 'student':
        return redirect('dashboard')
        
    student_profile = request.user.student_profile
    team = student_profile.teams.first() 
    
    if not team:
        if student_profile.program == 'PG':
            messages.error(request, 'You must find a guide first to submit a proposal.')
            return redirect('faculty_list')
        else:
            messages.error(request, 'You must be in a team to submit a proposal.')
            return redirect('create_team')
        
    try:
        project = team.project
    except Project.DoesNotExist:
        messages.error(request, 'Your guide has not accepted your request yet.')
        return redirect('dashboard')
    
    # Logic: Editable only if Rejected. If Pending or Approved, Read-Only.
    # Exception: If description is empty (first time), allow edit.
    is_editable = (project.status == 'rejected') or (not project.description)
    
    if request.method == 'POST':
        if not is_editable:
            messages.error(request, 'Proposal is currently under review or approved. You cannot edit it.')
            return redirect('dashboard')

        form = ProjectProposalForm(request.POST, request.FILES, instance=project)
        if form.is_valid():
            project.status = 'pending' # Reset to pending on resubmission
            # submission_date automatically updates due to auto_now=True
            form.save()
            messages.success(request, 'Problem statement submitted successfully!')
            return redirect('dashboard')
        else:
            print(f"Form Errors: {form.errors}")
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProjectProposalForm(instance=project)
        
    return render(request, 'projects/submit_proposal.html', {
        'form': form, 
        'project': project, 
        'is_editable': is_editable
    })

@login_required
def review_proposals(request):
    if request.active_role not in ['faculty', 'guide', 'admin']:
        return redirect('dashboard')
    
    faculty, created = FacultyProfile.objects.get_or_create(user=request.user)
    projects = Project.objects.filter(guide=faculty).order_by('status', '-id')
    
    return render(request, 'projects/review_proposals.html', {'projects': projects})

from django.utils import timezone

@login_required
def approve_proposal(request, project_id, action):
    if request.active_role not in ['faculty', 'guide', 'admin']:
        return redirect('dashboard')
    
    faculty = request.user.faculty_profile
    project = get_object_or_404(Project, id=project_id, guide=faculty)
    
    if request.method == 'POST':
        remarks = request.POST.get('remarks', '')
        project.guide_remarks = remarks
    
    if action == 'approve':
        project.status = 'approved'
        project.approval_date = timezone.now()
        project.save()
        messages.success(request, f"Approved proposal for {project.team.name}")
    elif action == 'reject':
        project.status = 'rejected'
        project.approval_date = None # Reset approval date on rejection
        project.save()
        messages.warning(request, f"Rejected proposal for {project.team.name}")
        
    return redirect('review_proposals')

@login_required
def coordinator_dashboard(request):
    """
    Unified dashboard for Admin, Coordinator, and Committee.
    """
    role = request.active_role
    if role not in ['coordinator', 'committee', 'admin']:
          return redirect('dashboard')
    
    from accounts.models import CoordinatorAssignment
    from reviews.models import CommitteeAssignment, ReviewPhase
    from django.db import models
          
    projects_query = Project.objects.all().select_related('team', 'guide')
    students_query = StudentProfile.objects.all()
    
    # 1. Role-Based Filtering
    if role == 'admin':
        # Super View: access to everything
        pass
    elif role == 'coordinator':
        # Filter by CoordinatorAssignment
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if not assignments.exists():
            projects_query = Project.objects.none()
            students_query = StudentProfile.objects.none()
        else:
            p_filter = models.Q()
            s_filter = models.Q()
            for assignment in assignments:
                # Build filter: Program + Batch + Dept + Mode + Section (if specified) + DEGREE
                q = models.Q(
                    team__program=assignment.program, 
                    team__batch=assignment.batch, 
                    team__leader__department=assignment.department
                )
                
                # Add Mode filter for PG/MCA
                if assignment.program == 'PG':
                    q &= models.Q(team__leader__study_mode=assignment.study_mode)
                    
                # Add Degree filter if assigned
                if assignment.degree:
                    q &= models.Q(team__leader__degree=assignment.degree)
                
                # Add Branch filter if assigned
                if assignment.branch:
                    q &= models.Q(team__leader__branch=assignment.branch)
                
                # Add Section filter if assigned
                if assignment.section:
                    q &= models.Q(team__leader__section=assignment.section)

                p_filter |= q
                
                # Student Filter
                s_q = models.Q(
                    program=assignment.program,
                    batch=assignment.batch,
                    department=assignment.department
                )
                if assignment.program == 'PG':
                    s_q &= models.Q(study_mode=assignment.study_mode)
                if assignment.degree:
                    s_q &= models.Q(degree=assignment.degree)
                if assignment.branch:
                    s_q &= models.Q(branch=assignment.branch)
                if assignment.section:
                    s_q &= models.Q(section=assignment.section)
                    
                s_filter |= s_q
                
            projects_query = projects_query.filter(p_filter)
            students_query = students_query.filter(s_filter)
    elif role == 'committee':
        # Filter by CommitteeAssignment
        assigned_project_ids = CommitteeAssignment.objects.filter(faculty=request.user.faculty_profile).values_list('team_id', flat=True).distinct()
        projects_query = projects_query.filter(id__in=assigned_project_ids)
        # For committee, student stats might be irrelevant or limited, but let's show all for now or keep empty?
        # User said "specfic view for coordinator and committe", implying limited info.
        # Let's show only students associated with assigned projects for Committee.
        students_query = students_query.filter(teams__id__in=assigned_project_ids).distinct()

    projects = projects_query.filter(status='approved').order_by('-approval_date')
    
    # 2. Statistics Calculation
    stats = {
        'total_projects': projects_query.count(),
        'approved_projects': projects.count(),
        'pending_proposals': projects_query.filter(status='pending').count(),
        'total_students': students_query.count(),
        'teams_without_guide': Team.objects.filter(id__in=projects_query.values_list('team__id', flat=True), guide_requests__status__isnull=True).count()
    }

    # 3. Dynamic Student Breakdown (UG/PG -> Course -> Batch)
    student_stats = [] # List of {program, dept, batch, count}
    from django.db.models import Count
    breakdown = students_query.values('program', 'department', 'batch').annotate(count=Count('id')).order_by('program', 'department', '-batch')
    
    for item in breakdown:
        student_stats.append({
            'program': item['program'],
            'course': item['department'],
            'batch': item['batch'],
            'count': item['count']
        })

    # Get current active phase for marks publishing status
    active_phase = ReviewPhase.objects.filter(is_active=True).first()

    return render(request, 'projects/coordinator_dashboard.html', {
        'projects': projects,
        'stats': stats,
        'student_stats': student_stats,
        'role': role,
        'active_phase': active_phase
    })

@login_required
def manage_team(request):
    if request.active_role != 'student':
        return redirect('dashboard')
    
    profile = request.user.student_profile
    team = Team.objects.filter(Q(leader=profile) | Q(members=profile)).distinct().first()
    
    if not team:
        return redirect('create_team')
    
    is_leader = (team.leader == profile)
    requests = team.member_requests.all() if is_leader else []
    
    return render(request, 'projects/manage_team.html', {
        'team': team,
        'is_leader': is_leader,
        'requests': requests,
        'profile': profile
    })

@login_required
def send_team_request(request):
    if request.active_role != 'student':
        return redirect('dashboard')
    
    profile = request.user.student_profile
    team = Team.objects.filter(leader=profile).first()
    
    if not team:
        messages.error(request, "Only team leaders can send requests.")
        return redirect('dashboard')
    
    if team.is_locked:
        messages.error(request, "Team is locked. You cannot send more requests.")
        return redirect('manage_team')

    current_member_count = team.members.count()
    pending_request_count = team.member_requests.filter(status='pending').count()
    
    if current_member_count + pending_request_count >= team.max_members:
        messages.warning(request, "You have reached the limit of members/requests for your team size.")
        return redirect('manage_team')

    if request.method == 'POST':
        search_query = request.POST.get('search_query')
        # Find student by register no or username
        target_student = StudentProfile.objects.filter(
            Q(register_no=search_query) | Q(user__username=search_query),
            program='UG' # Only UG students
        ).first()
        
        if not target_student:
            messages.error(request, "Student not found or is not a UG student.")
        elif target_student == profile:
            messages.error(request, "You cannot invite yourself.")
        elif team.members.filter(id=target_student.id).exists():
            messages.error(request, "Student is already in your team.")
        elif team.member_requests.filter(student=target_student, status='pending').exists():
            messages.error(request, "A request is already pending for this student.")
        elif Team.objects.filter(members=target_student).exists():
            messages.error(request, "Student is already a member of another team.")
        else:
            TeamMemberRequest.objects.create(team=team, student=target_student)
            messages.success(request, f"Request sent to {target_student.user.username}")
            
    return redirect('manage_team')

@login_required
def team_invitations(request):
    if request.active_role != 'student':
        return redirect('dashboard')
    
    profile = request.user.student_profile
    invitations = TeamMemberRequest.objects.filter(student=profile, status='pending')
    
    return render(request, 'projects/team_invitations.html', {'invitations': invitations})

@login_required
def respond_team_invitation(request, invitation_id, action):
    if request.active_role != 'student':
        return redirect('dashboard')
    
    profile = request.user.student_profile
    invitation = get_object_or_404(TeamMemberRequest, id=invitation_id, student=profile, status='pending')
    
    if action == 'accept':
        # Double check if team is full
        if invitation.team.members.count() >= invitation.team.max_members:
            messages.error(request, "This team is already full.")
            invitation.status = 'rejected'
            invitation.save()
            return redirect('team_invitations')
        
        # Double check if student is in another team
        if Team.objects.filter(members=profile).exists():
            messages.error(request, "You are already a member of another team.")
            invitation.status = 'rejected'
            invitation.save()
            return redirect('team_invitations')

        invitation.status = 'accepted'
        invitation.save()
        invitation.team.members.add(profile)
        
        # If team is now full, lock it and close other requests
        if invitation.team.members.count() == invitation.team.max_members:
            invitation.team.is_locked = True
            invitation.team.save()
            invitation.team.member_requests.filter(status='pending').update(status='rejected')
            
        messages.success(request, f"Successfully joined team {invitation.team.name}")
        return redirect('manage_team')
        
    elif action == 'reject':
        invitation.status = 'rejected'
        invitation.save()
        messages.info(request, "Invitation rejected.")
        
    return redirect('team_invitations')

@login_required
def coordinator_edit_team(request, team_id):
    if request.active_role not in ['coordinator', 'admin']:
        return redirect('dashboard')
    
    team = get_object_or_404(Team, id=team_id)
    all_students = StudentProfile.objects.filter(program='UG').order_by('user__username')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        student_id = request.POST.get('student_id')
        
        if action == 'add':
            student = get_object_or_404(StudentProfile, id=student_id)
            if Team.objects.filter(members=student).exists():
                messages.error(request, f"{student} is already in a team.")
            elif team.members.count() >= team.max_members:
                messages.error(request, "Team is already full. Increase max members if needed.")
            else:
                team.members.add(student)
                messages.success(request, f"Added {student} to the team.")
        elif action == 'remove':
            student = get_object_or_404(StudentProfile, id=student_id)
            if student == team.leader:
                messages.error(request, "Cannot remove the team leader.")
            else:
                team.members.remove(student)
                # If team was locked, unlock it since a member was removed
                if team.is_locked:
                    team.is_locked = False
                    team.save()
                messages.success(request, f"Removed {student} from the team.")
        elif action == 'update_limit':
            new_limit = int(request.POST.get('max_members'))
            if new_limit < team.members.count():
                messages.error(request, "New limit cannot be less than current member count.")
            else:
                team.max_members = new_limit
                if team.members.count() < team.max_members:
                    team.is_locked = False
                team.save()
                messages.success(request, "Team member limit updated.")
                
    return render(request, 'projects/coordinator_edit_team.html', {
        'team': team,
        'all_students': all_students
    })

@login_required
def project_discussion(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user is authorized: member of the team or the guide
    is_member = project.team.members.filter(user=request.user).exists()
    is_guide = (project.guide and project.guide.user == request.user)
    is_privileged = request.user.role in ['coordinator', 'admin', 'hod']
    
    if not (is_member or is_guide or is_privileged):
        messages.error(request, "You are not authorized to access this discussion.")
        return redirect('dashboard')

    if request.method == 'POST':
        message_text = request.POST.get('text', '').strip()
        if message_text:
            from .models import DiscussionMessage
            DiscussionMessage.objects.create(
                project=project,
                sender=request.user,
                text=message_text
            )
            return redirect('project_discussion', project_id=project.id)

    messages_list = project.messages.all().select_related('sender')
    
    return render(request, 'projects/project_discussion.html', {
        'project': project,
        'messages_list': messages_list
    })
