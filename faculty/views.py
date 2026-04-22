from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import FacultyProfileForm
from .models import FacultyProfile

@login_required
def update_profile(request):
    if request.user.role != 'faculty':
        return redirect('dashboard')
    
    profile, created = FacultyProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = FacultyProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('dashboard')
    else:
        form = FacultyProfileForm(instance=profile)
        
    return render(request, 'faculty/update_profile.html', {'form': form})
