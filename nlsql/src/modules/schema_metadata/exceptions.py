from src.core.exceptions import BadRequestError, ConflictError, NotFoundError


class SchemaMetadataNotFoundError(NotFoundError):
    def __init__(self, resource_id=None) -> None:
        super().__init__("SchemaMetadata", resource_id)


class SchemaMetadataAlreadyExistsError(ConflictError):
    def __init__(self, detail: str = "Already exists.") -> None:
        super().__init__("SchemaMetadata", detail)


class SchemaNotReadyError(BadRequestError):
    def __init__(self, connection_id) -> None:
        super().__init__(
            f"Schema metadata for connection (id={connection_id}) is not fully ingested. "
            "Please wait for ingestion to complete before executing queries."
        )
