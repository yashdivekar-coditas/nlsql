"""Global enums shared across modules. Keep this file free of anything
module-specific — it's imported very widely, so it must never import
FROM a module (that would create circular imports)."""

from enum import StrEnum


class RoleEnum(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"
