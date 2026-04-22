from django.urls import path
from . import views

urlpatterns = [
    path('schedule/', views.schedule_review, name='schedule_review'),
    path('criteria/', views.manage_criteria, name='manage_criteria'),
    path('student/list/', views.student_review_list, name='student_review_list'),
    path('submit/<int:phase_id>/', views.submit_review, name='submit_review'),
    path('faculty/list/', views.faculty_review_list, name='faculty_review_list'),
    path('grade/<int:submission_id>/', views.grade_review, name='grade_review'),
    path('marks-summary/', views.marks_summary, name='marks_summary'),
    path('breakdown/<int:submission_id>/', views.get_marks_breakdown, name='get_marks_breakdown'),
    path('manage-assignments/', views.manage_assignments, name='manage_assignments'),
    path('initiate-grading/<int:project_id>/<int:phase_id>/', views.initiate_grading, name='initiate_grading'),
    path('publish/<int:phase_id>/', views.publish_marks, name='publish_marks'),
    
    
    # NEW CRUD PATHS
    path('phase/edit/<int:phase_id>/', views.edit_phase, name='edit_phase'),
    path('phase/delete/<int:phase_id>/', views.delete_phase, name='delete_phase'),
    path('criteria/edit/<int:criteria_id>/', views.edit_criteria, name='edit_criteria'),
    path('criteria/delete/<int:criteria_id>/', views.delete_criteria, name='delete_criteria'),
    path('assignment/edit/<int:assignment_id>/', views.edit_assignment, name='edit_assignment'),
    path('assignment/delete/<int:assignment_id>/', views.delete_assignment, name='delete_assignment'),
    
    # Batch Grading
    path('batch-grade/select/', views.batch_grade_select, name='batch_grade_select'),
    path('batch-grade/<int:phase_id>/', views.batch_grade_view, name='batch_grade_view'),
    path('master-sheet/select/', views.master_sheet_select, name='master_sheet_select'),
    path('coordinator/marks/<int:phase_id>/', views.coordinator_marks_view, name='coordinator_marks_view'),
    
    # Export Marks
    path('export/marks/<int:phase_id>/csv/', views.export_marks_csv, name='export_marks_csv'),
    path('export/marks/<int:phase_id>/pdf/', views.export_marks_pdf, name='export_marks_pdf'),
]
