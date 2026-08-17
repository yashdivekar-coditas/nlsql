"""
NLSQL Database Seeding Script
==============================
Seeds three users (super_admin, admin, regular user), one direct connection
per user (pointing at the nlsql DB for local testing), and one session per user.

Usage (from nlsql/ directory):
    uv run python seed.py

To wipe all seed data and re-seed:
    uv run python seed.py --reset

After seeding, all IDs are printed so you can copy-paste them into the
manual-testing curl commands in TESTING.md.
"""

import asyncio
import os
import sys
from uuid import uuid4

# Force the src package on the path so imports resolve correctly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from sqlalchemy import delete, select

from src.core.db.session import async_session_factory
from src.core.security import encrypt_password
from src.modules.auth.models.user import User
from src.modules.auth.services.auth_service import AuthService
from src.modules.connection.models.connection import Connection
from src.modules.connection.models.connection_direct_config import (
    ConnectionDirectConfig,
)
from src.modules.connection.models.connection_llm_config import ConnectionLLMConfig
from src.modules.session.models.session import Session
from src.shared.constants import RoleEnum

# ── Target DB for direct connections (defaults to the app DB itself for local dev) ──
TARGET_DB_HOST = os.getenv("DB_HOST", "localhost")
TARGET_DB_PORT = int(os.getenv("DB_PORT", "5432"))
TARGET_DB_NAME = os.getenv("DB_NAME", "nlsql")
TARGET_DB_USER = os.getenv("DB_USER", "postgres")
TARGET_DB_PASS = os.getenv("DB_PASSWORD", "postgres")

# ── LLM config attached to every connection (optional) ──────────────────────
LLM_PROVIDER = os.getenv("SEED_LLM_PROVIDER", "openai")
LLM_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL = os.getenv("SQL_GENERATOR_MODEL", "gpt-4o-mini")

# ── Seed users ────────────────────────────────────────────────────────────────
SEED_USERS = [
    {
        "name": "Super Admin",
        "email": "superadmin@nlsql.local",
        "password": "SuperAdmin1!",
        "role": RoleEnum.SUPER_ADMIN,
        "connection_name": "SuperAdmin Direct DB",
        "session_name": "SuperAdmin Test Session",
    },
    {
        "name": "Admin User",
        "email": "admin@nlsql.local",
        "password": "AdminUser1!",
        "role": RoleEnum.ADMIN,
        "connection_name": "Admin Direct DB",
        "session_name": "Admin Test Session",
    },
    {
        "name": "Regular User",
        "email": "user@nlsql.local",
        "password": "RegUser1234!",
        "role": RoleEnum.USER,
        "connection_name": "User Direct DB",
        "session_name": "User Test Session",
    },
]


async def reset(session) -> None:
    """Wipe all seed data in dependency order."""
    seed_emails = [u["email"] for u in SEED_USERS]
    users = (
        (await session.execute(select(User).where(User.email.in_(seed_emails))))
        .scalars()
        .all()
    )

    if not users:
        print("[INFO]  No seed data found to reset.")
        return

    user_ids = [u.id for u in users]

    # Sessions are FK-chained; delete in order
    await session.execute(delete(Session).where(Session.user_id.in_(user_ids)))
    conn_rows = (
        (
            await session.execute(
                select(Connection).where(Connection.user_id.in_(user_ids))
            )
        )
        .scalars()
        .all()
    )
    conn_ids = [c.id for c in conn_rows]
    if conn_ids:
        await session.execute(
            delete(ConnectionDirectConfig).where(
                ConnectionDirectConfig.connection_id.in_(conn_ids)
            )
        )
        await session.execute(
            delete(ConnectionLLMConfig).where(
                ConnectionLLMConfig.connection_id.in_(conn_ids)
            )
        )
        await session.execute(delete(Connection).where(Connection.id.in_(conn_ids)))
    await session.execute(delete(User).where(User.id.in_(user_ids)))
    await session.flush()
    print(f"[OK]   Reset: wiped {len(users)} user(s) and all their related data.\n")


async def upsert_user(session, spec: dict) -> tuple:
    """Create or skip a user, then always create a fresh connection + session."""
    # ── User ──────────────────────────────────────────────────────────────────
    existing = (
        (await session.execute(select(User).where(User.email == spec["email"])))
        .scalars()
        .first()
    )

    if existing:
        user = existing
        print(f"[SKIP] User already exists: {user.email}  ({user.role})")
    else:
        user = User(
            name=spec["name"],
            email=spec["email"],
            hashed_password=AuthService.hash_password(spec["password"]),
            role=spec["role"],
        )
        session.add(user)
        await session.flush()
        print(f"[OK]   Created user ({user.role}): {user.email}")

    # ── Connection ────────────────────────────────────────────────────────────
    conn = Connection(
        id=uuid4(),
        user_id=user.id,
        name=spec["connection_name"],
        type="direct",
    )
    session.add(conn)
    await session.flush()

    direct_cfg = ConnectionDirectConfig(
        id=uuid4(),
        connection_id=conn.id,
        host=TARGET_DB_HOST,
        port=TARGET_DB_PORT,
        db_name=TARGET_DB_NAME,
        username=TARGET_DB_USER,
        encrypted_password=encrypt_password(TARGET_DB_PASS),
    )
    session.add(direct_cfg)

    if LLM_API_KEY:
        llm_cfg = ConnectionLLMConfig(
            id=uuid4(),
            connection_id=conn.id,
            agent_role="default",
            provider=LLM_PROVIDER,
            model_name=LLM_MODEL,
            encrypted_api_key=encrypt_password(LLM_API_KEY),
        )
        session.add(llm_cfg)

    # ── Session ───────────────────────────────────────────────────────────────
    sess = Session(
        id=uuid4(),
        name=spec["session_name"],
        connection_id=conn.id,
        user_id=user.id,
        config_overrides_json={},
    )
    session.add(sess)
    await session.flush()

    return user, conn, sess


async def seed(do_reset: bool = False) -> None:
    async with async_session_factory() as session:
        if do_reset:
            await reset(session)

        results = []
        for spec in SEED_USERS:
            user, conn, sess = await upsert_user(session, spec)
            results.append((spec, user, conn, sess))

        llm_note = (
            f"provider={LLM_PROVIDER}, model={LLM_MODEL}"
            if LLM_API_KEY
            else "WARN: No OPENAI_API_KEY set — no LLM config attached"
        )
        await session.commit()

    # ── Summary ───────────────────────────────────────────────────────────────
    print()
    print("=" * 68)
    print("  SEED COMPLETE")
    print(f"  LLM Config : {llm_note}")
    print("=" * 68)
    for spec, user, conn, sess in results:
        print(f"\n  [{spec['role'].upper()}]")
        print(f"    Email      : {spec['email']}")
        print(f"    Password   : {spec['password']}")
        print(f"    User ID    : {user.id}")
        print(f"    Conn ID    : {conn.id}")
        print(f"    Session ID : {sess.id}")
    print("\n" + "=" * 68)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reset", action="store_true", help="Wipe existing seed data before re-seeding"
    )
    args = parser.parse_args()
    asyncio.run(seed(do_reset=args.reset))
