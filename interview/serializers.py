from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Interview, CustomQuestion, DSATopic,
    Application, InterviewSession, SessionQuestion, DSAScore
)


class CustomQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomQuestion
        fields = ['id', 'question', 'answer']


class DSATopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = DSATopic
        fields = ['id', 'topic', 'difficulty', 'number_of_questions']


class InterviewSerializer(serializers.ModelSerializer):
    questions = CustomQuestionSerializer(many=True, read_only=True)
    dsa_topics = DSATopicSerializer(many=True, read_only=True)

    class Meta:
        model = Interview
        fields = [
            'id', 'org', 'post', 'desc', 'experience',
            'submissionDeadline', 'startTime', 'endTime', 'duration',
            'DSA', 'Dev', 'ask_questions_on_resume',
            'questions', 'dsa_topics', 'created_at',
        ]
        read_only_fields = ['id', 'org', 'created_at']


class InterviewListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing interviews (no nested questions)."""
    has_applied = serializers.SerializerMethodField()
    application_status = serializers.SerializerMethodField()
    attempted = serializers.SerializerMethodField()

    class Meta:
        model = Interview
        fields = [
            'id', 'post', 'desc', 'experience',
            'submissionDeadline', 'startTime', 'endTime', 'duration',
            'DSA', 'Dev', 'ask_questions_on_resume',
            'has_applied', 'application_status', 'attempted',
        ]

    def get_has_applied(self, obj):
        user = self.context.get('request_user')
        if not user or not user.is_authenticated:
            return False
        return Application.objects.filter(user=user, interview=obj).exists()

    def get_application_status(self, obj):
        user = self.context.get('request_user')
        if not user or not user.is_authenticated:
            return False
        app = Application.objects.filter(user=user, interview=obj).first()
        return app.approved if app else False

    def get_attempted(self, obj):
        user = self.context.get('request_user')
        if not user or not user.is_authenticated:
            return False
        app = Application.objects.filter(user=user, interview=obj).first()
        if not app:
            return False
        return InterviewSession.objects.filter(application=app).exists()


class UserMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class ApplicationSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)

    class Meta:
        model = Application
        fields = [
            'id', 'user', 'interview', 'resume_url',
            'extratedResume', 'score', 'approved',
            'shortlisting_decision', 'feedback', 'applied_at',
        ]
        read_only_fields = ['id', 'user', 'applied_at']


class SessionQuestionSerializer(serializers.ModelSerializer):
    Customquestion = serializers.SerializerMethodField()
    followups = serializers.SerializerMethodField()

    class Meta:
        model = SessionQuestion
        fields = ['id', 'Customquestion', 'followups', 'score', 'feedback']

    def get_Customquestion(self, obj):
        return {
            'id': obj.custom_question.id,
            'question': obj.custom_question.question,
            'answer': obj.custom_question.answer,
        }

    def get_followups(self, obj):
        """Extract follow-up Q&A pairs from answer_history."""
        history = obj.answer_history or []
        followups = []
        for entry in history:
            followups.append({
                'question': entry.get('question', ''),
                'answer': entry.get('answer', ''),
            })
        return followups


class InterviewSessionSerializer(serializers.ModelSerializer):
    session = SessionQuestionSerializer(source='session_questions', many=True, read_only=True)
    Application = ApplicationSerializer(source='application', read_only=True)

    class Meta:
        model = InterviewSession
        fields = [
            'id', 'Application', 'status', 'score',
            'feedback', 'strengths', 'recommendation',
            'start_time', 'end_time', 'session',
        ]


class DSAScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = DSAScore
        fields = ['id', 'dsa_topic', 'question', 'code', 'score']
