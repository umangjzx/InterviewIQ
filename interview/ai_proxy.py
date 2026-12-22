"""Authenticated, rate-limited, size-limited endpoints that replace the browser-side LLM and
file-upload calls (which required shipping Groq/Gemini/Pinata keys inside the JavaScript bundle)."""
import logging

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from utils import llm

logger = logging.getLogger(__name__)

ALLOWED_UPLOAD_TYPES = {'image/png', 'image/jpeg', 'image/webp', 'image/gif', 'application/pdf'}


class AIThrottle(UserRateThrottle):
    scope = 'ai'


class UploadThrottle(UserRateThrottle):
    scope = 'upload'


class CompleteAPIView(APIView):
    """POST /api/ai/complete/  {"prompt": "...", "temperature": 0.1}  ->  {"content": "..."}"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIThrottle]

    def post(self, request):
        prompt = request.data.get('prompt')
        if not isinstance(prompt, str) or not prompt.strip():
            return Response({'error': 'prompt is required'}, status=status.HTTP_400_BAD_REQUEST)
        if len(prompt) > settings.AI_MAX_PROMPT_CHARS:
            return Response({'error': f'prompt longer than {settings.AI_MAX_PROMPT_CHARS} characters'},
                            status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        try:
            temperature = min(max(float(request.data.get('temperature', 0.2)), 0.0), 1.0)
        except (TypeError, ValueError):
            return Response({'error': 'temperature must be a number'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            return Response({'content': llm.complete(prompt, temperature=temperature)})
        except llm.LLMUnavailable:
            return Response({'error': 'AI service is not configured'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception:  # provider errors must not leak details or keys
            logger.exception('LLM call failed')
            return Response({'error': 'AI service failed'}, status=status.HTTP_502_BAD_GATEWAY)


class UploadAPIView(APIView):
    """POST /api/ai/upload/ (multipart `file`)  ->  {"url": "https://gateway.pinata.cloud/ipfs/<cid>"}"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]
    throttle_classes = [UploadThrottle]

    def post(self, request):
        f = request.FILES.get('file')
        if f is None:
            return Response({'error': 'file is required'}, status=status.HTTP_400_BAD_REQUEST)
        if f.size > settings.UPLOAD_MAX_BYTES:
            return Response({'error': 'file too large'}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        if f.content_type not in ALLOWED_UPLOAD_TYPES:
            return Response({'error': 'unsupported file type'}, status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
        if not settings.PINATA_JWT:
            return Response({'error': 'upload service is not configured'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        try:
            r = requests.post(
                'https://api.pinata.cloud/pinning/pinFileToIPFS',
                headers={'Authorization': f'Bearer {settings.PINATA_JWT}'},
                files={'file': (f.name, f.read(), f.content_type)},
                data={'pinataOptions': '{"cidVersion": 1}'},
                timeout=30,
            )
            cid = r.json().get('IpfsHash') if r.ok else None
        except Exception:
            logger.exception('upload failed')
            cid = None
        if not cid:
            return Response({'error': 'upload failed'}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({'url': f'https://gateway.pinata.cloud/ipfs/{cid}'}, status=status.HTTP_201_CREATED)
