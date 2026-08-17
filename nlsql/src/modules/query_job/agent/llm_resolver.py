from typing import Any
from uuid import UUID

from src.core.llm_factory import instantiate_llm
from src.core.security import decrypt_password
from src.modules.connection.repositories.connection import ConnectionRepository


async def resolve_llm(role: str, state: dict) -> Any:
    """
    Resolve and instantiate LLM client for a specific role dynamically.
    Fetches the connection parameters from the DB on-the-fly and decrypts the keys,
    preventing plain text API keys from being serialized/checkpointed in graph state.
    """
    connection_id = UUID(state["connection_id"])
    repo = ConnectionRepository()
    db_conn = await repo.get_raw_with_configs(connection_id)

    overrides = state.get("config_overrides") or {}

    # 1. Resolve Provider
    provider = overrides.get(f"{role}_provider")
    if not provider or provider == "default":
        role_config = next(
            (c for c in db_conn.llm_configs if c.agent_role == role), None
        )
        if role_config:
            provider = role_config.provider
        else:
            default_config = next(
                (c for c in db_conn.llm_configs if c.agent_role == "default"), None
            )
            if default_config:
                provider = default_config.provider

    # 2. Resolve Model Name
    model_name = overrides.get(f"{role}_model")
    if not model_name:
        role_config = next(
            (c for c in db_conn.llm_configs if c.agent_role == role), None
        )
        if role_config:
            model_name = role_config.model_name
        else:
            default_config = next(
                (c for c in db_conn.llm_configs if c.agent_role == "default"), None
            )
            if default_config:
                model_name = default_config.model_name

    # 3. Resolve API Key
    role_config = next((c for c in db_conn.llm_configs if c.agent_role == role), None)
    if role_config and role_config.encrypted_api_key:
        api_key = decrypt_password(role_config.encrypted_api_key)
    else:
        default_config = next(
            (c for c in db_conn.llm_configs if c.agent_role == "default"), None
        )
        if default_config and default_config.encrypted_api_key:
            api_key = decrypt_password(default_config.encrypted_api_key)
        else:
            api_key = None

    if not provider or provider == "default":
        raise ValueError(f"Please configure a specific LLM provider for role '{role}'.")

    return instantiate_llm(provider, model_name, api_key)
