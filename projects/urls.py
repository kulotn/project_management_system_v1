from django.urls import path
from . import views

urlpatterns = [
    path('create-team/', views.create_team, name='create_team'),
    path('manage-team/', views.manage_team, name='manage_team'),
    path('send-team-request/', views.send_team_request, name='send_team_request'),
    path('team-invitations/', views.team_invitations, name='team_invitations'),
    path('team-invitations/<int:invitation_id>/<str:action>/', views.respond_team_invitation, name='respond_team_invitation'),
    path('coordinator/edit-team/<int:team_id>/', views.coordinator_edit_team, name='coordinator_edit_team'),
    
    path('faculty/', views.faculty_list, name='faculty_list'),
    path('request-guide/<int:faculty_id>/', views.request_guide, name='request_guide'),
    path('submit-proposal/', views.submit_proposal, name='submit_proposal'),
    path('proposals/review/', views.review_proposals, name='review_proposals'),
    path('proposals/<int:project_id>/<str:action>/', views.approve_proposal, name='approve_proposal'),
    path('coordinator/dashboard/', views.coordinator_dashboard, name='coordinator_dashboard'),
    path('requests/manage/', views.manage_requests, name='manage_requests'),
    path('requests/<int:request_id>/<str:action>/', views.respond_request, name='respond_request'),
    path('discussion/<int:project_id>/', views.project_discussion, name='project_discussion'),
]
