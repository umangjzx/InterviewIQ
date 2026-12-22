import json
import logging
import requests
from datetime import datetime

from django.utils import timezone
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from organization.models import organization
from .models import (
    Interview, CustomQuestion, DSATopic,
    Application, InterviewSession, SessionQuestion, DSAScore
)
from .serializers import (
    InterviewSerializer, InterviewListSerializer,
    ApplicationSerializer, InterviewSessionSerializer,
    DSATopicSerializer, DSAScoreSerializer
)

logger = logging.getLogger(__name__)

MAX_ANSWER_CHARS = 4000
# Resumes are only fetched from our own upload gateway (blocks server-side request forgery).
RESUME_URL_PREFIXES = ('https://gateway.pinata.cloud/ipfs/',)


def _org_of(user):
    return organization.objects.filter(org=user).first()


def _owns_interview(user, interview):
    org = _org_of(user)
    return org is not None and interview.org_id == org.id


def _forbidden():
    return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)


# ──────────────────────────────────────────────
#  Interview CRUD (Organization-side)
# ──────────────────────────────────────────────

class CreateInterviewAPIView(APIView):
    """POST /api/interview/create-interview/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        try:
            org = organization.objects.get(org=user)
        except organization.DoesNotExist:
            return Response({'detail': 'You are not an organization.'}, status=status.HTTP_403_FORBIDDEN)

        data = request.data
        with transaction.atomic():
            interview = Interview.objects.create(
                org=org,
                post=data.get('post', ''),
                desc=data.get('desc', ''),
                experience=data.get('experience', 0),
                submissionDeadline=data.get('submissionDeadline'),
                startTime=data.get('startTime'),
                endTime=data.get('endTime'),
                duration=data.get('duration', 60),
                DSA=data.get('DSA', 60),
                Dev=data.get('Dev', 40),
                ask_questions_on_resume=data.get('ask_questions_on_resume', True),
            )

            # Create questions
            questions = data.get('questions', [])
            for q in questions:
                CustomQuestion.objects.create(
                    interview=interview,
                    question=q.get('question', ''),
                    answer=q.get('answer', ''),
                )

            # Create DSA topics
            dsa_topics = data.get('dsa_topics', [])
            for topic in dsa_topics:
                DSATopic.objects.create(
                    interview=interview,
                    topic=topic.get('topic', ''),
                    difficulty=topic.get('difficulty', 'Medium'),
                    number_of_questions=topic.get('number_of_questions', 1),
                )

        serializer = InterviewSerializer(interview)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EditInterviewAPIView(APIView):
    """PUT /api/interview/edit-interview/<id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request, interview_id):
        user = request.user
        try:
            org = organization.objects.get(org=user)
            interview = Interview.objects.get(id=interview_id, org=org)
        except (organization.DoesNotExist, Interview.DoesNotExist):
            return Response({'detail': 'Interview not found or access denied.'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        with transaction.atomic():
            interview.post = data.get('post', interview.post)
            interview.desc = data.get('desc', interview.desc)
            interview.experience = data.get('experience', interview.experience)
            interview.submissionDeadline = data.get('submissionDeadline', interview.submissionDeadline)
            interview.startTime = data.get('startTime', interview.startTime)
            interview.endTime = data.get('endTime', interview.endTime)
            interview.duration = data.get('duration', interview.duration)
            interview.DSA = data.get('DSA', interview.DSA)
            interview.Dev = data.get('Dev', interview.Dev)
            interview.ask_questions_on_resume = data.get('ask_questions_on_resume', interview.ask_questions_on_resume)
            interview.save()

            # Replace questions
            if 'questions' in data:
                interview.questions.all().delete()
                for q in data['questions']:
                    CustomQuestion.objects.create(
                        interview=interview,
                        question=q.get('question', ''),
                        answer=q.get('answer', ''),
                    )

            # Replace DSA topics
            if 'dsa_topics' in data:
                interview.dsa_topics.all().delete()
                for topic in data['dsa_topics']:
                    DSATopic.objects.create(
                        interview=interview,
                        topic=topic.get('topic', ''),
                        difficulty=topic.get('difficulty', 'Medium'),
                        number_of_questions=topic.get('number_of_questions', 1),
                    )

        serializer = InterviewSerializer(interview)
        return Response(serializer.data, status=status.HTTP_200_OK)


class DeleteInterviewAPIView(APIView):
    """DELETE /api/interview/delete-interview/<id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, interview_id):
        user = request.user
        try:
            org = organization.objects.get(org=user)
            interview = Interview.objects.get(id=interview_id, org=org)
            interview.delete()
            return Response({'detail': 'Interview deleted successfully.'}, status=status.HTTP_200_OK)
        except (organization.DoesNotExist, Interview.DoesNotExist):
            return Response({'detail': 'Interview not found or access denied.'}, status=status.HTTP_404_NOT_FOUND)


class GetInterviewAPIView(APIView):
    """GET /api/interview/get-interview/<id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, interview_id):
        try:
            interview = Interview.objects.get(id=interview_id)
        except Interview.DoesNotExist:
            return Response({'detail': 'Interview not found.'}, status=status.HTTP_404_NOT_FOUND)

        data = InterviewSerializer(interview).data
        if not _owns_interview(request.user, interview):
            # Candidates must never see the expected answers.
            data = dict(data)
            data['questions'] = [{k: v for k, v in q.items() if k != 'answer'} for q in data['questions']]
        return Response(data)


class GetOrgInterviewsAPIView(APIView):
    """GET /api/interview/get-interviews/ — org's own interviews."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        try:
            org = organization.objects.get(org=user)
        except organization.DoesNotExist:
            return Response([], status=status.HTTP_200_OK)

        interviews = Interview.objects.filter(org=org).order_by('-created_at')
        serializer = InterviewSerializer(interviews, many=True)
        return Response(serializer.data)


class GetAllInterviewsAPIView(APIView):
    """GET /api/interview/get-all-interviews/ — all interviews for candidates."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        interviews = Interview.objects.all().order_by('-created_at')
        serializer = InterviewListSerializer(
            interviews, many=True,
            context={'request_user': request.user}
        )
        return Response(serializer.data)


# ──────────────────────────────────────────────
#  Applications (Candidate-side)
# ──────────────────────────────────────────────

class ApplyInterviewAPIView(APIView):
    """POST /api/interview/apply-interview/<id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, interview_id):
        user = request.user
        try:
            interview = Interview.objects.get(id=interview_id)
        except Interview.DoesNotExist:
            return Response({'error': 'Interview not found.'}, status=status.HTTP_404_NOT_FOUND)

        if Application.objects.filter(user=user, interview=interview).exists():
            return Response({'error': 'You have already applied.'}, status=status.HTTP_400_BAD_REQUEST)

        resume_url = request.data.get('resume_url', '')
        if resume_url and not (isinstance(resume_url, str) and resume_url.startswith(RESUME_URL_PREFIXES)):
            return Response({'error': 'resume_url must be a file uploaded through this app.'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Try AI-based resume extraction
        extracted_resume = ''
        score = None
        shortlisting_decision = None
        feedback = ''

        if resume_url:
            try:
                # Download resume text from URL
                resume_text = self._extract_text_from_url(resume_url)
                if resume_text:
                    from utils.ResumeExtractor import ResumeExtractor
                    extractor = ResumeExtractor()
                    from utils.request_models import resumeExtractionRequest
                    req = resumeExtractionRequest(
                        resume_text=resume_text,
                        job_title=interview.post,
                        job_description=interview.desc,
                        experience=interview.experience,
                    )
                    result = extractor.evaluate(req)
                    extracted_resume = result.extracted_standardized_resume
                    score = result.score
                    shortlisting_decision = result.shortlisting_decision
                    feedback = result.feedback
            except Exception as e:
                logger.error(f"Resume extraction failed: {e}")
                # Continue without extraction — application still gets created

        application = Application.objects.create(
            user=user,
            interview=interview,
            resume_url=resume_url,
            extratedResume=extracted_resume,
            score=score,
            shortlisting_decision=shortlisting_decision,
            feedback=feedback,
        )

        serializer = ApplicationSerializer(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def _extract_text_from_url(self, url):
        """Download PDF from URL and extract text."""
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                try:
                    import fitz  # PyMuPDF
                    doc = fitz.open(stream=response.content, filetype="pdf")
                    text = ""
                    for page in doc:
                        text += page.get_text()
                    doc.close()
                    return text
                except ImportError:
                    logger.warning("PyMuPDF not installed, trying pdfplumber")
                    try:
                        import pdfplumber
                        import io
                        with pdfplumber.open(io.BytesIO(response.content)) as pdf:
                            text = ""
                            for page in pdf.pages:
                                text += page.extract_text() or ""
                            return text
                    except ImportError:
                        logger.error("No PDF extraction library available")
                        return None
        except Exception as e:
            logger.error(f"Failed to download/extract resume: {e}")
        return None


class GetApplicationsAPIView(APIView):
    """GET /api/interview/get-applications/<interview_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, interview_id):
        interview = Interview.objects.filter(id=interview_id).first()
        if interview is None or not _owns_interview(request.user, interview):
            return _forbidden()
        applications = Application.objects.filter(
            interview_id=interview_id
        ).select_related('user').order_by('-applied_at')

        serializer = ApplicationSerializer(applications, many=True)
        return Response(serializer.data)


class UpdateApplicationAPIView(APIView):
    """PUT /api/interview/update-application/<app_id>/ — toggle approval."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request, app_id):
        try:
            application = Application.objects.get(id=app_id)
        except Application.DoesNotExist:
            return Response({'detail': 'Application not found.'}, status=status.HTTP_404_NOT_FOUND)

        if not _owns_interview(request.user, application.interview):
            return _forbidden()
        application.approved = not application.approved
        application.save()
        return Response({'approved': application.approved})


# ──────────────────────────────────────────────
#  Interview Session (Live AI Interview)
# ──────────────────────────────────────────────

class InterviewSessionInitializerAPIView(APIView):
    """POST /api/interview/interview-session-initializer/<interview_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, interview_id):
        user = request.user
        try:
            interview = Interview.objects.get(id=interview_id)
        except Interview.DoesNotExist:
            return Response({'error': 'Interview not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Check application exists and is approved
        try:
            application = Application.objects.get(user=user, interview=interview)
        except Application.DoesNotExist:
            return Response({'error': 'You have not applied for this interview.'}, status=status.HTTP_403_FORBIDDEN)

        if not application.approved:
            return Response({'error': 'Your application is not yet approved.'}, status=status.HTTP_403_FORBIDDEN)

        # Check if session already exists
        existing_session = InterviewSession.objects.filter(application=application).first()
        if existing_session:
            # Resume existing session
            questions = interview.questions.all()
            if existing_session.current_question_index < questions.count():
                current_q = questions[existing_session.current_question_index]
                return Response({
                    'session_id': existing_session.id,
                    'question': current_q.question,
                })
            else:
                return Response({'error': 'Interview already completed.', 'completed': True})

        # Create new session
        session = InterviewSession.objects.create(
            application=application,
            interview=interview,
            status='ongoing',
        )

        # Create SessionQuestion entries for all questions
        questions = interview.questions.all()
        for q in questions:
            SessionQuestion.objects.create(
                session=session,
                custom_question=q,
            )

        if questions.exists():
            first_question = questions.first()
            return Response({
                'session_id': session.id,
                'question': first_question.question,
            })
        else:
            return Response({
                'session_id': session.id,
                'question': None,
                'completed': True,
            })


class InterviewSessionAPIView(APIView):
    """POST /api/interview/interview-session/<session_id>/?answer=..."""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        try:
            session = InterviewSession.objects.get(id=session_id)
        except InterviewSession.DoesNotExist:
            return Response({'error': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)

        if session.application.user_id != request.user.id:
            return _forbidden()

        if session.status == 'completed':
            return Response({'completed': True, 'error': 'Interview already completed.'})

        answer = request.query_params.get('answer', '')
        if not answer:
            answer = request.data.get('answer', '')
        if not isinstance(answer, str) or len(answer) > MAX_ANSWER_CHARS:
            return Response({'error': f'answer must be text of at most {MAX_ANSWER_CHARS} characters.'},
                            status=status.HTTP_400_BAD_REQUEST)

        interview = session.interview
        questions = list(interview.questions.all())
        current_idx = session.current_question_index

        if current_idx >= len(questions):
            return Response({'completed': True})

        current_question = questions[current_idx]
        session_question = SessionQuestion.objects.filter(
            session=session, custom_question=current_question
        ).first()

        # Get existing answer history for this question
        history = session_question.answer_history if session_question else []

        # Evaluate the answer using AI
        eval_result = self._evaluate_answer(interview, current_question, answer, history)

        # Store the Q&A in history
        if len(history) == 0:
            # First answer to this question
            qa_entry = {
                'question': current_question.question,
                'answer': answer,
                'score': eval_result.get('score'),
                'feedback': eval_result.get('feedback', ''),
            }
        else:
            # Follow-up answer
            qa_entry = {
                'question': history[-1].get('followup_question', current_question.question),
                'answer': answer,
                'score': eval_result.get('score'),
                'feedback': eval_result.get('feedback', ''),
            }

        history.append(qa_entry)

        # Check if follow-up is needed
        follow_up = self._check_follow_up(interview, current_question, history)

        if follow_up and follow_up.get('needs_followup') and len(history) < 3:
            # Add follow-up info to the last entry
            history[-1]['followup_question'] = follow_up.get('followup_question', '')
            if session_question:
                session_question.answer_history = history
                session_question.save()

            return Response({
                'current_question': follow_up['followup_question'],
                'completed': False,
            })
        else:
            # Move to next question
            scored = [h['score'] for h in history if h.get('score') is not None]
            avg_score = sum(scored) / len(scored) if scored else None  # None = could not be evaluated
            if session_question:
                session_question.answer_history = history
                session_question.score = avg_score
                session_question.feedback = eval_result.get('feedback', '')
                session_question.save()

            session.current_question_index = current_idx + 1
            session.save()

            if current_idx + 1 >= len(questions):
                # Interview complete — run final evaluation
                self._finalize_session(session)
                return Response({'completed': True})
            else:
                next_question = questions[current_idx + 1]
                return Response({
                    'current_question': next_question.question,
                    'completed': False,
                })

    def _evaluate_answer(self, interview, question, answer, history):
        """Use AI Evaluator to score the answer."""
        try:
            from utils.Evaluator import Evaluator
            from utils.request_models import EvaluationRequest

            evaluator = Evaluator()
            context = []
            for h in history:
                context.append(f"Q: {h.get('question', '')}")
                context.append(f"A: {h.get('answer', '')}")
            context.append(f"Q: {question.question}")
            context.append(f"A: {answer}")

            req = EvaluationRequest(
                position=interview.post,
                experience=str(interview.experience),
                question=question.question,
                conversation_context=context,
                expected_answer=question.answer,
            )
            result = evaluator.evaluate(req)
            return {
                'score': result.score,
                'feedback': result.feedback,
                'reasoning': result.reasoning,
            }
        except Exception as e:
            logger.error(f"AI evaluation failed: {e}")
            return {'score': None, 'feedback': 'Evaluation unavailable.', 'reasoning': ''}

    def _check_follow_up(self, interview, question, history):
        """Use AI FollowUpDecider to check if follow-up is needed."""
        try:
            from utils.FollowUpdecider import FollowUpDecider
            from utils.request_models import FollowUpRequest

            decider = FollowUpDecider()
            context = []
            for h in history:
                context.append(f"Q: {h.get('question', '')}")
                context.append(f"A: {h.get('answer', '')}")

            req = FollowUpRequest(
                position=interview.post,
                experience=str(interview.experience),
                expected_answer=question.answer,
                conversation_context=context,
            )
            result = decider.evaluate(req)
            return {
                'needs_followup': result.needs_followup,
                'followup_question': result.followup_question,
            }
        except Exception as e:
            logger.error(f"Follow-up decision failed: {e}")
            return {'needs_followup': False, 'followup_question': None}

    def _finalize_session(self, session):
        """Run final AI evaluation and update session."""
        try:
            from utils.FinalEvaluator import FinalEvaluator
            from utils.request_models import FinalEvaluationRequest

            interview = session.interview
            sq_list = session.session_questions.all().select_related('custom_question')

            interview_history = []
            for sq in sq_list:
                entry = {
                    'question': sq.custom_question.question,
                    'expected_answer': sq.custom_question.answer,
                    'conversation': sq.answer_history or [],
                    'score': sq.score,
                    'feedback': sq.feedback,
                }
                interview_history.append(entry)

            evaluator = FinalEvaluator()
            req = FinalEvaluationRequest(
                position=interview.post,
                experience=str(interview.experience),
                interview_history=interview_history,
            )
            result = evaluator.evaluate(req)

            session.status = 'completed'
            session.score = result.overall_score
            session.feedback = result.overall_feedback
            session.strengths = result.strengths
            session.recommendation = result.recommendation
            session.end_time = timezone.now()
            session.save()
        except Exception as e:
            logger.error(f"Final evaluation failed: {e}")
            # Still mark as completed
            session.status = 'completed'
            session.end_time = timezone.now()
            session.save()


class GetSessionResultAPIView(APIView):
    """GET /api/interview/get-session-result/<session_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        user = request.user
        try:
            session = InterviewSession.objects.get(id=session_id)
            
            # Allow access if user is the candidate or if the user is the organization owner
            is_candidate = (session.application.user == user)
            is_org = False
            try:
                org = organization.objects.get(org=user)
                if session.application.interview.org == org:
                    is_org = True
            except organization.DoesNotExist:
                pass
                
            if not (is_candidate or is_org):
                return Response({'detail': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
                
            serializer = InterviewSessionSerializer(session)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except InterviewSession.DoesNotExist:
            return Response({'detail': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)

# ──────────────────────────────────────────────
#  Leaderboard
# ──────────────────────────────────────────────

class LeaderboardAPIView(APIView):
    """GET /api/interview/leaderboard/<interview_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, interview_id):
        interview = Interview.objects.filter(id=interview_id).first()
        if interview is None or not _owns_interview(request.user, interview):
            return _forbidden()
        sessions = InterviewSession.objects.filter(
            interview_id=interview_id
        ).select_related(
            'application', 'application__user'
        ).prefetch_related(
            'session_questions', 'session_questions__custom_question'
        ).order_by('-score')

        serializer = InterviewSessionSerializer(sessions, many=True)
        return Response(serializer.data)


# ──────────────────────────────────────────────
#  DSA Questions & Scores
# ──────────────────────────────────────────────

class GetDSAQuestionsAPIView(APIView):
    """GET /api/interview/get-dsa-questions/<session_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        try:
            session = InterviewSession.objects.get(id=session_id)
        except InterviewSession.DoesNotExist:
            return Response([], status=status.HTTP_200_OK)
        if session.application.user_id != request.user.id:
            return _forbidden()

        dsa_topics = DSATopic.objects.filter(interview=session.interview)
        serializer = DSATopicSerializer(dsa_topics, many=True)
        return Response(serializer.data)


class AddDSAScoreAPIView(APIView):
    """POST /api/interview/add-dsa-scores/<session_id>/<topic_id>/"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id, topic_id):
        try:
            session = InterviewSession.objects.get(id=session_id)
            dsa_topic = DSATopic.objects.get(id=topic_id)
        except (InterviewSession.DoesNotExist, DSATopic.DoesNotExist):
            return Response({'error': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        if session.application.user_id != request.user.id or dsa_topic.interview_id != session.interview_id:
            return _forbidden()

        data = request.data
        dsa_score, created = DSAScore.objects.update_or_create(
            session=session,
            dsa_topic=dsa_topic,
            defaults={
                'question': data.get('question', {}),
                'code': data.get('code', ''),
                'score': data.get('score', 0),
            }
        )

        serializer = DSAScoreSerializer(dsa_score)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
