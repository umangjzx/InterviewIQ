from django.urls import path
from .views import (
    CreateInterviewAPIView,
    EditInterviewAPIView,
    DeleteInterviewAPIView,
    GetInterviewAPIView,
    GetOrgInterviewsAPIView,
    GetAllInterviewsAPIView,
    ApplyInterviewAPIView,
    GetApplicationsAPIView,
    UpdateApplicationAPIView,
    InterviewSessionInitializerAPIView,
    InterviewSessionAPIView,
    GetSessionResultAPIView,
    LeaderboardAPIView,
    GetDSAQuestionsAPIView,
    AddDSAScoreAPIView,
)

urlpatterns = [
    # Interview CRUD
    path('create-interview/', CreateInterviewAPIView.as_view(), name='create-interview'),
    path('edit-interview/<int:interview_id>/', EditInterviewAPIView.as_view(), name='edit-interview'),
    path('delete-interview/<int:interview_id>/', DeleteInterviewAPIView.as_view(), name='delete-interview'),
    path('get-interview/<int:interview_id>/', GetInterviewAPIView.as_view(), name='get-interview'),
    path('get-interviews/', GetOrgInterviewsAPIView.as_view(), name='get-org-interviews'),
    path('get-all-interviews/', GetAllInterviewsAPIView.as_view(), name='get-all-interviews'),

    # Applications
    path('apply-interview/<int:interview_id>/', ApplyInterviewAPIView.as_view(), name='apply-interview'),
    path('get-applications/<int:interview_id>/', GetApplicationsAPIView.as_view(), name='get-applications'),
    path('update-application/<int:app_id>/', UpdateApplicationAPIView.as_view(), name='update-application'),

    # Interview Session
    path('interview-session-initializer/<int:interview_id>/', InterviewSessionInitializerAPIView.as_view(), name='session-initializer'),
    path('interview-session/<int:session_id>/', InterviewSessionAPIView.as_view(), name='interview-session'),
    path('get-session-result/<int:session_id>/', GetSessionResultAPIView.as_view(), name='get-session-result'),

    # Leaderboard
    path('leaderboard/<int:interview_id>/', LeaderboardAPIView.as_view(), name='leaderboard'),

    # DSA
    path('get-dsa-questions/<int:session_id>/', GetDSAQuestionsAPIView.as_view(), name='get-dsa-questions'),
    path('add-dsa-scores/<int:session_id>/<int:topic_id>/', AddDSAScoreAPIView.as_view(), name='add-dsa-scores'),
]
