from __future__ import annotations

import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class User:
    id: int
    last_name: str
    first_name: str
    middle_name: str
    full_name: str
    role_name: str
    role_id: int
    phone: str
    email: str
    login: str
    password_hash: str
    created_at: str


class AuthService:

    def __init__(self, db_config):
        self.db_config = db_config
        self.logger = logger
        self.connection = None

    def connect(self) -> bool:
        try:
            self.connection = psycopg2.connect(
                host=self.db_config.host,
                port=self.db_config.port,
                database=self.db_config.database,
                user=self.db_config.user,
                password=self.db_config.password,
                cursor_factory=RealDictCursor
            )
            return True
        except Exception as e:
            self.logger.error(f"Ошибка подключения к базе данных: {e}")
            return False

    def authenticate(self, login: str, password: str) -> Optional[User]:
        try:
            if not self.connection:
                if not self.connect():
                    return None

            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT login, password_hash FROM users WHERE login = %s",
                    (login,)
                )
                user_data = cursor.fetchone()

                if not user_data:
                    return None

                cursor.execute(
                    "SELECT password_hash = crypt(%s, password_hash) as valid FROM users WHERE login = %s",
                    (password, login)
                )
                is_valid = cursor.fetchone()

                if not is_valid or not is_valid['valid']:
                    return None

                cursor.execute("""
                    SELECT
                        u.id,
                        u.last_name,
                        u.first_name,
                        u.middle_name,
                        CONCAT(u.last_name, ' ', u.first_name, ' ', COALESCE(u.middle_name, '')) AS full_name,
                        r.name AS role_name,
                        u.role_id,
                        u.phone,
                        u.email,
                        u.login,
                        u.password_hash,
                        u.created_at
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.login = %s
                """, (login,))

                user_row = cursor.fetchone()
                if user_row:
                    return User(**user_row)

        except Exception as e:
            self.logger.error(f"Ошибка аутентификации: {e}")

        return None

    def disconnect(self) -> None:
        if self.connection:
            self.connection.close()
