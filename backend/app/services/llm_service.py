"""
LLM Service — provider-agnostic language model factory.
"""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# NVIDIA NIM output token limit (free tier)
NVIDIA_MAX_OUTPUT_TOKENS = 4096


def build_llm(temperature: float = 0.2, max_tokens: int = 2048) -> Any:
    """Build and return a LangChain chat model for the active provider.

    Args:
        temperature: Sampling temperature.
        max_tokens:  Maximum completion tokens.

    Returns:
        LangChain BaseChatModel instance.
    """
    provider = settings.LLM_PROVIDER.lower()

    logger.debug(
        "Building LLM  provider=%s  model=%s  temp=%.2f  max_tokens=%d",
        provider, settings.active_model, temperature, max_tokens,
    )

    builders = {
        "nvidia":   _build_nvidia,
        "groq":     _build_groq,
        "gemini":   _build_gemini,
        "ollama":   _build_ollama,
        "together": _build_together,
        "openai":   _build_openai,
    }

    builder = builders.get(provider)
    if builder is None:
        raise ValueError(
            f"Unknown LLM_PROVIDER='{provider}'. "
            f"Valid options: {list(builders.keys())}"
        )

    return builder(temperature, max_tokens)


def _build_nvidia(temperature: float, max_tokens: int) -> Any:
    """Build NVIDIA NIM chat model via OpenAI-compatible endpoint.

    NVIDIA NIM uses the same OpenAI API format.
    Free tier: 1000 API calls per model.

    Supported models:
      - meta/llama-3.1-70b-instruct   (best quality)
      - meta/llama-3.1-8b-instruct    (fastest)
      - meta/llama-3.3-70b-instruct   (latest)
      - mistralai/mixtral-8x7b-instruct-v0.1

    Args:
        temperature: Sampling temperature.
        max_tokens:  Max output tokens (capped at NVIDIA_MAX_OUTPUT_TOKENS).

    Returns:
        ChatOpenAI instance pointing at NVIDIA NIM endpoint.
    """
    from langchain_openai import ChatOpenAI

    safe_tokens = min(max_tokens, NVIDIA_MAX_OUTPUT_TOKENS)

    logger.info(
        "NVIDIA NIM: model=%s  tokens=%d  base_url=%s",
        settings.NVIDIA_MODEL,
        safe_tokens,
        settings.NVIDIA_BASE_URL,
    )

    return ChatOpenAI(
        model       = settings.NVIDIA_MODEL,
        api_key     = settings.NVIDIA_API_KEY,
        base_url    = settings.NVIDIA_BASE_URL,
        temperature = temperature,
        max_tokens  = safe_tokens,
        timeout     = settings.LLM_REQUEST_TIMEOUT,
        max_retries = 0,   # Retries handled by BaseAgent._safe_invoke
    )


def _build_groq(temperature: float, max_tokens: int) -> Any:
    """Build Groq LLM via OpenAI-compatible endpoint."""
    from langchain_openai import ChatOpenAI

    safe_tokens = min(max_tokens, 16_000)

    return ChatOpenAI(
        model       = settings.GROQ_MODEL,
        api_key     = settings.GROQ_API_KEY,
        base_url    = "https://api.groq.com/openai/v1",
        temperature = temperature,
        max_tokens  = safe_tokens,
        timeout     = settings.LLM_REQUEST_TIMEOUT,
        max_retries = 2,
    )


def _build_gemini(temperature: float, max_tokens: int) -> Any:
    """Build Google Gemini chat model."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model             = settings.GEMINI_MODEL,
        google_api_key    = settings.GEMINI_API_KEY,
        temperature       = temperature,
        max_output_tokens = max_tokens,
    )


def _build_ollama(temperature: float, max_tokens: int) -> Any:
    """Build local Ollama chat model."""
    try:
        from langchain_ollama import ChatOllama
    except ImportError:
        from langchain_community.chat_models import ChatOllama  # type: ignore

    return ChatOllama(
        model       = settings.OLLAMA_MODEL,
        base_url    = settings.OLLAMA_BASE_URL,
        temperature = temperature,
        num_predict = max_tokens,
    )


def _build_together(temperature: float, max_tokens: int) -> Any:
    """Build Together AI chat model."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model       = settings.TOGETHER_MODEL,
        api_key     = settings.TOGETHER_API_KEY,
        base_url    = "https://api.together.xyz/v1",
        temperature = temperature,
        max_tokens  = max_tokens,
        timeout     = settings.LLM_REQUEST_TIMEOUT,
    )


def _build_openai(temperature: float, max_tokens: int) -> Any:
    """Build OpenAI chat model."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model       = settings.OPENAI_MODEL,
        api_key     = settings.OPENAI_API_KEY,
        temperature = temperature,
        max_tokens  = max_tokens,
        timeout     = settings.LLM_REQUEST_TIMEOUT,
    )