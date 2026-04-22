from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_student, name='register'),
    path('register/student/', views.register_student, name='register_student'),
    # Faculty registration removed; Admin must assign role.
    path('dashboard/', views.dashboard, name='dashboard'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('reset-password/', views.reset_password_confirm, name='reset_password_confirm'),
    path('switch-role/<str:role>/', views.switch_role, name='switch_role'),
    path('setup/assignments/', views.manage_assignments, name='setup_hierarchy'),
    path('setup/assignments/delete/<str:type_code>/<int:id>/', views.delete_assignment, name='delete_assignment'),
    path('setup/assignments/edit/<str:type_code>/<int:id>/', views.edit_assignment, name='edit_assignment'),
    path('committee-members/', views.committee_member_list, name='committee_member_list'),
]
