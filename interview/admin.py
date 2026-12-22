from django.contrib import admin
from .models import (
    Interview, CustomQuestion, DSATopic,
    Application, InterviewSession, SessionQuestion, DSAScore
)


class CustomQuestionInline(admin.TabularInline):
    model = CustomQuestion
    extra = 0


class DSATopicInline(admin.TabularInline):
    model = DSATopic
    extra = 0


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ['post', 'org', 'experience', 'submissionDeadline', 'created_at']
    inlines = [CustomQuestionInline, DSATopicInline]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['user', 'interview', 'score', 'approved', 'applied_at']
    list_filter = ['approved']


@admin.register(InterviewSession)
class InterviewSessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'application', 'status', 'score', 'start_time']
    list_filter = ['status']


@admin.register(SessionQuestion)
class SessionQuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'custom_question', 'score']


@admin.register(DSAScore)
class DSAScoreAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'dsa_topic', 'score']
