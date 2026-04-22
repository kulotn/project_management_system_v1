from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import ReviewPhase, ReviewSubmission, CommitteeAssignment
from .forms import ReviewPhaseForm, ReviewSubmissionForm, CriteriaForm, CommitteeAssignmentForm
from projects.models import Project
from evaluation.models import Criteria, PointGrade
from django.contrib import messages
from django.db import models
from django.http import JsonResponse
from faculty.models import FacultyProfile
from students.models import StudentProfile

# ... (other views: schedule_review, manage_criteria, student_review_list, submit_review continue)

@login_required
def schedule_review(request):
    if request.active_role not in ['student', 'faculty', 'guide', 'committee', 'coordinator', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    form = ReviewPhaseForm()
    if request.method == 'POST':
        # Only allow coordinators/admin to create phases
        if request.active_role not in ['coordinator', 'admin']:
            messages.error(request, "Only coordinators and admins can schedule reviews.")
            return redirect('schedule_review')
            
        form = ReviewPhaseForm(request.POST)
        if form.is_valid():
            phase = form.save()
            messages.success(request, f"Review phase '{phase.title}' scheduled successfully.")
            return redirect('schedule_review')
        else:
            messages.error(request, "Please correct the errors in the schedule form.")
    
    # Filter Phases by Role & Scope
    phases = ReviewPhase.objects.all().order_by('deadline')
    from django.db.models import Q

    if request.active_role == 'admin':
        # Admin sees everything
        pass
    elif request.active_role == 'coordinator':
        from accounts.models import CoordinatorAssignment
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if assignments.exists():
            phase_filter = Q()
            for assignment in assignments:
                # Basic match on program and batch
                q = Q(program=assignment.program, batch=assignment.batch)
                
                # Strict match or blank for other fields
                q &= (Q(department=assignment.department) | Q(department__isnull=True) | Q(department=''))
                
                if assignment.program == 'PG':
                     q &= (Q(study_mode=assignment.study_mode) | Q(study_mode__isnull=True) | Q(study_mode=''))
                
                if assignment.degree:
                    q &= (Q(degree=assignment.degree) | Q(degree__isnull=True) | Q(degree=''))
                if assignment.branch:
                    q &= (Q(branch=assignment.branch) | Q(branch__isnull=True) | Q(branch=''))
                if assignment.section:
                    q &= (Q(section=assignment.section) | Q(section__isnull=True) | Q(section=''))

                phase_filter |= q
            phases = phases.filter(phase_filter)
        else:
             phases = phases.none()
    elif request.active_role == 'student':
        profile = getattr(request.user, 'student_profile', None)
        if not profile:
            phases = phases.none()
        else:
            # Filter for the student's program and batch (Strictly)
            q = Q(program=profile.program, batch=profile.batch)
        
        # Mode check
        if profile.program == 'PG':
            q &= (Q(study_mode=profile.study_mode) | Q(study_mode__isnull=True) | Q(study_mode=''))
        
        # Hierarchical match OR blank
        q &= (Q(department=profile.department) | Q(department__isnull=True) | Q(department=''))
        q &= (Q(degree=profile.degree) | Q(degree__isnull=True) | Q(degree=''))
        q &= (Q(branch=profile.branch) | Q(branch__isnull=True) | Q(branch=''))
        q &= (Q(section=profile.section) | Q(section__isnull=True) | Q(section=''))
        
        phases = phases.filter(q)
    elif request.active_role in ['guide', 'faculty', 'committee']:
        faculty = request.user.faculty_profile
        guided_projects = Project.objects.filter(guide=faculty)
        committee_projects = Project.objects.filter(committee_assignments__faculty=faculty)
        involved_projects = (guided_projects | committee_projects).distinct()
        
        if involved_projects.exists():
            phase_filter = Q()
            for project in involved_projects:
                p = project.team.leader
                if not p:
                    continue
                # Match phases relevant to the student projects they handle
                q = Q(program=p.program, batch=p.batch)
                q &= (Q(department=p.department) | Q(department__isnull=True) | Q(department=''))
                q &= (Q(degree=p.degree) | Q(degree__isnull=True) | Q(degree=''))
                q &= (Q(branch=p.branch) | Q(branch__isnull=True) | Q(branch=''))
                
                if p.program == 'PG':
                    q &= (Q(study_mode=p.study_mode) | Q(study_mode__isnull=True) | Q(study_mode=''))
                
                phase_filter |= q
            phases = phases.filter(phase_filter)
        else:
            # If not involved, show active phases of their main department as fallback
            phases = phases.filter(department=faculty.department, is_active=True)

    degree_choices = StudentProfile.DEGREE_UG_CHOICES + StudentProfile.DEGREE_PG_CHOICES
    section_choices = StudentProfile.SECTION_CHOICES
    program_choices = StudentProfile.PROGRAM_CHOICES
    mode_choices = StudentProfile.MODE_CHOICES
    department_choices = StudentProfile.DEPARTMENT_CHOICES
    return render(request, 'reviews/schedule_list.html', {
        'form': form, 
        'phases': phases.distinct(),
        'degree_choices': degree_choices,
        'section_choices': section_choices,
        'program_choices': program_choices,
        'mode_choices': mode_choices,
        'department_choices': department_choices
    })

@login_required
def edit_phase(request, phase_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Only coordinators can edit review phases.")
        return redirect('schedule_review')
        
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    if request.method == 'POST':
        form = ReviewPhaseForm(request.POST, instance=phase)
        if form.is_valid():
            form.save()
            messages.success(request, "Review phase updated.")
            return redirect('schedule_review')
    else:
        form = ReviewPhaseForm(instance=phase)
    return render(request, 'reviews/edit_phase.html', {'form': form, 'phase': phase})

@login_required
def delete_phase(request, phase_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Only coordinators can delete review phases.")
        return redirect('schedule_review')
        
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    phase.delete()
    messages.success(request, "Review phase deleted.")
    return redirect('schedule_review')

@login_required
def manage_criteria(request):
    if request.active_role not in ['coordinator', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    phases = ReviewPhase.objects.all().order_by('deadline')
    
    # Filter phases if coordinator
    if request.active_role == 'coordinator':
        from accounts.models import CoordinatorAssignment
        from django.db.models import Q
        
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if not assignments.exists():
            phases = ReviewPhase.objects.none()
        else:
            phase_filter = Q()
            for assignment in assignments:
                # Match strict scope for managing criteria
                q = Q(program=assignment.program, batch=assignment.batch)
                
                # Department match: Exact match or NULL (common phases)
                # If the user wants STRICT scoping (only their dept), we might remove the OR isnull part?
                # User said: "not in general". This implies strictly their scope.
                # Let's try to be strict on Program/Batch/Dept if the assignment has a Dept.
                
                if assignment.department:
                     q &= Q(department=assignment.department)
                else:
                     # Coordinators with no department might be program-level coords?
                     # Allow them to see phases with matching program/batch
                     pass 

                if assignment.degree:
                    q &= Q(degree=assignment.degree)
                
                if assignment.branch:
                    q &= Q(branch=assignment.branch)
                    
                if assignment.section:
                    q &= Q(section=assignment.section)
                
                if assignment.program == 'PG':
                     q &= (Q(study_mode=assignment.study_mode) | Q(study_mode__isnull=True))

                phase_filter |= q
            phases = phases.filter(phase_filter)

    if request.method == 'POST':
        phase_id = request.POST.get('phase')
        name = request.POST.get('name')
        max_marks = request.POST.get('max_marks')
        
        # Verify phase is within scope (effectively check if it's in the filtered queryset)
        phase = get_object_or_404(ReviewPhase, id=phase_id)
        if request.active_role == 'coordinator' and not phases.filter(id=phase_id).exists():
             messages.error(request, "You cannot add criteria to this review phase (out of scope).")
             return redirect('manage_criteria')

        Criteria.objects.create(phase=phase, name=name, max_marks=max_marks)
        messages.success(request, f"Criteria added to {phase.title}.")
        return redirect('manage_criteria')
        
    criteria_list = Criteria.objects.filter(phase__in=phases).order_by('phase__title', 'name')
    return render(request, 'evaluation/criteria_list.html', {
        'criteria_list': criteria_list,
        'phases': phases
    })

@login_required
def edit_criteria(request, criteria_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    criterion = get_object_or_404(Criteria, id=criteria_id)
    if request.method == 'POST':
        form = CriteriaForm(request.POST, instance=criterion)
        if form.is_valid():
            form.save()
            messages.success(request, "Criterion updated.")
            return redirect('manage_criteria')
    else:
        form = CriteriaForm(instance=criterion)
    return render(request, 'evaluation/edit_criteria.html', {'form': form, 'criterion': criterion})

@login_required
def delete_criteria(request, criteria_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    criterion = get_object_or_404(Criteria, id=criteria_id)
    criterion.delete()
    messages.success(request, "Criterion deleted.")
    return redirect('manage_criteria')

@login_required
def student_review_list(request):
    project = None
    team = request.user.student_profile.teams.first()
    if team and hasattr(team, 'project'):
        project = team.project

    phases = ReviewPhase.objects.all().order_by('deadline')
    
    processed_submissions = []
    for phase in phases:
        sub = None
        if project:
            sub = ReviewSubmission.objects.filter(project=project, phase=phase).first()
        submission_data = None
        
        if sub:
            # Calculate Guided Marks
            guide_grades = PointGrade.objects.filter(submission=sub, student=request.user.student_profile, evaluator_category='guide')
            guide_obtained = guide_grades.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
            
            guide_criteria_ids = guide_grades.values_list('criteria', flat=True).distinct()
            guide_max = Criteria.objects.filter(id__in=guide_criteria_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
            
            guide_score = 0
            if guide_max > 0:
                guide_score = (float(guide_obtained) / float(guide_max)) * float(phase.guide_weightage)

            # Committee Calculation
            committee_grades = PointGrade.objects.filter(submission=sub, student=request.user.student_profile, evaluator_category='committee')
            committee_evaluators = committee_grades.values_list('evaluator', flat=True).distinct()
            
            total_committee_percentage = 0
            evaluator_count = 0
            
            for eval_id in committee_evaluators:
                e_grades = committee_grades.filter(evaluator_id=eval_id)
                e_obtained = e_grades.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
                e_criteria_ids = e_grades.values_list('criteria', flat=True).distinct()
                e_max = Criteria.objects.filter(id__in=e_criteria_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
                
                if e_max > 0:
                    total_committee_percentage += (float(e_obtained) / float(e_max))
                    evaluator_count += 1
            
            committee_score = 0
            if evaluator_count > 0:
                committee_score = (total_committee_percentage / evaluator_count) * float(phase.committee_weightage)
            
            if phase.is_marks_published:
                submission_data = {
                    'file_url': sub.submission_file.url if sub.submission_file else None,
                    'total_marks': round(guide_score + committee_score, 2),
                    'id': sub.id,
                    'guide_score': round(guide_score, 2),
                    'committee_score': round(committee_score, 2)
                }
            else:
                 submission_data = {
                    'file_url': sub.submission_file.url if sub.submission_file else None,
                    'total_marks': 'Not Published',
                    'id': sub.id,
                    'guide_score': '-',
                    'committee_score': '-'
                }
        
        processed_submissions.append({
            'phase': phase,
            'submission': submission_data
        })

    return render(request, 'reviews/student_review_list.html', {
        'project': project,
        'review_data': processed_submissions
    })

@login_required
def submit_review(request, phase_id):
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    
    # Correctly access the project via the student's team
    # Assuming a student belongs to only one team as per business logic
    team = request.user.student_profile.teams.first()
    if not team or not hasattr(team, 'project'):
        messages.error(request, "You do not have an active project team.")
        return redirect('student_review_list')
        
    project = team.project
    
    if request.method == 'POST':
        form = ReviewSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            # Check if submission already exists
            sub, created = ReviewSubmission.objects.get_or_create(project=project, phase=phase)
            # Use cleaned_data to ensure valid file
            if form.cleaned_data.get('submission_file'):
                sub.submission_file = form.cleaned_data['submission_file']
                sub.save()
                messages.success(request, "Review submission uploaded successfully.")
                return redirect('student_review_list')
            else:
                 messages.error(request, "No file uploaded. Please select a file.")
        else:
            # Display form errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = ReviewSubmissionForm()
    
    return render(request, 'reviews/submission_form.html', {'form': form, 'phase': phase})

@login_required
def faculty_review_list(request):
    if request.active_role not in ['guide', 'committee', 'coordinator', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    
    from django.core.paginator import Paginator
    from django.db.models import Q
    
    # Get search query and filter parameters
    search_query = request.GET.get('search', '').strip()
    phase_filter = request.GET.get('phase', '')
    status_filter = request.GET.get('status', '')
    page_number = request.GET.get('page', 1)
    per_page = 10  # Items per page
    
    phases = ReviewPhase.objects.all().order_by('-deadline')
    
    if request.active_role == 'guide':
        projects = Project.objects.filter(guide=request.user.faculty_profile).select_related('team', 'guide').prefetch_related('team__members')
    elif request.active_role == 'committee':
        # Filter by CommitteeAssignment
        current_faculty = request.user.faculty_profile
        assigned_project_ids = CommitteeAssignment.objects.filter(faculty=current_faculty).values_list('team_id', flat=True).distinct()
        projects = Project.objects.filter(id__in=assigned_project_ids).select_related('team', 'guide').prefetch_related('team__members')
    else: # Coordinator
        projects = Project.objects.all().select_related('team', 'guide').prefetch_related('team__members')
        # Filter by CoordinatorAssignment
        from accounts.models import CoordinatorAssignment
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if not assignments.exists():
            # If coordinator has no assignment, they shouldn't manage anything? Or see all?
            # Safer to show nothing or assume admin access logic elsewhere. 
            # If strictly role-based, show nothing.
            projects = projects.none()
        else:
            p_filter = models.Q()
            for assignment in assignments:
                # Build filter: Program + Batch + Dept + Degree + Branch + Mode + Section
                q = models.Q(
                    team__program=assignment.program, 
                    team__batch=assignment.batch, 
                    team__leader__department=assignment.department
                )
                if assignment.program == 'PG':
                     q &= (models.Q(team__leader__study_mode=assignment.study_mode) | models.Q(team__leader__study_mode__isnull=True))
                
                if assignment.degree:
                    q &= models.Q(team__leader__degree=assignment.degree)
                if assignment.branch:
                    q &= models.Q(team__leader__branch=assignment.branch)
                if assignment.section:
                    q &= models.Q(team__leader__section=assignment.section)

                p_filter |= q
            projects = projects.filter(p_filter)
    
    # Apply search filter
    if search_query:
        projects = projects.filter(
            Q(title__icontains=search_query) |
            Q(team__name__icontains=search_query) |
            Q(domain__icontains=search_query) |
            Q(guide__user__first_name__icontains=search_query) |
            Q(guide__user__last_name__icontains=search_query)
        )
    
    # Pre-calculate marks for all relevant submissions/students
    # Structure: (sub_id, student_id) -> total_marks
    marks_lookup = {}
    submissions = ReviewSubmission.objects.filter(phase__in=phases, project__in=projects)
    all_grades = PointGrade.objects.filter(submission__in=submissions).select_related('criteria', 'evaluator')
    
    for sub in submissions:
        phase = sub.phase
        sub_grades = [g for g in all_grades if g.submission_id == sub.id]
        
        for student in sub.project.team.members.all():
            s_grades = [g for g in sub_grades if g.student_id == student.id]
            
            # Guide Calc
            g_grades = [g for g in s_grades if g.evaluator_category == 'guide']
            g_obtained = sum(g.marks_obtained for g in g_grades)
            g_crit_ids = set(g.criteria_id for g in g_grades)
            g_max = sum(Criteria.objects.filter(id__in=g_crit_ids).values_list('max_marks', flat=True)) if g_crit_ids else 0
            
            guide_score = 0
            if g_max > 0:
                guide_score = (float(g_obtained) / float(g_max)) * float(phase.guide_weightage)
            
            # Committee Calc
            c_grades = [g for g in s_grades if g.evaluator_category == 'committee']
            eval_ids = set(g.evaluator_id for g in c_grades)
            
            total_c_perc = 0
            e_count = 0
            for e_id in eval_ids:
                e_grades = [g for g in c_grades if g.evaluator_id == e_id]
                e_obtained = sum(g.marks_obtained for g in e_grades)
                e_crit_ids = set(g.criteria_id for g in e_grades)
                e_max = sum(Criteria.objects.filter(id__in=e_crit_ids).values_list('max_marks', flat=True)) if e_crit_ids else 0
                if e_max > 0:
                    total_c_perc += (float(e_obtained) / float(e_max))
                    e_count += 1
            
            committee_score = 0
            if e_count > 0:
                committee_score = (total_c_perc / e_count) * float(phase.committee_weightage)
            
            marks_lookup[f"{sub.id}_{student.id}"] = round(guide_score + committee_score, 2)

    # Paginate projects
    paginator = Paginator(projects, per_page)
    projects_page = paginator.get_page(page_number)
    
    # Get active phase for marks published status
    active_phase = ReviewPhase.objects.filter(is_active=True).first()

    return render(request, 'reviews/faculty_review_list.html', {
        'phases': phases,
        'projects': projects_page,
        'marks_lookup': marks_lookup,
        'search_query': search_query,
        'phase_filter': phase_filter,
        'status_filter': status_filter,
        'paginator': paginator,
        'page_obj': projects_page,
        'total_projects': paginator.count,
        'active_phase': active_phase
    })

@login_required
def grade_review(request, submission_id):
    submission = get_object_or_404(ReviewSubmission, id=submission_id)
    students = submission.project.team.members.all()
    criteria_list = Criteria.objects.filter(phase=submission.phase)
    
    role_category = 'guide' if request.active_role == 'guide' else 'committee'
    is_locked = submission.phase.is_marks_published

    if request.method == 'POST':
        if is_locked:
            messages.error(request, "Grading is locked for this phase because marks are published.")
            return redirect('grade_review', submission_id=submission.id)

        for student in students:
            for crite in criteria_list:
                marks = request.POST.get(f'marks_{student.id}_{crite.id}')
                if marks:
                    PointGrade.objects.update_or_create(
                        submission=submission,
                        student=student,
                        criteria=crite,
                        evaluator=request.user,
                        defaults={
                            'marks_obtained': marks,
                            'evaluator_category': role_category
                        }
                    )
        messages.success(request, f"Individual marks awarded successfully as {role_category.title()}.")
        return redirect('faculty_review_list')

    # Prefetch existing marks for the form
    existing_marks = {}
    grades = PointGrade.objects.filter(submission=submission, evaluator=request.user)
    for g in grades:
        existing_marks[f"{g.student_id}_{g.criteria_id}"] = g.marks_obtained

    return render(request, 'reviews/grade_review.html', {
        'submission': submission,
        'students': students,
        'criteria': criteria_list,
        'existing_marks': existing_marks,
        'role_category': role_category,
        'is_locked': is_locked
    })

@login_required
def initiate_grading(request, project_id, phase_id):
    if request.active_role not in ['guide', 'committee', 'coordinator']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    project = get_object_or_404(Project, id=project_id)
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    
    # Get or create an empty submission to attach grades to
    sub, created = ReviewSubmission.objects.get_or_create(
        project=project, 
        phase=phase
    )
    
    if created:
        messages.info(request, f"Review record initialized for {project.title}. You can now enter marks.")
    
    return redirect('grade_review', submission_id=sub.id)

@login_required
def marks_summary(request):
    if request.active_role == 'student':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    projects = Project.objects.all().select_related('team', 'guide')
    phases = ReviewPhase.objects.all()
    
    # We'll need a different view for student-wise marks in the summary
    return render(request, 'reviews/marks_summary.html', {
        'projects': projects,
        'phases': phases
    })

@login_required
@login_required
def manage_assignments(request):
    if request.active_role not in ['coordinator', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    from accounts.models import CoordinatorAssignment, BatchCommitteeMember
    from django.db.models import Q
    
    # 1. Determine Scope
    projects = Project.objects.all().select_related('team', 'guide')
    
    if request.active_role == 'coordinator':
        coord_assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if not coord_assignments.exists():
            projects = projects.none()
        else:
            p_filter = Q()
            for assignment in coord_assignments:
                q = Q(
                    team__program=assignment.program, 
                    team__batch=assignment.batch, 
                    team__leader__department=assignment.department
                )
                if assignment.program == 'PG':
                    q &= Q(team__leader__study_mode=assignment.study_mode)
                if assignment.degree:
                    q &= Q(team__leader__degree=assignment.degree)
                if assignment.branch:
                    q &= Q(team__leader__branch=assignment.branch)
                if assignment.section:
                    q &= Q(team__leader__section=assignment.section)
                p_filter |= q
            projects = projects.filter(p_filter)
    # Admin sees all projects by default if not scoped elsewhere

    committee_form = CommitteeAssignmentForm()

    if request.method == 'POST' and request.active_role == 'coordinator':
        committee_form = CommitteeAssignmentForm(request.POST)
        if committee_form.is_valid():
            assignment = committee_form.save(commit=False)
            assignment.assigned_by = request.user
            assignment.save()
            messages.success(request, f"Assigned {assignment.faculty.user.get_full_name()} to {assignment.team.title}.")
            return redirect('manage_assignments')
        else:
            messages.error(request, "Please correct the errors in the assignment form.")

    assignments = CommitteeAssignment.objects.filter(team__in=projects).select_related(
        'faculty__user', 'team__team'
    ).order_by('team__team__program', 'team__team__name')
    
    # Process faculty list and filter querysets for the form
    faculty_list = FacultyProfile.objects.all().select_related('user')
    if request.active_role == 'coordinator':
        from accounts.models import BatchCommitteeMember
        # Get batches managed by this coordinator
        managed_batches = request.user.managed_sections.all()
        committee_faculties = BatchCommitteeMember.objects.filter(
            program__in=[b.program for b in managed_batches],
            batch__in=[b.batch for b in managed_batches],
            department__in=[b.department for b in managed_batches]
        ).values_list('faculty_id', flat=True)
        faculty_list = FacultyProfile.objects.filter(id__in=committee_faculties).select_related('user')
        
        # Override form querysets to restrict choices
        committee_form.fields['faculty'].queryset = faculty_list
        committee_form.fields['team'].queryset = projects

    # Add display names for departments
    dept_names = dict(StudentProfile.DEPARTMENT_CHOICES)
    for fac in faculty_list:
        fac.department_display = dept_names.get(fac.department, fac.department)

    # Group by program for UI
    grouped_assignments = {}
    for ass in assignments:
        prog = ass.team.team.program
        if prog not in grouped_assignments:
            grouped_assignments[prog] = []
        # Add department display to the faculty in the assignment
        ass.faculty.department_display = dept_names.get(ass.faculty.department, ass.faculty.department)
        grouped_assignments[prog].append(ass)
    
    return render(request, 'reviews/manage_assignments.html', {
        'grouped_assignments': grouped_assignments,
        'total_count': assignments.count(),
        'faculty_list': faculty_list,
        'projects': projects,
        'committee_form': committee_form,
        'department_choices': StudentProfile.DEPARTMENT_CHOICES
    })

@login_required
def edit_assignment(request, assignment_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    assignment = get_object_or_404(CommitteeAssignment, id=assignment_id)
    if request.method == 'POST':
        form = CommitteeAssignmentForm(request.POST, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, "Assignment updated.")
            return redirect('manage_assignments')
    else:
        form = CommitteeAssignmentForm(instance=assignment)
    return render(request, 'reviews/edit_assignment.html', {'form': form, 'assignment': assignment})

@login_required
def delete_assignment(request, assignment_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    assignment = get_object_or_404(CommitteeAssignment, id=assignment_id)
    assignment.delete()
    messages.success(request, "Assignment deleted.")
    return redirect('manage_assignments')

@login_required
def get_marks_breakdown(request, submission_id):
    if request.active_role == 'student':
         return JsonResponse({'error': 'Unauthorized'}, status=403)
         
    submission = get_object_or_404(ReviewSubmission, id=submission_id)
    grades = submission.grades.all().select_related('criteria', 'evaluator', 'student__user')
    
    # Group by student
    students_data = {}
    for g in grades:
        s_id = g.student_id
        if s_id not in students_data:
            students_data[s_id] = {
                'name': g.student.user.get_full_name() or g.student.user.username,
                'evaluators': {}
            }
        
        eval_name = f"{g.evaluator.get_full_name() or g.evaluator.username} ({g.evaluator_category.title()})"
        if eval_name not in students_data[s_id]['evaluators']:
            students_data[s_id]['evaluators'][eval_name] = []
            
        students_data[s_id]['evaluators'][eval_name].append({
            'criteria': g.criteria.name,
            'awarded': float(g.marks_obtained),
            'max': g.criteria.max_marks
        })
    
    # Format for JSON
    formatted_breakdown = []
    for s_id, s_data in students_data.items():
        eval_groups = []
        for e_name, e_marks in s_data['evaluators'].items():
            eval_groups.append({
                'evaluator': e_name,
                'marks': e_marks
            })
        formatted_breakdown.append({
            'name': s_data['name'],
            'evaluators': eval_groups
        })
    
    # Calculate Summaries for the Modal
    phase = submission.phase
    # Guide Score
    guide_grades = grades.filter(evaluator_category='guide')
    guide_obtained = guide_grades.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
    guide_criteria_ids = guide_grades.values_list('criteria', flat=True).distinct()
    guide_max = Criteria.objects.filter(id__in=guide_criteria_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
    guide_score = 0
    if guide_max > 0:
        guide_score = (float(guide_obtained) / float(guide_max)) * float(phase.guide_weightage)

    # Committee Score
    committee_grades = grades.filter(evaluator_category='committee')
    committee_evaluators = committee_grades.values_list('evaluator', flat=True).distinct()
    
    total_committee_percentage = 0
    evaluator_count = 0
    for eval_id in committee_evaluators:
        e_grades = committee_grades.filter(evaluator_id=eval_id)
        e_obtained = e_grades.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
        e_criteria_ids = e_grades.values_list('criteria', flat=True).distinct()
        e_max = Criteria.objects.filter(id__in=e_criteria_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
        if e_max > 0:
            total_committee_percentage += (float(e_obtained) / float(e_max))
            evaluator_count += 1
    
    committee_score = 0
    if evaluator_count > 0:
        committee_score = (total_committee_percentage / evaluator_count) * float(phase.committee_weightage)

    return JsonResponse({
        'project': submission.project.title,
        'phase': submission.phase.title,
        'breakdown': formatted_breakdown,
        'summary': {
            'guide_score': round(guide_score, 2),
            'guide_weightage': phase.guide_weightage,
            'committee_score': round(committee_score, 2),
            'committee_weightage': phase.committee_weightage,
            'total': round(guide_score + committee_score, 2)
        }
    })

@login_required
def publish_marks(request, phase_id):
    if request.active_role != 'coordinator':
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    # Toggle publication status
    phase.is_marks_published = not phase.is_marks_published
    phase.save()
    
    # Update submission statuses when marks are published/unpublished
    if phase.is_marks_published:
        # Lock all submissions when marks are published
        ReviewSubmission.objects.filter(phase=phase).update(status='locked')
        status = "published"
    else:
        # Unlock all submissions when marks are unpublished
        ReviewSubmission.objects.filter(phase=phase).update(status='submitted')
        status = "unpublished"
    
    messages.success(request, f"Review phase {phase.title} marks are now {status}.")
    return redirect('schedule_review')

@login_required
def batch_grade_select(request):
    if request.active_role not in ['guide', 'committee', 'coordinator']:
        messages.error(request, "Access denied. Only Faculty/Coordinator can batch grade.")
        return redirect('dashboard')
    
    phases = ReviewPhase.objects.all().order_by('-deadline')
    return render(request, 'reviews/batch_phase_select.html', {'phases': phases})

@login_required
def batch_grade_view(request, phase_id):
    if request.active_role not in ['guide', 'committee', 'coordinator']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')

    phase = get_object_or_404(ReviewPhase, id=phase_id)
    criteria_list = Criteria.objects.filter(phase=phase)
    
    # 1. Filter Projects (UG Only)
    # We want teams that are finalized (have a project)
    projects = Project.objects.filter(team__program='UG').select_related('team', 'guide')
    
    # 2. Filter by Role Assignment
    if request.active_role == 'admin':
        pass # Sees all UG projects
    elif request.active_role == 'guide':
        projects = projects.filter(guide=request.user.faculty_profile)
        evaluator_category = 'guide'
    elif request.active_role == 'committee':
        projects = projects.filter(committee_assignments__faculty=request.user.faculty_profile)
        evaluator_category = 'committee'
    elif request.active_role == 'coordinator':
        from accounts.models import CoordinatorAssignment
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if assignments.exists():
            p_filter = Q()
            for assignment in assignments:
                q = Q(team__program=assignment.program, team__batch=assignment.batch, team__leader__department=assignment.department)
                if assignment.degree: q &= Q(team__leader__degree=assignment.degree)
                if assignment.branch: q &= Q(team__leader__branch=assignment.branch)
                p_filter |= q
            projects = projects.filter(p_filter)
        else:
            projects = projects.none()
        evaluator_category = 'committee' # Default for coordinator
    
    # 3. Filter by Phase Scope (Only projects mismatching the phase's scope should be hidden)
    # This ensures "Batch Grading" is truly for that batch
    phase_q = Q(team__program=phase.program)
    if phase.batch: phase_q &= Q(team__batch=phase.batch)
    if phase.department: phase_q &= Q(team__leader__department=phase.department)
    if phase.degree: phase_q &= Q(team__leader__degree=phase.degree)
    if phase.branch: phase_q &= Q(team__leader__branch=phase.branch)
    projects = projects.filter(phase_q)

    # 3. Check Locking
    # "Unlock when unpublished" -> Logic: Locked if Published
    is_locked = phase.is_marks_published
    
    if request.method == 'POST':
        if is_locked:
            messages.error(request, "Grading is locked for this phase because marks are published.")
            return redirect('batch_grade_view', phase_id=phase.id)

        count = 0
        for project in projects:
            # Ensure submission exists
            sub, _ = ReviewSubmission.objects.get_or_create(project=project, phase=phase)
            
            for student in project.team.members.all():
                for crit in criteria_list:
                    input_name = f"marks_{student.id}_{crit.id}"
                    marks = request.POST.get(input_name)
                    
                    if marks:
                        try:
                            # Validate marks
                            marks_val = float(marks)
                            if 0 <= marks_val <= crit.max_marks:
                                PointGrade.objects.update_or_create(
                                    submission=sub,
                                    student=student,
                                    criteria=crit,
                                    evaluator=request.user,
                                    defaults={
                                        'marks_obtained': marks_val,
                                        'evaluator_category': evaluator_category
                                    }
                                )
                                count += 1
                        except ValueError:
                            pass # Ignore invalid inputs
                            
        messages.success(request, f"Successfully updated {count} marks entries.")
        return redirect('batch_grade_view', phase_id=phase.id)

    # Prepare data for template
    # Structure: Project -> [Student -> {student_obj, marks: {crit_id: value}}]
    grading_data = []
    
    # Fetch all existing marks for this evaluator, phase, and these projects to pre-fill
    # We can optimize this query
    submissions = ReviewSubmission.objects.filter(project__in=projects, phase=phase)
    existing_grades = PointGrade.objects.filter(
        submission__in=submissions,
        evaluator=request.user
    ).values('student_id', 'criteria_id', 'marks_obtained')
    
    # Convert to lookup dict: (student_id, criteria_id) -> marks
    marks_lookup = {(g['student_id'], g['criteria_id']): g['marks_obtained'] for g in existing_grades}
    
    for project in projects:
        team_data = {
            'project': project,
            'students': []
        }
        for student in project.team.members.all():
            student_row = {'student': student, 'marks': {}}
            for crit in criteria_list:
                val = marks_lookup.get((student.id, crit.id), '')
                student_row['marks'][crit.id] = val
            team_data['students'].append(student_row)
        grading_data.append(team_data)

    return render(request, 'reviews/batch_grade_form.html', {
        'phase': phase,
        'criteria_list': criteria_list,
        'grading_data': grading_data,
        'is_locked': is_locked,
        'role': request.active_role
    })

@login_required
def master_sheet_select(request):
    if request.active_role not in ['coordinator', 'committee', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
        
    phases = ReviewPhase.objects.all().order_by('-deadline')
    return render(request, 'reviews/master_sheet_select.html', {'phases': phases})

@login_required
def coordinator_marks_view(request, phase_id):
    if request.active_role not in ['coordinator', 'committee', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    
    # Get the phase object
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    
    # Master view for UG
    projects = Project.objects.filter(team__program='UG').select_related('team', 'guide').prefetch_related('team__members')
    
    # Filter by Coordinator Scope or Admin
    if request.active_role == 'coordinator':
        from accounts.models import CoordinatorAssignment
        assignments = CoordinatorAssignment.objects.filter(coordinator=request.user)
        if assignments.exists():
            p_filter = Q()
            for assignment in assignments:
                q = Q(team__program=assignment.program, team__batch=assignment.batch, team__leader__department=assignment.department)
                if assignment.degree: q &= Q(team__leader__degree=assignment.degree)
                if assignment.branch: q &= Q(team__leader__branch=assignment.branch)
                p_filter |= q
            projects = projects.filter(p_filter)
        else:
            projects = projects.none()
    
    # Also filter by Phase Scope to be consistent
    phase_q = Q(team__program=phase.program)
    if phase.batch: phase_q &= Q(team__batch=phase.batch)
    if phase.department: phase_q &= Q(team__leader__department=phase.department)
    if phase.degree: phase_q &= Q(team__leader__degree=phase.degree)
    if phase.branch: phase_q &= Q(team__leader__branch=phase.branch)
    projects = projects.filter(phase_q)
    
    master_data = []
    
    for project in projects:
        # Get submission
        sub = ReviewSubmission.objects.filter(project=project, phase=phase).first()
        if not sub:
            continue
            
        # Get all grades for this submission
        grades = PointGrade.objects.filter(submission=sub).select_related('evaluator', 'criteria', 'student')
        
        # Structure: Student -> { guide_total, committee_totals: {evaluator: score}, final_total }
        for student in project.team.members.all():
            s_grades = grades.filter(student=student)
            
            # Guide Calc
            guide_grades = s_grades.filter(evaluator_category='guide')
            guide_obtained = guide_grades.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
            
            # Guide Score
            g_crit_ids = guide_grades.values_list('criteria', flat=True).distinct()
            g_max = Criteria.objects.filter(id__in=g_crit_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
            guide_score = 0
            if g_max > 0:
                guide_score = (float(guide_obtained) / float(g_max)) * float(phase.guide_weightage)

            # Committee Scores (Split by Evaluator)
            split_details = []
            
            # Add Guide to splits if any marks exist
            if guide_score > 0 or guide_grades.exists():
                split_details.append({
                    'name': 'Project Guide',
                    'weight': phase.guide_weightage,
                    'score': round(guide_score, 2)
                })

            c_grades = s_grades.filter(evaluator_category='committee')
            c_evaluators_ids = c_grades.values_list('evaluator', flat=True).distinct()
            
            total_comm_percentage = 0
            c_count = c_evaluators_ids.count()
            # Individual weight contribution of each committee member
            ind_weight = float(phase.committee_weightage) / c_count if c_count > 0 else 0
            
            for e_id in c_evaluators_ids:
                e_grades_set = c_grades.filter(evaluator_id=e_id)
                e_obj = e_grades_set.first().evaluator
                e_name = e_obj.get_full_name() or e_obj.username
                
                e_obt = e_grades_set.aggregate(models.Sum('marks_obtained'))['marks_obtained__sum'] or 0
                e_crit_ids = e_grades_set.values_list('criteria', flat=True).distinct()
                e_max_val = Criteria.objects.filter(id__in=e_crit_ids).aggregate(models.Sum('max_marks'))['max_marks__sum'] or 0
                
                e_score_final_contribution = 0
                if e_max_val > 0:
                    fraction = float(e_obt) / float(e_max_val)
                    # This person's contribution to the final total
                    e_score_final_contribution = (fraction * float(phase.committee_weightage)) / c_count
                    total_comm_percentage += fraction
                
                split_details.append({
                    'name': e_name,
                    'weight': round(ind_weight, 2),
                    'score': round(e_score_final_contribution, 2)
                })
            
            committee_score_final = 0
            if c_count > 0:
                committee_score_final = (total_comm_percentage / c_count) * float(phase.committee_weightage)
            
            master_data.append({
                'project': project.title,
                'team': project.team.name,
                'student': student.user.get_full_name() or student.user.username,
                'reg_no': student.register_no,
                'guide_score': round(guide_score, 2),
                'split_details': split_details,
                'committee_total': round(committee_score_final, 2),
                'final_total': round(guide_score + committee_score_final, 2)
            })

    return render(request, 'reviews/coordinator_marks_view.html', {
        'phase': phase,
        'master_data': master_data
    })

@login_required
def export_marks_csv(request, phase_id):
    """Export marks to CSV format"""
    if request.active_role not in ['coordinator', 'committee', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    
    import csv
    from django.http import HttpResponse
    
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    projects = Project.objects.filter(team__program='UG').select_related('team', 'guide').prefetch_related('team__members')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="marks_{phase.id}_{phase.title.replace(" ", "_")}.csv"'
    
    writer = csv.writer(response)
    
    # Write header
    writer.writerow(['Roll Number', 'Student Name', 'Project', 'Team', 'Guide Score', 'Committee Score', 'Total Marks'])
    
    # Write data
    for project in projects:
        sub = ReviewSubmission.objects.filter(project=project, phase=phase).first()
        if not sub:
            continue
        
        grades = PointGrade.objects.filter(submission=sub).select_related('criteria', 'evaluator', 'student')
        
        for student in project.team.members.all():
            s_grades = grades.filter(student=student)
            
            # Guide calculation
            g_grades = s_grades.filter(evaluator_category='guide')
            g_obtained = sum(g.marks_obtained for g in g_grades)
            g_crit_ids = set(g.criteria_id for g in g_grades)
            g_max = sum(Criteria.objects.filter(id__in=g_crit_ids).values_list('max_marks', flat=True)) if g_crit_ids else 0
            
            guide_score = 0
            if g_max > 0:
                guide_score = (float(g_obtained) / float(g_max)) * float(phase.guide_weightage)
            
            # Committee calculation
            c_grades = s_grades.filter(evaluator_category='committee')
            eval_ids = set(g.evaluator_id for g in c_grades)
            
            total_c_perc = 0
            e_count = 0
            for e_id in eval_ids:
                e_grades = [g for g in c_grades if g.evaluator_id == e_id]
                e_obtained = sum(g.marks_obtained for g in e_grades)
                e_crit_ids = set(g.criteria_id for g in e_grades)
                e_max = sum(Criteria.objects.filter(id__in=e_crit_ids).values_list('max_marks', flat=True)) if e_crit_ids else 0
                if e_max > 0:
                    total_c_perc += (float(e_obtained) / float(e_max))
                    e_count += 1
            
            committee_score = 0
            if e_count > 0:
                committee_score = (total_c_perc / e_count) * float(phase.committee_weightage)
            
            total_marks = round(guide_score + committee_score, 2)
            
            writer.writerow([
                student.register_no or 'N/A',
                student.user.get_full_name() or student.user.username,
                project.title,
                project.team.name,
                round(guide_score, 2),
                round(committee_score, 2),
                total_marks
            ])
    
    return response

@login_required
def export_marks_pdf(request, phase_id):
    """Export marks to PDF format"""
    if request.active_role not in ['coordinator', 'committee', 'admin']:
        messages.error(request, "Access denied.")
        return redirect('dashboard')
    
    from django.http import HttpResponse
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib import colors
    from datetime import datetime
    
    phase = get_object_or_404(ReviewPhase, id=phase_id)
    projects = Project.objects.filter(team__program='UG').select_related('team', 'guide').prefetch_related('team__members')
    
    # Create PDF response
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="marks_{phase.id}_{phase.title.replace(" ", "_")}.pdf"'
    
    # Create PDF document
    doc = SimpleDocTemplate(response, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#003366'),
        spaceAfter=6,
        alignment=1  # Center
    )
    
    # Add header information
    story.append(Paragraph("EVALUATION MARKS REPORT", title_style))
    story.append(Spacer(1, 0.1*inch))
    
    header_data = [
        ['Department:', 'Computer Science & Engineering', 'Programme:', 'UG'],
        ['Degree:', 'B.Tech', 'Batch:', 'Various'],
        ['Phase:', phase.title, 'Date:', datetime.now().strftime('%d-%m-%Y')]
    ]
    
    header_table = Table(header_data, colWidths=[1.2*inch, 2*inch, 1.2*inch, 2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F0F0F0')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.2*inch))
    
    # Prepare marks data
    marks_data = [['Roll Number', 'Student Name', 'Project', 'Guide Score', 'Committee Score', 'Total Marks']]
    
    for project in projects:
        sub = ReviewSubmission.objects.filter(project=project, phase=phase).first()
        if not sub:
            continue
        
        grades = PointGrade.objects.filter(submission=sub).select_related('criteria', 'evaluator', 'student')
        
        for student in project.team.members.all():
            s_grades = grades.filter(student=student)
            
            # Guide calculation
            g_grades = s_grades.filter(evaluator_category='guide')
            g_obtained = sum(g.marks_obtained for g in g_grades)
            g_crit_ids = set(g.criteria_id for g in g_grades)
            g_max = sum(Criteria.objects.filter(id__in=g_crit_ids).values_list('max_marks', flat=True)) if g_crit_ids else 0
            
            guide_score = 0
            if g_max > 0:
                guide_score = (float(g_obtained) / float(g_max)) * float(phase.guide_weightage)
            
            # Committee calculation
            c_grades = s_grades.filter(evaluator_category='committee')
            eval_ids = set(g.evaluator_id for g in c_grades)
            
            total_c_perc = 0
            e_count = 0
            for e_id in eval_ids:
                e_grades = [g for g in c_grades if g.evaluator_id == e_id]
                e_obtained = sum(g.marks_obtained for g in e_grades)
                e_crit_ids = set(g.criteria_id for g in e_grades)
                e_max = sum(Criteria.objects.filter(id__in=e_crit_ids).values_list('max_marks', flat=True)) if e_crit_ids else 0
                if e_max > 0:
                    total_c_perc += (float(e_obtained) / float(e_max))
                    e_count += 1
            
            committee_score = 0
            if e_count > 0:
                committee_score = (total_c_perc / e_count) * float(phase.committee_weightage)
            
            total_marks = round(guide_score + committee_score, 2)
            
            marks_data.append([
                str(student.register_no or 'N/A'),
                str(student.user.get_full_name() or student.user.username),
                str(project.title[:25]),  # Truncate long titles
                str(round(guide_score, 2)),
                str(round(committee_score, 2)),
                str(total_marks)
            ])
    
    # Create marks table
    marks_table = Table(marks_data, colWidths=[1.1*inch, 1.8*inch, 1.5*inch, 1.1*inch, 1.4*inch, 1.1*inch])
    marks_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
    ]))
    
    story.append(marks_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Add footer
    footer_text = f"Generated on {datetime.now().strftime('%d-%m-%Y %H:%M:%S')} | Confidential"
    story.append(Paragraph(footer_text, ParagraphStyle('footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey, alignment=2)))
    
    # Build PDF
    doc.build(story)
    return response

