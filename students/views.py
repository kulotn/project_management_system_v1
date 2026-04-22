from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import StudentProfile
from .forms import StudentProfileForm

@login_required
def update_profile(request):
    if request.user.role != 'student':
        return redirect('dashboard')
        
    profile, created = StudentProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = StudentProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('dashboard')
    else:
        form = StudentProfileForm(instance=profile)
    
    # Pass degree choices based on program
    degree_ug_choices = StudentProfile.DEGREE_UG_CHOICES
    degree_pg_choices = StudentProfile.DEGREE_PG_CHOICES
        
    return render(request, 'students/update_profile.html', {
        'form': form,
        'degree_ug_choices': degree_ug_choices,
        'degree_pg_choices': degree_pg_choices,
    })
