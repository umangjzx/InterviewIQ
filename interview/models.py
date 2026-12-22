from django.db import models
from django.contrib.auth.models import User
from organization.models import organization


class Interview(models.Model):
    """Interview configuration created by an organization."""
    org = models.ForeignKey(organization, on_delete=models.CASCADE, related_name='interviews')
    post = models.CharField(max_length=255)
    desc = models.TextField(blank=True, default='')
    experience = models.IntegerField(default=0)
    submissionDeadline = models.DateTimeField()
    startTime = models.DateTimeField()
    endTime = models.DateTimeField()
    duration = models.IntegerField(default=60, help_text='Duration in minutes')
    DSA = models.IntegerField(default=60, help_text='DSA percentage')
    Dev = models.IntegerField(default=40, help_text='Dev percentage')
    ask_questions_on_resume = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.post} - {self.org.orgname}"


class CustomQuestion(models.Model):
    """Development questions attached to an interview."""
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='questions')
    question = models.TextField()
    answer = models.TextField(blank=True, default='')

    def __str__(self):
        return f"Q: {self.question[:50]}"


class DSATopic(models.Model):
    """DSA topic configuration for an interview."""
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='dsa_topics')
    topic = models.CharField(max_length=255)
    difficulty = models.CharField(max_length=50, default='Medium')
    number_of_questions = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.topic} ({self.difficulty})"


class Application(models.Model):
    """Candidate application to an interview."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='applications')
    resume_url = models.URLField(max_length=500, blank=True, default='')
    extratedResume = models.TextField(blank=True, default='')
    score = models.FloatField(null=True, blank=True)
    approved = models.BooleanField(default=False)
    shortlisting_decision = models.BooleanField(null=True, blank=True)
    feedback = models.TextField(blank=True, default='')
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'interview')

    def __str__(self):
        return f"{self.user.username} → {self.interview.post}"


class InterviewSession(models.Model):
    """Tracks a live interview session for a candidate."""
    STATUS_CHOICES = [
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cheated', 'Cheated'),
    ]

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='sessions')
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ongoing')
    score = models.FloatField(null=True, blank=True)
    feedback = models.TextField(blank=True, default='')
    strengths = models.TextField(blank=True, default='')
    recommendation = models.CharField(max_length=50, blank=True, default='')
    current_question_index = models.IntegerField(default=0)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Session {self.id} - {self.application.user.username}"


class SessionQuestion(models.Model):
    """Tracks per-question progress within a session."""
    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='session_questions')
    custom_question = models.ForeignKey(CustomQuestion, on_delete=models.CASCADE)
    answer_history = models.JSONField(default=list, blank=True)
    score = models.FloatField(null=True, blank=True)
    feedback = models.TextField(blank=True, default='')

    def __str__(self):
        return f"SQ {self.id} - Q{self.custom_question.id}"


class DSAScore(models.Model):
    """Stores DSA round scores per topic."""
    session = models.ForeignKey(InterviewSession, on_delete=models.CASCADE, related_name='dsa_scores')
    dsa_topic = models.ForeignKey(DSATopic, on_delete=models.CASCADE, related_name='scores')
    question = models.JSONField(default=dict, blank=True)
    code = models.TextField(blank=True, default='')
    score = models.FloatField(default=0)

    def __str__(self):
        return f"DSA Score {self.id} - {self.dsa_topic.topic}"
