from abc import ABC, abstractmethod
import os
import django
from typing import Any
from django.conf import settings
from .request_models import *
from .prompts import *
from .config import InterviewConfig
# Django setup
# sys.path.append('/home/sathwik/InterXAI-v2/')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

class InterviewManager(ABC):
    """Main class for managing interview sessions"""

    def __init__(self, config: InterviewConfig = None,prompt=None,output_parser=None):
        self.config = config or InterviewConfig()
        
        from .llm import make_chat_model

        # Provider (Groq or OpenRouter) and keys come from Django settings / .env.
        self.llm = make_chat_model(self.config.temperature, self.config.max_tokens, model=self.config.llm_model)
        self.output_parser = output_parser
        self.prompt = prompt
    @abstractmethod
    def evaluate(self, req: Any) -> Any:
        """
        Subclasses must implement this method.
        """
        pass
    
