"""Single place that builds the chat model, so every AI feature uses the same provider and keys stay server-side."""
from django.conf import settings


class LLMUnavailable(RuntimeError):
    pass


def make_chat_model(temperature: float = 0.2, max_tokens: int = 2000, model: str | None = None):
    """Chat model for the configured provider (LLM_PROVIDER = groq | openrouter)."""
    if settings.LLM_PROVIDER == 'openrouter':
        if not settings.OPENROUTER_API_KEY:
            raise LLMUnavailable('OPENROUTER_API_KEY is not configured')
        from langchain_openai import ChatOpenAI

        # OPENROUTER_MODEL may list several models, comma-separated: free models are often rate limited
        # upstream, so later ones are tried in order when an earlier one fails.
        names = [m.strip() for m in settings.OPENROUTER_MODEL.split(',') if m.strip()]
        models = [ChatOpenAI(model=n, temperature=temperature, max_tokens=max_tokens, max_retries=1,
                             api_key=settings.OPENROUTER_API_KEY, base_url='https://openrouter.ai/api/v1', timeout=60)
                  for n in names]
        return models[0].with_fallbacks(models[1:]) if len(models) > 1 else models[0]
    if not settings.GROQ_API_KEY:
        raise LLMUnavailable('GROQ_API_KEY is not configured')
    from langchain_groq import ChatGroq

    return ChatGroq(model=model or settings.GROQ_MODEL, temperature=temperature, max_tokens=max_tokens,
                    groq_api_key=settings.GROQ_API_KEY)


def complete(prompt: str, temperature: float = 0.2, max_tokens: int = 2000) -> str:
    """Return the model's text for `prompt`. Tests replace this function."""
    return make_chat_model(temperature, max_tokens).invoke(prompt).content
