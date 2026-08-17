from collections.abc import Callable
from typing import Any


def _create_openai(model_name: str | None, api_key: str | None) -> Any:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_name or "gpt-4o-mini", api_key=api_key, temperature=0.0
    )


def _create_gemini(model_name: str | None, api_key: str | None) -> Any:
    from langchain_google_genai import ChatGoogleGenerativeAI

    gemini_model = model_name or "gemini-1.5-flash"
    if model_name and model_name.lower() == "pro":
        gemini_model = "gemini-1.5-pro"
    return ChatGoogleGenerativeAI(
        model=gemini_model, google_api_key=api_key, temperature=0.0
    )


def _create_groq(model_name: str | None, api_key: str | None) -> Any:
    try:
        from langchain_groq import ChatGroq
    except ImportError:
        raise NotImplementedError(
            "Groq provider requires langchain-groq. Please install langchain-groq."
        )
    return ChatGroq(
        model=model_name or "llama-3.1-8b-instant", api_key=api_key, temperature=0.0
    )


def _create_openrouter(model_name: str | None, api_key: str | None) -> Any:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_name or "meta-llama/llama-3.1-8b-instruct",
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        temperature=0.0,
    )


def _create_lmstudio(model_name: str | None, api_key: str | None) -> Any:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_name or "model-identifier",
        api_key=api_key or "lm-studio",
        base_url="http://localhost:1234/v1",
        temperature=0.0,
    )


def _create_anthropic(model_name: str | None, api_key: str | None) -> Any:
    raise NotImplementedError(
        "Anthropic provider is not fully integrated. Please install langchain-anthropic."
    )


_PROVIDER_CREATORS: dict[str, Callable[[str | None, str | None], Any]] = {
    "openai": _create_openai,
    "gemini": _create_gemini,
    "groq": _create_groq,
    "openrouter": _create_openrouter,
    "lmstudio": _create_lmstudio,
    "anthropic": _create_anthropic,
}


def instantiate_llm(
    provider: str, model_name: str | None, api_key: str | None = None
) -> Any:
    """
    Factory method to instantiate a LangChain Chat Model client based on the provider name.
    Centralizes all LLM client creations for the project.
    """
    if provider != "lmstudio" and not api_key:
        raise ValueError(f"No LLM API key configured for provider '{provider}'.")

    creator = _PROVIDER_CREATORS.get(provider)
    if not creator:
        raise ValueError(f"Unsupported LLM provider: {provider}")

    return creator(model_name, api_key)
