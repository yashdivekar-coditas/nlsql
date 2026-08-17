from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AliasChoices, Field, model_validator

from src.shared.schemas.base import BaseSchema, PaginationFilterSchema


class ConnectionFilterSchema(PaginationFilterSchema):
    name_ilike: str | None = None
    type_eq: Literal["direct", "indirect"] | None = None
    user_id_eq: UUID | None = None


class LLMAgentConfig(BaseSchema):
    provider: Literal["openai", "gemini", "anthropic", "groq", "openrouter", "lmstudio"]
    model: str
    api_key: str | None = None


class ConnectionCreateDirect(BaseSchema):
    name: str
    type: Literal["direct"] = "direct"
    host: str
    port: int = 5432
    db_name: str
    username: str
    password: str = Field(..., validation_alias=AliasChoices("password", "db_password"))

    llm: LLMAgentConfig | None = None
    generator: LLMAgentConfig | None = None
    validator: LLMAgentConfig | None = None
    summarizer: LLMAgentConfig | None = None

    @model_validator(mode="after")
    def validate_llm_config(self) -> "ConnectionCreateDirect":
        has_default = self.llm is not None
        has_all_roles = (
            self.generator is not None
            and self.validator is not None
            and self.summarizer is not None
        )
        if not has_default and not has_all_roles:
            raise ValueError(
                "You must configure either a default LLM ('llm') OR all three role-specific agents ('generator', 'validator', 'summarizer')."
            )
        return self


class ConnectionCreateIndirect(BaseSchema):
    name: str
    type: Literal["indirect"]
    callback_url: str
    auth_token: str | None = None

    llm: LLMAgentConfig | None = None
    generator: LLMAgentConfig | None = None
    validator: LLMAgentConfig | None = None
    summarizer: LLMAgentConfig | None = None

    @model_validator(mode="after")
    def validate_llm_config(self) -> "ConnectionCreateIndirect":
        has_default = self.llm is not None
        has_all_roles = (
            self.generator is not None
            and self.validator is not None
            and self.summarizer is not None
        )
        if not has_default and not has_all_roles:
            raise ValueError(
                "You must configure either a default LLM ('llm') OR all three role-specific agents ('generator', 'validator', 'summarizer')."
            )
        return self


ConnectionCreate = Annotated[
    ConnectionCreateDirect | ConnectionCreateIndirect, Field(discriminator="type")
]


class ConnectionUpdate(BaseSchema):
    name: str | None = None
    host: str | None = None
    port: int | None = None
    db_name: str | None = None
    username: str | None = None
    password: str | None = Field(
        None, validation_alias=AliasChoices("password", "db_password")
    )
    callback_url: str | None = None
    auth_token: str | None = None

    llm: LLMAgentConfig | None = None
    generator: LLMAgentConfig | None = None
    validator: LLMAgentConfig | None = None
    summarizer: LLMAgentConfig | None = None


class ConnectionResponse(BaseSchema):
    id: UUID
    name: str
    type: Literal["direct", "indirect"]
    host: str | None = None
    port: int | None = None
    db_name: str | None = None
    username: str | None = None
    callback_url: str | None = None
    has_password: bool = False

    llm_provider: (
        Literal["openai", "gemini", "anthropic", "groq", "openrouter", "lmstudio"]
        | None
    ) = None
    has_llm_api_key: bool = False

    generator_provider: (
        Literal["openai", "gemini", "anthropic", "groq", "openrouter", "lmstudio"]
        | None
    ) = None
    generator_model: str | None = None
    has_generator_api_key: bool = False

    validator_provider: (
        Literal["openai", "gemini", "anthropic", "groq", "openrouter", "lmstudio"]
        | None
    ) = None
    validator_model: str | None = None
    has_validator_api_key: bool = False

    summarizer_provider: (
        Literal["openai", "gemini", "anthropic", "groq", "openrouter", "lmstudio"]
        | None
    ) = None
    summarizer_model: str | None = None
    has_summarizer_api_key: bool = False

    @model_validator(mode="before")
    @classmethod
    def from_orm_model(cls, data: Any) -> Any:
        if not hasattr(data, "id"):
            return data

        res = {
            "id": data.id,
            "name": data.name,
            "type": data.type,
            "host": data.direct_config.host if data.direct_config else None,
            "port": data.direct_config.port if data.direct_config else None,
            "db_name": data.direct_config.db_name if data.direct_config else None,
            "username": data.direct_config.username if data.direct_config else None,
            "callback_url": data.indirect_config.callback_url
            if data.indirect_config
            else None,
            "has_password": bool(
                data.direct_config and data.direct_config.encrypted_password
            ),
        }

        llm_configs = {c.agent_role: c for c in getattr(data, "llm_configs", [])}

        default_config = llm_configs.get("default")
        res["llm_provider"] = default_config.provider if default_config else None
        res["has_llm_api_key"] = bool(
            default_config and default_config.encrypted_api_key
        )

        for role in ["generator", "validator", "summarizer"]:
            config = llm_configs.get(role)
            res[f"{role}_provider"] = config.provider if config else None
            res[f"{role}_model"] = config.model_name if config else None
            res[f"{role}_has_api_key"] = bool(config and config.encrypted_api_key)

        return res
