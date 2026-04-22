from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, OTP, CoordinatorAssignment

class CustomUserAdmin(UserAdmin):
    model = User
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('role',)}),
    )
    list_display = ['username', 'email', 'role', 'is_staff']
    list_filter = ['role', 'is_staff']

admin.site.register(User, CustomUserAdmin)
admin.site.register(OTP)
admin.site.register(CoordinatorAssignment)

# Register your models here.
