from __future__ import annotations

import logging
import threading
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5432
    database: str = "hr_department"
    user: str = "postgres"
    password: str = "1"


class DBClient:

    def __init__(self, config: DBConfig):
        self.config = config
        self.logger = logger
        self.connection = None
        self._lock = threading.Lock()

    def connect(self) -> bool:
        try:
            self.connection = psycopg2.connect(
                host=self.config.host,
                port=self.config.port,
                database=self.config.database,
                user=self.config.user,
                password=self.config.password,
                cursor_factory=RealDictCursor
            )
            self.logger.info(f"Подключено к базе данных {self.config.database}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка подключения к базе данных: {e}")
            return False

    def disconnect(self) -> None:
        if self.connection:
            self.connection.close()
            self.logger.info("Отключено от базы данных")

    def force_disconnect(self) -> None:
        try:
            if self.connection:
                self.connection.close()
                self.connection = None
        except Exception:
            pass

    def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        with self._lock:
            try:
                if not self.connection:
                    self.logger.error("Соединение с базой данных не установлено")
                    return []

                with self.connection.cursor() as cursor:
                    cursor.execute(query, params)
                    query_upper = query.strip().upper()
                    if query_upper.startswith('SELECT') or 'RETURNING' in query_upper:
                        return cursor.fetchall()
                    else:
                        self.connection.commit()
                        return []
            except Exception as e:
                self.logger.error(f"Ошибка выполнения запроса: {e}")
                if self.connection:
                    self.connection.rollback()
                return []

    def test_connection(self) -> bool:
        try:
            if not self.connection:
                return self.connect()

            with self.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            self.logger.error(f"Ошибка тестового подключения: {e}")
            return False

    def get_employees(self) -> List[Dict[str, Any]]:
        query = "SELECT * FROM employees ORDER BY last_name, first_name"
        return self.execute_query(query)

    def add_employee(self, last_name: str, first_name: str, middle_name: str, age: int, phone: str, email: str,
                    birth_date: str, hire_date: str, gender_id: int = 1, department_id: int = 1,
                    status_id: int = 1, employment_form_id: int = 1, work_format_id: int = 1,
                    section_id: Optional[int] = None) -> bool:
        query = """
        INSERT INTO employees (last_name, first_name, middle_name, age, phone, email, birth_date, hire_date,
                              gender_id, department_id, status_id, employment_form_id, work_format_id, section_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        try:
            self.execute_query(query, (last_name, first_name, middle_name, age, phone, email, birth_date, hire_date,
                                      gender_id, department_id, status_id, employment_form_id, work_format_id, section_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка добавления сотрудника: {e}")
            return False

    def update_employee(self, employee_id: int, last_name: str, first_name: str, middle_name: str, age: int,
                       phone: str, email: str, birth_date: str, hire_date: str) -> bool:
        query = """
        UPDATE employees
        SET last_name = %s, first_name = %s, middle_name = %s, age = %s,
            phone = %s, email = %s, birth_date = %s, hire_date = %s
        WHERE id = %s
        """
        try:
            self.execute_query(query, (last_name, first_name, middle_name, age, phone, email, birth_date, hire_date, employee_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления сотрудника: {e}")
            return False

    def delete_employee(self, employee_id: int) -> bool:
        query = "DELETE FROM employees WHERE id = %s"
        try:
            self.execute_query(query, (employee_id,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка удаления сотрудника: {e}")
            return False

    def get_users(self) -> List[Dict[str, Any]]:
        query = """
        SELECT u.id, u.last_name, u.first_name, u.middle_name, u.phone, u.email, u.login, u.created_at,
               r.name as role_name
        FROM users u
        JOIN roles r ON u.role_id = r.id
        ORDER BY u.last_name, u.first_name
        """
        return self.execute_query(query)

    def add_user(self, last_name: str, first_name: str, middle_name: str, phone: str, email: str,
                 login: str, password: str, role_id: int = 2) -> bool:
        query = """
        INSERT INTO users (last_name, first_name, middle_name, phone, email, login, password_hash, role_id)
        VALUES (%s, %s, %s, %s, %s, %s, crypt(%s, gen_salt('bf')), %s)
        """
        try:
            self.execute_query(query, (last_name, first_name, middle_name, phone, email, login, password, role_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка добавления пользователя: {e}")
            return False

    def update_user(self, user_id: int, last_name: str, first_name: str, middle_name: str,
                   phone: str, email: str, login: str, role_id: int) -> bool:
        query = """
        UPDATE users
        SET last_name = %s, first_name = %s, middle_name = %s, phone = %s, email = %s, login = %s, role_id = %s
        WHERE id = %s
        """
        try:
            self.execute_query(query, (last_name, first_name, middle_name, phone, email, login, role_id, user_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления пользователя: {e}")
            return False

    def update_user_password(self, user_id: int, password: str) -> bool:
        query = "UPDATE users SET password_hash = crypt(%s, gen_salt('bf')) WHERE id = %s"
        try:
            self.execute_query(query, (password, user_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления пароля пользователя: {e}")
            return False

    def delete_user(self, user_id: int) -> bool:
        query = "DELETE FROM users WHERE id = %s"
        try:
            self.execute_query(query, (user_id,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка удаления пользователя: {e}")
            return False

    def get_roles(self) -> List[Dict[str, Any]]:
        query = "SELECT * FROM roles ORDER BY name"
        return self.execute_query(query)

    def add_role(self, name: str) -> bool:
        query = "INSERT INTO roles (name) VALUES (%s)"
        try:
            self.execute_query(query, (name,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка добавления роли: {e}")
            return False

    def update_role(self, role_id: int, name: str) -> bool:
        query = "UPDATE roles SET name = %s WHERE id = %s"
        try:
            self.execute_query(query, (name, role_id))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления роли: {e}")
            return False

    def delete_role(self, role_id: int) -> bool:
        query = "DELETE FROM roles WHERE id = %s"
        try:
            self.execute_query(query, (role_id,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка удаления роли: {e}")
            return False

    def ensure_registration_requests_table(self) -> bool:
        query = """
        CREATE TABLE IF NOT EXISTS registration_requests (
            id SERIAL PRIMARY KEY,
            last_name VARCHAR(100) NOT NULL,
            first_name VARCHAR(100) NOT NULL,
            middle_name VARCHAR(100),
            phone VARCHAR(50) NOT NULL,
            email VARCHAR(255) NOT NULL,
            login VARCHAR(100) NOT NULL,
            password_hash TEXT NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            reviewed_by INTEGER REFERENCES users(id),
            review_comment TEXT,
            reviewed_at TIMESTAMP,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы заявок регистрации: {e}")
            return False

    def ensure_password_recovery_requests_table(self) -> bool:
        query = """
        CREATE TABLE IF NOT EXISTS password_recovery_requests (
            id SERIAL PRIMARY KEY,
            login VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL,
            new_password_hash TEXT NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'pending',
            reviewed_by INTEGER REFERENCES users(id),
            review_comment TEXT,
            reviewed_at TIMESTAMP,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы заявок на восстановление пароля: {e}")
            return False

    def ensure_app_settings_table(self) -> bool:
        """Create centralized app settings table if not exists."""
        query = """
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            payload JSONB NOT NULL,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы app_settings: {e}")
            return False

    def get_app_settings(self, key: str) -> Optional[Dict[str, Any]]:
        """Get app settings payload by key."""
        if not self.ensure_app_settings_table():
            return None
        query = "SELECT payload FROM app_settings WHERE key = %s LIMIT 1"
        try:
            rows = self.execute_query(query, (key,))
            if not rows:
                return None
            payload = rows[0].get("payload")
            if isinstance(payload, dict):
                return payload
            if isinstance(payload, str):
                return json.loads(payload)
        except Exception as e:
            self.logger.error(f"Ошибка чтения app_settings[{key}]: {e}")
        return None

    def save_app_settings(self, key: str, payload: Dict[str, Any]) -> bool:
        """Save app settings payload by key."""
        if not self.ensure_app_settings_table():
            return False
        query = """
        INSERT INTO app_settings (key, payload, updated_at)
        VALUES (%s, %s::jsonb, CURRENT_TIMESTAMP)
        ON CONFLICT (key)
        DO UPDATE SET
            payload = EXCLUDED.payload,
            updated_at = CURRENT_TIMESTAMP
        """
        try:
            self.execute_query(query, (key, json.dumps(payload, ensure_ascii=False)))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка сохранения app_settings[{key}]: {e}")
            return False

    def create_registration_request(
        self,
        last_name: str,
        first_name: str,
        middle_name: str,
        phone: str,
        email: str,
        login: str,
        password: str,
    ) -> bool:
        try:
            if not self.ensure_registration_requests_table():
                return False

            duplicate_user_query = "SELECT 1 FROM users WHERE login = %s OR email = %s LIMIT 1"
            if self.execute_query(duplicate_user_query, (login, email)):
                self.logger.error("Пользователь с таким логином или email уже существует")
                return False

            duplicate_request_query = """
            SELECT 1
            FROM registration_requests
            WHERE (login = %s OR email = %s) AND status = 'pending'
            LIMIT 1
            """
            if self.execute_query(duplicate_request_query, (login, email)):
                self.logger.error("Заявка с таким логином или email уже отправлена")
                return False

            insert_query = """
            INSERT INTO registration_requests (
                last_name, first_name, middle_name, phone, email, login, password_hash, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, crypt(%s, gen_salt('bf')), 'pending')
            """
            self.execute_query(
                insert_query,
                (last_name, first_name, middle_name, phone, email, login, password),
            )
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания заявки на регистрацию: {e}")
            return False

    def get_pending_registration_requests(self) -> List[Dict[str, Any]]:
        if not self.ensure_registration_requests_table():
            return []
        query = """
        SELECT
            id,
            last_name,
            first_name,
            middle_name,
            CONCAT(last_name, ' ', first_name, ' ', COALESCE(middle_name, '')) AS full_name,
            phone,
            email,
            login,
            created_at
        FROM registration_requests
        WHERE status = 'pending'
        ORDER BY created_at DESC
        """
        return self.execute_query(query)

    def create_password_recovery_request(self, login: str, email: str, new_password: str) -> bool:
        try:
            if not self.ensure_password_recovery_requests_table():
                return False


            user_check_query = "SELECT id FROM users WHERE login = %s AND email = %s LIMIT 1"
            user_result = self.execute_query(user_check_query, (login, email))
            if not user_result:
                self.logger.error("Пользователь с таким логином и email не найден")
                return False


            duplicate_request_query = """
            SELECT 1
            FROM password_recovery_requests
            WHERE login = %s AND status = 'pending'
            LIMIT 1
            """
            if self.execute_query(duplicate_request_query, (login,)):
                self.logger.error("Заявка на восстановление пароля для этого логина уже отправлена")
                return False


            insert_query = """
            INSERT INTO password_recovery_requests (
                login, email, new_password_hash, status
            )
            VALUES (%s, %s, crypt(%s, gen_salt('bf')), 'pending')
            """
            self.execute_query(insert_query, (login, email, new_password))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания заявки на восстановление пароля: {e}")
            return False

    def get_pending_password_recovery_requests(self) -> List[Dict[str, Any]]:
        if not self.ensure_password_recovery_requests_table():
            return []
        query = """
        SELECT
            id,
            login,
            email,
            created_at
        FROM password_recovery_requests
        WHERE status = 'pending'
        ORDER BY created_at DESC
        """
        return self.execute_query(query)

    def approve_password_recovery_request(self, request_id: int, admin_user_id: int) -> bool:
        if not self.connection:
            self.logger.error("Соединение с базой данных не установлено")
            return False
        if not self.ensure_password_recovery_requests_table():
            return False

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM password_recovery_requests
                    WHERE id = %s AND status = 'pending'
                    FOR UPDATE
                    """,
                    (request_id,),
                )
                request_row = cursor.fetchone()
                if not request_row:
                    self.connection.rollback()
                    return False


                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s
                    WHERE login = %s
                    """,
                    (request_row["new_password_hash"], request_row["login"]),
                )


                cursor.execute(
                    """
                    UPDATE password_recovery_requests
                    SET status = 'approved',
                        reviewed_by = %s,
                        reviewed_at = NOW()
                    WHERE id = %s
                    """,
                    (admin_user_id, request_id),
                )

                self.connection.commit()
                return True
        except Exception as e:
            self.logger.error(f"Ошибка одобрения заявки на восстановление пароля: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def reject_password_recovery_request(self, request_id: int, admin_user_id: int, comment: str = "") -> bool:
        if not self.connection:
            self.logger.error("Соединение с базой данных не установлено")
            return False
        if not self.ensure_password_recovery_requests_table():
            return False

        query = """
        UPDATE password_recovery_requests
        SET status = 'rejected',
            reviewed_by = %s,
            review_comment = %s,
            reviewed_at = NOW()
        WHERE id = %s AND status = 'pending'
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (admin_user_id, comment, request_id))
                updated = cursor.rowcount
                self.connection.commit()
                return updated > 0
        except Exception as e:
            self.logger.error(f"Ошибка отклонения заявки на восстановление пароля: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def approve_registration_request(self, request_id: int, admin_user_id: int, role_id: int = 2) -> bool:
        if not self.connection:
            self.logger.error("Соединение с базой данных не установлено")
            return False
        if not self.ensure_registration_requests_table():
            return False

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM registration_requests
                    WHERE id = %s AND status = 'pending'
                    FOR UPDATE
                    """,
                    (request_id,),
                )
                request_row = cursor.fetchone()
                if not request_row:
                    self.connection.rollback()
                    return False

                cursor.execute(
                    """
                    SELECT 1
                    FROM users
                    WHERE login = %s OR email = %s
                    LIMIT 1
                    """,
                    (request_row["login"], request_row["email"]),
                )
                if cursor.fetchone():
                    self.connection.rollback()
                    return False

                cursor.execute(
                    """
                    INSERT INTO users (
                        last_name,
                        first_name,
                        middle_name,
                        phone,
                        email,
                        login,
                        password_hash,
                        role_id
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        request_row["last_name"],
                        request_row["first_name"],
                        request_row.get("middle_name"),
                        request_row["phone"],
                        request_row["email"],
                        request_row["login"],
                        request_row["password_hash"],
                        role_id,
                    ),
                )

                cursor.execute(
                    """
                    UPDATE registration_requests
                    SET status = 'approved',
                        reviewed_by = %s,
                        reviewed_at = NOW()
                    WHERE id = %s
                    """,
                    (admin_user_id, request_id),
                )

                self.connection.commit()
                return True
        except Exception as e:
            self.logger.error(f"Ошибка одобрения заявки на регистрацию: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def reject_registration_request(self, request_id: int, admin_user_id: int, comment: str = "") -> bool:
        if not self.connection:
            self.logger.error("Соединение с базой данных не установлено")
            return False
        if not self.ensure_registration_requests_table():
            return False

        query = """
        UPDATE registration_requests
        SET status = 'rejected',
            reviewed_by = %s,
            review_comment = %s,
            reviewed_at = NOW()
        WHERE id = %s AND status = 'pending'
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (admin_user_id, comment, request_id))
                updated = cursor.rowcount
                self.connection.commit()
                return updated > 0
        except Exception as e:
            self.logger.error(f"Ошибка отклонения заявки на регистрацию: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def ensure_consideration_vacancies_table(self) -> bool:
        query = """
        CREATE TABLE IF NOT EXISTS consideration_vacancies (
            id SERIAL PRIMARY KEY,
            first_name VARCHAR(50) NOT NULL,
            last_name VARCHAR(50) NOT NULL,
            middle_name VARCHAR(50),
            title VARCHAR(100) NOT NULL,
            city VARCHAR(100) NOT NULL,
            age INTEGER,
            gender VARCHAR(20),
            total_experience INTEGER,
            education VARCHAR(100),
            employment_form VARCHAR(50),
            work_format VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы consideration_vacancies: {e}")
            return False

    def _candidate_exists(
        self,
        first_name: str,
        last_name: str,
        middle_name: Optional[str],
        title: str,
        city: str,
    ) -> bool:
        """Проверяет, существует ли уже кандидат с такими данными."""
        query = """
        SELECT 1 FROM consideration_vacancies
        WHERE first_name = %s AND last_name = %s AND middle_name IS NOT DISTINCT FROM %s
          AND title = %s AND city = %s
        LIMIT 1
        """
        try:
            result = self.execute_query(query, (first_name, last_name, middle_name, title, city))
            return bool(result and len(result) > 0)
        except Exception as e:
            self.logger.error(f"Ошибка проверки существования кандидата: {e}")
            return False

    def add_consideration_vacancy(
        self,
        first_name: str,
        last_name: str,
        middle_name: Optional[str],
        title: str,
        city: str,
        age: Optional[int],
        gender: Optional[str],
        total_experience: Optional[int],
        education: Optional[str],
        employment_form: Optional[str],
        work_format: Optional[str],
        created_at: Optional[str] = None,
    ) -> bool:
        if not self.ensure_consideration_vacancies_table():
            return False


        if self._candidate_exists(first_name, last_name, middle_name, title, city):
            self.logger.debug(f"Кандидат уже существует, пропускаем: {first_name} {last_name}, {title}")
            return False

        query = """
        INSERT INTO consideration_vacancies (
            first_name, last_name, middle_name, title, city, age,
            gender, total_experience, education, employment_form, work_format, created_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        try:
            self.execute_query(
                query,
                (
                    first_name,
                    last_name,
                    middle_name,
                    title,
                    city,
                    age,
                    gender,
                    total_experience,
                    education,
                    employment_form,
                    work_format,
                    created_at,
                ),
            )
            self.logger.debug(f"Сохранён кандидат: {first_name} {last_name}, {title}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка добавления кандидата {first_name} {last_name}: {e}")
            return False

    def add_candidate_from_resume(self, item: dict, resume: dict) -> bool:
        first_name = (resume.get("first_name", "") or "")[:50]
        last_name = (resume.get("last_name", "") or "")[:50]
        middle_name = (resume.get("middle_name") or "")[:50] if resume.get("middle_name") else None
        title = (resume.get("title", "") or "")[:100]
        city = (resume.get("area", {}).get("name", "") or "")[:100]

        if not first_name or not last_name:
            self.logger.warning(f"Пропущен кандидат без имени: first_name='{first_name}', last_name='{last_name}'")
            return False
        age = resume.get("age")
        gender = (resume.get("gender", {}).get("name") or "")[:20] if resume.get("gender") else None

        total_experience = None
        exp_data = resume.get("total_experience")
        if isinstance(exp_data, dict):
            total_experience = exp_data.get("months")
        elif isinstance(exp_data, int):
            total_experience = exp_data

        education_parts = []
        for edu in resume.get("education", {}).get("primary", []):
            if isinstance(edu, dict):
                name = edu.get("name", "")
                result = edu.get("result", "")
                if name:
                    part = name
                    if result:
                        part += f" ({result})"
                    education_parts.append(part)
        education = ", ".join(education_parts)[:100] if education_parts else None

        employment_parts = []
        for emp in resume.get("employment_form", []):
            if isinstance(emp, dict):
                name = emp.get("name")
                if name:
                    employment_parts.append(name)
            elif isinstance(emp, str):
                employment_parts.append(emp)
        employment_form = ", ".join(employment_parts)[:50] if employment_parts else None

        work_format_parts = []
        for wf in resume.get("work_format", []):
            if isinstance(wf, dict):
                name = wf.get("name")
                if name:
                    work_format_parts.append(name)
            elif isinstance(wf, str):
                work_format_parts.append(wf)
        work_format = ", ".join(work_format_parts)[:50] if work_format_parts else None

        created_at = item.get("created_at")

        return self.add_consideration_vacancy(
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            title=title,
            city=city,
            age=age,
            gender=gender,
            total_experience=total_experience,
            education=education,
            employment_form=employment_form,
            work_format=work_format,
            created_at=created_at,
        )



    def ensure_pipeline_tables(self) -> bool:
        """Create pipeline_stages and hiring_pipeline tables if not exist."""
        stages_query = """
        CREATE TABLE IF NOT EXISTS pipeline_stages (
            id SERIAL PRIMARY KEY,
            name VARCHAR(50) NOT NULL UNIQUE,
            sort_order INTEGER NOT NULL
        )
        """
        pipeline_query = """
        CREATE TABLE IF NOT EXISTS hiring_pipeline (
            id SERIAL PRIMARY KEY,
            vacancy_id INTEGER REFERENCES consideration_vacancies(id) ON DELETE CASCADE,
            manager_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            stage_id INTEGER REFERENCES pipeline_stages(id) NOT NULL DEFAULT 1,
            employee_id INTEGER UNIQUE REFERENCES employees(id) ON DELETE SET NULL,
            comments TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(stages_query)
            self.execute_query(pipeline_query)

            check_query = "SELECT COUNT(*) as cnt FROM pipeline_stages"
            result = self.execute_query(check_query)
            if result and result[0].get("cnt", 0) == 0:
                insert_stages = """
                INSERT INTO pipeline_stages (id, name, sort_order) VALUES
                (1, 'Новый', 1),
                (2, 'На рассмотрении', 2),
                (3, 'Собеседование', 3),
                (4, 'Нанят', 4),
                (5, 'Отклонен', 5)
                ON CONFLICT (id) DO NOTHING
                """
                self.execute_query(insert_stages)
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблиц hiring_pipeline: {e}")
            return False

    def get_pipeline_stages(self) -> List[Dict[str, Any]]:
        """Get all pipeline stages ordered by sort_order."""
        query = "SELECT * FROM pipeline_stages ORDER BY sort_order"
        return self.execute_query(query) or []

    def add_to_hiring_pipeline(
        self,
        vacancy_id: int,
        manager_id: int,
        stage_id: int = 1,
        comments: Optional[str] = None,
    ) -> Optional[int]:
        """Add candidate to hiring pipeline. Returns pipeline record id."""
        if not self.ensure_pipeline_tables():
            return None
        query = """
        INSERT INTO hiring_pipeline (vacancy_id, manager_id, stage_id, comments)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """
        try:
            result = self.execute_query(query, (vacancy_id, manager_id, stage_id, comments))
            if result:
                return result[0]["id"]
            return None
        except Exception as e:
            self.logger.error(f"Ошибка добавления в hiring_pipeline: {e}")
            return None

    def get_hiring_pipeline_by_manager(
        self,
        manager_id: int,
        is_supervisor: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Get hiring pipeline records.
        If is_supervisor=True - returns all records.
        Otherwise - returns only records for the specified manager.
        """
        if is_supervisor:
            query = """
            SELECT
                hp.id,
                hp.vacancy_id,
                hp.manager_id,
                hp.stage_id,
                hp.employee_id,
                hp.comments,
                hp.updated_at,
                cv.first_name,
                cv.last_name,
                cv.middle_name,
                cv.title as vacancy_title,
                cv.city,
                cv.age,
                cv.gender,
                cv.education,
                ps.name as stage_name,
                u.last_name as manager_last_name,
                u.first_name as manager_first_name
            FROM hiring_pipeline hp
            JOIN consideration_vacancies cv ON hp.vacancy_id = cv.id
            JOIN pipeline_stages ps ON hp.stage_id = ps.id
            LEFT JOIN users u ON hp.manager_id = u.id
            ORDER BY hp.updated_at DESC
            """
            return self.execute_query(query) or []
        else:
            query = """
            SELECT
                hp.id,
                hp.vacancy_id,
                hp.manager_id,
                hp.stage_id,
                hp.employee_id,
                hp.comments,
                hp.updated_at,
                cv.first_name,
                cv.last_name,
                cv.middle_name,
                cv.title as vacancy_title,
                cv.city,
                cv.age,
                cv.gender,
                cv.education,
                ps.name as stage_name,
                u.last_name as manager_last_name,
                u.first_name as manager_first_name
            FROM hiring_pipeline hp
            JOIN consideration_vacancies cv ON hp.vacancy_id = cv.id
            JOIN pipeline_stages ps ON hp.stage_id = ps.id
            LEFT JOIN users u ON hp.manager_id = u.id
            WHERE hp.manager_id = %s
            ORDER BY hp.updated_at DESC
            """
            return self.execute_query(query, (manager_id,)) or []

    def update_pipeline_stage(
        self,
        pipeline_id: int,
        manager_id: int,
        new_stage_id: int,
        is_supervisor: bool = False,
        hire_date: Optional[str] = None,
        department_id: Optional[int] = None,
        comments: Optional[str] = None,
    ) -> bool:
        """
        Update pipeline stage. If new_stage_id=4 (Hired), creates employee record.
        Returns True on success.
        """
        if not self.ensure_pipeline_tables():
            return False


        check_query = "SELECT manager_id, employee_id FROM hiring_pipeline WHERE id = %s"
        record = self.execute_query(check_query, (pipeline_id,))
        if not record:
            self.logger.error(f"Запись hiring_pipeline {pipeline_id} не найдена")
            return False

        record_manager_id = record[0].get("manager_id")
        existing_employee_id = record[0].get("employee_id")


        if not is_supervisor and record_manager_id != manager_id:
            self.logger.warning(f"Доступ запрещен: менеджер {manager_id} не может изменять запись {pipeline_id}")
            return False


        if new_stage_id == 4 and not existing_employee_id:

            vacancy_query = """
            SELECT cv.* FROM consideration_vacancies cv
            JOIN hiring_pipeline hp ON hp.vacancy_id = cv.id
            WHERE hp.id = %s
            """
            candidate_data = self.execute_query(vacancy_query, (pipeline_id,))
            if not candidate_data:
                self.logger.error(f"Не удалось получить данные кандидата для pipeline {pipeline_id}")
                return False

            cv = candidate_data[0]


            if not hire_date:
                self.logger.error("Дата найма (hire_date) обязательна для перевода в сотрудники")
                return False
            if not department_id:
                self.logger.error("Отдел (department_id) обязателен для перевода в сотрудники")
                return False



            gender_str = cv.get("gender", "")
            gender_id = 1
            if gender_str:
                gender_query = "SELECT id FROM genders WHERE name = %s LIMIT 1"
                gender_result = self.execute_query(gender_query, (gender_str,))
                if gender_result:
                    gender_id = gender_result[0].get("id", 1)


            phone = cv.get("phone") or ""
            email = cv.get("email") or ""
            birth_date = cv.get("birth_date") or hire_date

            employee_id = self._create_employee_from_candidate(
                first_name=cv.get("first_name", ""),
                last_name=cv.get("last_name", ""),
                middle_name=cv.get("middle_name"),
                age=cv.get("age"),
                phone=phone,
                email=email,
                birth_date=birth_date,
                hire_date=hire_date,
                gender_id=gender_id,
                department_id=department_id,
            )

            if not employee_id:
                self.logger.error(f"Не удалось создать сотрудника для pipeline {pipeline_id}")
                return False


            update_query = """
            UPDATE hiring_pipeline
            SET stage_id = %s, employee_id = %s, comments = COALESCE(%s, comments), updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """
            try:
                self.execute_query(update_query, (new_stage_id, employee_id, comments, pipeline_id))
                self.logger.info(f"Кандидат переведен в сотрудники: employee_id={employee_id}")


                delete_query = "DELETE FROM hiring_pipeline WHERE id = %s"
                self.execute_query(delete_query, (pipeline_id,))
                self.logger.info(f"Запись удалена из hiring_pipeline: pipeline_id={pipeline_id}")

                return True
            except Exception as e:
                self.logger.error(f"Ошибка обновления hiring_pipeline после создания сотрудника: {e}")
                return False


        update_query = """
        UPDATE hiring_pipeline
        SET stage_id = %s, comments = COALESCE(%s, comments), updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
        """
        try:
            self.execute_query(update_query, (new_stage_id, comments, pipeline_id))
            self.logger.info(f"Stage updated: pipeline_id={pipeline_id}, new_stage_id={new_stage_id}")
            print(f"[DEBUG DB] Stage updated: pipeline_id={pipeline_id}, new_stage_id={new_stage_id}, record_manager_id={record_manager_id}")


            stage_name_query = "SELECT name FROM pipeline_stages WHERE id = %s LIMIT 1"
            stage_result = self.execute_query(stage_name_query, (new_stage_id,))
            stage_name = stage_result[0]['name'] if stage_result else None
            self.logger.info(f"Resolved stage name: id={new_stage_id} -> '{stage_name}'")
            print(f"[DEBUG DB] Resolved stage name: id={new_stage_id} -> '{stage_name}'")

            if stage_name == 'Собеседование':
                self.logger.info(f"Interview stage triggered for pipeline_id={pipeline_id}, checking record_manager_id={record_manager_id}")
                print(f"[DEBUG DB] Interview stage triggered: pipeline_id={pipeline_id}, record_manager_id={record_manager_id}")


                if record_manager_id is None:
                    self.logger.warning(f"Невозможно отправить уведомление: manager_id=NULL для pipeline_id={pipeline_id}. Кандидат переведен на 'Собеседование', но менеджер не назначен.")
                else:

                    user_check = self.execute_query("SELECT id FROM users WHERE id = %s LIMIT 1", (record_manager_id,))
                    if not user_check:
                        self.logger.warning(f"Невозможно отправить уведомление: пользователь с id={record_manager_id} не найден в таблице users. Проверьте целостность данных hiring_pipeline.")
                    else:

                        candidate_query = """
                        SELECT cv.first_name, cv.last_name, cv.title as vacancy_title
                        FROM hiring_pipeline hp
                        JOIN consideration_vacancies cv ON hp.vacancy_id = cv.id
                        WHERE hp.id = %s
                        """
                        candidate_data = self.execute_query(candidate_query, (pipeline_id,))
                        if candidate_data:
                            candidate = candidate_data[0]
                            candidate_name = f"{candidate['last_name']} {candidate['first_name']}"
                            vacancy_title = candidate['vacancy_title']
                            message = f"Кандидат {candidate_name} ({vacancy_title}) переведен на этап 'Собеседование'. Пожалуйста, свяжитесь с кандидатом."
                            notification_id = self.create_notification(record_manager_id, message)
                            self.logger.info(f"Уведомление отправлено: notification_id={notification_id}, user_id={record_manager_id}, message={message[:80]}...")
                        else:
                            self.logger.warning(f"Не удалось получить данные кандидата для уведомления: pipeline_id={pipeline_id}")


            if stage_name == 'Отказ':
                self.logger.info(f"Rejection stage triggered for pipeline_id={pipeline_id}, deleting record")
                print(f"[DEBUG DB] Rejection stage triggered: pipeline_id={pipeline_id}, deleting from hiring_pipeline")
                delete_query = "DELETE FROM hiring_pipeline WHERE id = %s"
                self.execute_query(delete_query, (pipeline_id,))
                self.logger.info(f"Кандидат удален из hiring_pipeline: pipeline_id={pipeline_id}")

            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления stage_id: {e}")
            return False

    def _create_employee_from_candidate(
        self,
        first_name: str,
        last_name: str,
        middle_name: Optional[str],
        age: Optional[int],
        phone: str,
        email: str,
        birth_date: str,
        hire_date: str,
        gender_id: int,
        department_id: int,
        status_id: int = 1,
        employment_form_id: int = 1,
        work_format_id: int = 1,
    ) -> Optional[int]:
        """Internal method to create employee from candidate data. Returns employee_id."""
        query = """
        INSERT INTO employees (
            first_name, last_name, middle_name, age, phone, email, birth_date, hire_date,
            gender_id, department_id, status_id, employment_form_id, work_format_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        try:
            result = self.execute_query(
                query,
                (
                    first_name, last_name, middle_name, age, phone, email,
                    birth_date, hire_date, gender_id, department_id,
                    status_id, employment_form_id, work_format_id,
                ),
            )
            if result:
                return result[0]["id"]
            return None
        except Exception as e:
            self.logger.error(f"Ошибка создания сотрудника: {e}")
            return None

    def create_hiring_funnel_view(self) -> bool:
        """Create SQL view for hiring funnel analytics."""

        drop_query = "DROP VIEW IF EXISTS view_hiring_funnel"

        create_query = """
        CREATE VIEW view_hiring_funnel AS
        SELECT
            hp.id AS pipeline_id,
            hp.vacancy_id,
            hp.manager_id,
            hp.stage_id,
            hp.employee_id,
            hp.comments,
            hp.updated_at,
            -- Candidate info from consideration_vacancies
            cv.first_name AS candidate_first_name,
            cv.last_name AS candidate_last_name,
            cv.middle_name AS candidate_middle_name,
            CONCAT(cv.last_name, ' ', cv.first_name, ' ', COALESCE(cv.middle_name, '')) AS candidate_full_name,
            cv.title AS vacancy_title,
            cv.city AS candidate_city,
            cv.age AS candidate_age,
            cv.gender AS candidate_gender,
            cv.education AS candidate_education,
            cv.total_experience AS candidate_experience,
            cv.employment_form AS candidate_employment_form,
            cv.work_format AS candidate_work_format,
            cv.created_at AS candidate_created_at,
            -- Stage info
            ps.name AS stage_name,
            ps.sort_order AS stage_order,
            -- Manager info
            u.last_name AS manager_last_name,
            u.first_name AS manager_first_name,
            CONCAT(u.last_name, ' ', u.first_name) AS manager_full_name,
            u.email AS manager_email,
            -- Employee info (if hired)
            e.id AS employee_id_ref,
            e.hire_date AS employee_hire_date,
            d.name AS employee_department,
            es.name AS employee_status
        FROM hiring_pipeline hp
        JOIN consideration_vacancies cv ON hp.vacancy_id = cv.id
        JOIN pipeline_stages ps ON hp.stage_id = ps.id
        LEFT JOIN users u ON hp.manager_id = u.id
        LEFT JOIN employees e ON hp.employee_id = e.id
        LEFT JOIN department d ON e.department_id = d.id
        LEFT JOIN employee_statuses es ON e.status_id = es.id
        ORDER BY ps.sort_order, hp.updated_at DESC
        """
        try:
            self.execute_query(drop_query)
            self.execute_query(create_query)
            self.logger.info("SQL view view_hiring_funnel создан успешно")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания view_hiring_funnel: {e}")
            return False

    def get_hiring_funnel(self, manager_id: int, is_supervisor: bool = False) -> List[Dict[str, Any]]:
        """
        Get hiring funnel data with access control.
        Supervisor sees all, manager sees only own records.
        """
        if is_supervisor:
            query = "SELECT * FROM view_hiring_funnel"
            return self.execute_query(query) or []
        else:
            query = "SELECT * FROM view_hiring_funnel WHERE manager_id = %s"
            return self.execute_query(query, (manager_id,)) or []

    def setup_hiring_pipeline(self) -> bool:
        """
        Complete setup of hiring pipeline system:
        - Creates tables (pipeline_stages, hiring_pipeline)
        - Inserts default stages
        - Creates indexes
        - Creates view_hiring_funnel
        Returns True on success.
        """
        try:

            if not self.ensure_pipeline_tables():
                return False


            index_queries = [
                "CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_manager ON hiring_pipeline(manager_id)",
                "CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_stage ON hiring_pipeline(stage_id)",
                "CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_employee ON hiring_pipeline(employee_id)",
                "CREATE INDEX IF NOT EXISTS idx_hiring_pipeline_updated ON hiring_pipeline(updated_at)",
            ]
            for query in index_queries:
                self.execute_query(query)


            if not self.create_hiring_funnel_view():
                return False

            self.logger.info("Hiring pipeline system setup completed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error setting up hiring pipeline: {e}")
            return False



    def ensure_notifications_table(self) -> bool:
        """Create notifications table if not exists."""
        query = """
        CREATE TABLE IF NOT EXISTS notifications (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            message TEXT NOT NULL,
            is_read BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)

            index_query = """
            CREATE INDEX IF NOT EXISTS idx_notifications_user_unread
            ON notifications(user_id)
            WHERE is_read = FALSE
            """
            self.execute_query(index_query)

            check = self.execute_query(
                "SELECT 1 FROM pg_tables WHERE tablename = 'notifications'"
            )
            if check and len(check) > 0:
                self.logger.info("Таблица notifications существует и доступна")
                return True
            else:
                self.logger.error("Таблица notifications не найдена после CREATE")
                return False
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы notifications: {e}")
            return False

    def create_notification(self, user_id: int, message: str) -> Optional[int]:
        """
        Create a notification for a user.
        Returns notification id on success, None on failure.
        """
        if not self.ensure_notifications_table():
            self.logger.error("Таблица notifications недоступна, уведомление не создано")
            return None

        query = """
        INSERT INTO notifications (user_id, message)
        VALUES (%s, %s)
        RETURNING id
        """
        try:
            result = self.execute_query(query, (user_id, message))
            if result:
                self.logger.info(f"Уведомление создано: user_id={user_id}, message={message[:50]}")
                return result[0]["id"]
            self.logger.error(f"INSERT notifications вернул пустой result: user_id={user_id}")
            return None
        except Exception as e:
            self.logger.error(f"Ошибка создания уведомления: {e}")
            return None

    def get_notifications(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get all notifications for a user, ordered by created_at DESC.
        """
        if not self.ensure_notifications_table():
            return []

        query = """
        SELECT id, user_id, message, is_read, created_at
        FROM notifications
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT %s
        """
        try:
            return self.execute_query(query, (user_id, limit)) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения уведомлений: {e}")
            return []

    def mark_notification_read(self, notification_id: int) -> bool:
        """
        Mark a notification as read.
        """
        query = """
        UPDATE notifications
        SET is_read = TRUE
        WHERE id = %s
        """
        try:
            self.execute_query(query, (notification_id,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка отметки уведомления как прочитанного: {e}")
            return False

    def delete_notification(self, notification_id: int) -> bool:
        """
        Delete a notification by ID.
        """
        query = """
        DELETE FROM notifications
        WHERE id = %s
        """
        try:
            self.execute_query(query, (notification_id,))
            return True
        except Exception as e:
            self.logger.error(f"Ошибка удаления уведомления: {e}")
            return False

    def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread notifications for a user.
        """
        if not self.ensure_notifications_table():
            return 0

        query = """
        SELECT COUNT(*) as count
        FROM notifications
        WHERE user_id = %s AND is_read = FALSE
        """
        try:
            result = self.execute_query(query, (user_id,))
            if result:
                return result[0].get("count", 0)
            return 0
        except Exception as e:
            self.logger.error(f"Ошибка получения количества непрочитанных уведомлений: {e}")
            return 0



    def ensure_vacancy_requests_table(self) -> bool:
        """Create vacancy_requests table if not exists."""
        query = """
        CREATE TABLE IF NOT EXISTS vacancy_requests (
            id SERIAL PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            skills TEXT,
            experience TEXT,
            description TEXT,
            status VARCHAR(50) NOT NULL DEFAULT 'Черновик',
            supervisor_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            assigned_manager_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        try:
            self.execute_query(query)
            self.logger.info("Таблица vacancy_requests существует или создана")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы vacancy_requests: {e}")
            return False

    def create_vacancy_request(
        self,
        title: str,
        skills: str,
        experience: str,
        description: str,
        supervisor_id: int,
        assigned_manager_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Create a vacancy request.
        Returns request id on success, None on failure.
        """
        if not self.ensure_vacancy_requests_table():
            self.logger.error("Таблица vacancy_requests недоступна")
            return None

        query = """
        INSERT INTO vacancy_requests (title, skills, experience, description, status, supervisor_id, assigned_manager_id)
        VALUES (%s, %s, %s, %s, 'Черновик', %s, %s)
        RETURNING id
        """
        try:
            result = self.execute_query(query, (title, skills, experience, description, supervisor_id, assigned_manager_id))
            if result:
                request_id = result[0]["id"]
                self.logger.info(f"Заявка на вакансию создана: id={request_id}, title={title}")
                return request_id
            return None
        except Exception as e:
            self.logger.error(f"Ошибка создания заявки на вакансию: {e}")
            return None

    def get_my_requests(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get all vacancy requests for a user (as supervisor or assigned manager).
        """
        if not self.ensure_vacancy_requests_table():
            return []

        query = """
        SELECT
            vr.id,
            vr.title,
            vr.skills,
            vr.experience,
            vr.description,
            vr.status,
            vr.supervisor_id,
            vr.assigned_manager_id,
            vr.created_at,
            s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') as supervisor_name,
            m.last_name || ' ' || m.first_name || ' ' || COALESCE(m.middle_name, '') as manager_name
        FROM vacancy_requests vr
        LEFT JOIN users s ON vr.supervisor_id = s.id
        LEFT JOIN users m ON vr.assigned_manager_id = m.id
        WHERE vr.supervisor_id = %s OR vr.assigned_manager_id = %s
        ORDER BY vr.created_at DESC
        """
        try:
            return self.execute_query(query, (user_id, user_id)) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения заявок на вакансии: {e}")
            return []

    def get_all_vacancy_requests(self) -> List[Dict[str, Any]]:
        """
        Get all vacancy requests (for supervisors).
        """
        if not self.ensure_vacancy_requests_table():
            return []

        query = """
        SELECT
            vr.id,
            vr.title,
            vr.skills,
            vr.experience,
            vr.description,
            vr.status,
            vr.supervisor_id,
            vr.assigned_manager_id,
            vr.created_at,
            s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') as supervisor_name,
            m.last_name || ' ' || m.first_name || ' ' || COALESCE(m.middle_name, '') as manager_name
        FROM vacancy_requests vr
        LEFT JOIN users s ON vr.supervisor_id = s.id
        LEFT JOIN users m ON vr.assigned_manager_id = m.id
        ORDER BY vr.created_at DESC
        """
        try:
            return self.execute_query(query) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения всех заявок на вакансии: {e}")
            return []

    def update_vacancy_request_status(self, request_id: int, new_status: str, manager_id: Optional[int] = None, manager_note: Optional[str] = None) -> bool:
        """
        Update vacancy request status.
        If manager_id is provided, also assigns the manager to the request.
        If status is 'Закрыта', automatically archives the request.
        """
        if not self.ensure_vacancy_requests_table():
            return False

        if manager_id:
            query = """
            UPDATE vacancy_requests
            SET status = %s, assigned_manager_id = %s
            WHERE id = %s
            """
            params = (new_status, manager_id, request_id)
        else:
            query = """
            UPDATE vacancy_requests
            SET status = %s
            WHERE id = %s
            """
            params = (new_status, request_id)

        try:
            self.execute_query(query, params)
            self.logger.info(f"Статус заявки {request_id} обновлен на {new_status}")

            if new_status == "Закрыта":
                return self.archive_vacancy_request(request_id, manager_note)

            return True
        except Exception as e:
            self.logger.error(f"Ошибка обновления статуса заявки: {e}")
            return False

    def ensure_vacancy_requests_history_table(self) -> bool:
        """Create vacancy_requests_history table if not exists."""
        query = """
        CREATE TABLE IF NOT EXISTS vacancy_requests_history (
            id INTEGER PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            skills TEXT,
            experience TEXT,
            description TEXT,
            status VARCHAR(50) NOT NULL,
            supervisor_id INTEGER,
            assigned_manager_id INTEGER,
            created_at TIMESTAMP,
            closed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            manager_note TEXT
        )
        """
        try:
            self.execute_query(query)
            self.logger.info("Таблица vacancy_requests_history существует или создана")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка создания таблицы vacancy_requests_history: {e}")
            return False

    def archive_vacancy_request(self, request_id: int, manager_note: Optional[str] = None) -> bool:
        """
        Archive a vacancy request by copying it to history table and deleting from main table.
        Uses transaction to ensure data integrity.
        """
        if not self.ensure_vacancy_requests_history_table():
            return False

        try:

            self.execute_query("BEGIN;")


            copy_query = """
            INSERT INTO vacancy_requests_history
                (id, title, skills, experience, description, status, supervisor_id,
                 assigned_manager_id, created_at, closed_at, manager_note)
            SELECT
                id, title, skills, experience, description, %s, supervisor_id,
                assigned_manager_id, created_at, CURRENT_TIMESTAMP, %s
            FROM vacancy_requests
            WHERE id = %s
            """
            self.execute_query(copy_query, ("Закрыта", manager_note, request_id))


            delete_query = "DELETE FROM vacancy_requests WHERE id = %s"
            self.execute_query(delete_query, (request_id,))


            self.execute_query("COMMIT;")

            self.logger.info(f"Заявка {request_id} архивирована")
            return True

        except Exception as e:

            try:
                self.execute_query("ROLLBACK;")
            except:
                pass
            self.logger.error(f"Ошибка архивации заявки {request_id}: {e}")
            return False

    def get_archived_vacancy_requests(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get archived vacancy requests for a user (as supervisor or assigned manager).
        """
        if not self.ensure_vacancy_requests_history_table():
            return []

        query = """
        SELECT
            vrh.id,
            vrh.title,
            vrh.skills,
            vrh.experience,
            vrh.description,
            vrh.status,
            vrh.supervisor_id,
            vrh.assigned_manager_id,
            vrh.created_at,
            vrh.closed_at,
            vrh.manager_note,
            s.last_name || ' ' || s.first_name || ' ' || COALESCE(s.middle_name, '') as supervisor_name,
            m.last_name || ' ' || m.first_name || ' ' || COALESCE(m.middle_name, '') as manager_name
        FROM vacancy_requests_history vrh
        LEFT JOIN users s ON vrh.supervisor_id = s.id
        LEFT JOIN users m ON vrh.assigned_manager_id = m.id
        WHERE vrh.supervisor_id = %s OR vrh.assigned_manager_id = %s
        ORDER BY vrh.closed_at DESC
        """
        try:
            return self.execute_query(query, (user_id, user_id)) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения архивных заявок: {e}")
            return []

    def get_managers(self) -> List[Dict[str, Any]]:
        """
        Get all users with manager role.
        """
        query = """
        SELECT u.id, u.last_name, u.first_name, u.middle_name,
               CONCAT(u.last_name, ' ', u.first_name, ' ', COALESCE(u.middle_name, '')) AS full_name
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE r.name = 'менеджер' OR r.name = 'manager'
        ORDER BY u.last_name, u.first_name
        """
        try:
            return self.execute_query(query) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения менеджеров: {e}")
            return []



    def get_hiring_funnel_stats(self) -> List[Dict[str, Any]]:
        """
        Get hiring funnel statistics - count of candidates at each stage.
        """
        query = """
        SELECT
            ps.name AS stage_name,
            ps.sort_order AS stage_order,
            COUNT(*) AS candidates_count
        FROM hiring_pipeline hp
        JOIN pipeline_stages ps ON hp.stage_id = ps.id
        GROUP BY ps.name, ps.sort_order
        ORDER BY ps.sort_order
        """
        try:
            return self.execute_query(query) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения статистики воронки: {e}")
            return []

    def get_manager_kpis(self, manager_id: Optional[int] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get KPIs for managers.
        If manager_id is provided, returns only for that manager.
        If start_date/end_date are provided, filters by date range.
        """
        where_conditions = []
        params = []

        if manager_id:
            where_conditions.append("u.id = %s")
            params.append(manager_id)

        if start_date:
            where_conditions.append("hp.updated_at >= %s")
            params.append(start_date)

        if end_date:
            where_conditions.append("hp.updated_at <= %s::timestamp + INTERVAL '1 day'")
            params.append(end_date)

        where_clause = ""
        if where_conditions:
            where_clause = "WHERE " + " AND ".join(where_conditions)

        query = f"""
        SELECT
            u.id AS manager_id,
            CONCAT(u.last_name, ' ', u.first_name) AS manager_name,
            u.email AS manager_email,
            COUNT(*) AS total_candidates,
            COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END) AS hired_candidates,
            ROUND(
                (COUNT(CASE WHEN ps.name = 'Нанят' THEN 1 END)::numeric /
                 NULLIF(COUNT(*), 0)) * 100, 2
            ) AS conversion_rate_percent
        FROM hiring_pipeline hp
        JOIN users u ON hp.manager_id = u.id
        JOIN pipeline_stages ps ON hp.stage_id = ps.id
        {where_clause}
        GROUP BY u.id, u.last_name, u.first_name, u.email
        ORDER BY manager_name
        """
        try:
            return self.execute_query(query, tuple(params)) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения KPI менеджеров: {e}")
            return []

    def get_hiring_speed(self) -> List[Dict[str, Any]]:
        """
        Get average time spent at each stage (hiring speed metrics).
        """
        query = """
        WITH stage_transitions AS (
            SELECT
                hp.vacancy_id,
                hp.stage_id,
                hp.updated_at AS current_stage_time,
                LAG(hp.updated_at) OVER (
                    PARTITION BY hp.vacancy_id
                    ORDER BY hp.updated_at
                ) AS previous_stage_time,
                LAG(hp.stage_id) OVER (
                    PARTITION BY hp.vacancy_id
                    ORDER BY hp.updated_at
                ) AS previous_stage_id
            FROM hiring_pipeline hp
        )
        SELECT
            st.stage_id AS current_stage_id,
            ps_current.name AS current_stage_name,
            st.previous_stage_id,
            ps_prev.name AS previous_stage_name,
            ROUND(AVG(EXTRACT(EPOCH FROM (st.current_stage_time - st.previous_stage_time)) / 3600), 2) AS avg_hours_in_stage,
            ROUND(AVG(EXTRACT(EPOCH FROM (st.current_stage_time - st.previous_stage_time)) / 86400), 2) AS avg_days_in_stage,
            COUNT(*) AS transition_count
        FROM stage_transitions st
        JOIN pipeline_stages ps_current ON st.stage_id = ps_current.id
        LEFT JOIN pipeline_stages ps_prev ON st.previous_stage_id = ps_prev.id
        WHERE st.previous_stage_time IS NOT NULL
        GROUP BY
            st.stage_id,
            ps_current.name,
            ps_current.sort_order,
            st.previous_stage_id,
            ps_prev.name
        ORDER BY ps_current.sort_order
        """
        try:
            return self.execute_query(query) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения скорости найма: {e}")
            return []

    def get_dashboard_summary(self) -> Dict[str, Any]:
        """
        Get overall dashboard summary statistics.
        """
        query = """
        SELECT
            (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 1) AS new_candidates,
            (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 2) AS under_review,
            (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 3) AS interview,
            (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 4) AS hired,
            (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 5) AS rejected,
            (SELECT COUNT(*) FROM hiring_pipeline) AS total_in_pipeline,
            (SELECT COUNT(*) FROM hiring_pipeline
             WHERE DATE_TRUNC('month', updated_at) = DATE_TRUNC('month', CURRENT_DATE)) AS this_month_total,
            (SELECT COUNT(*) FROM hiring_pipeline
             WHERE stage_id = 4
             AND DATE_TRUNC('month', updated_at) = DATE_TRUNC('month', CURRENT_DATE)) AS this_month_hired,
            ROUND(
                (SELECT COUNT(*) FROM hiring_pipeline WHERE stage_id = 4)::numeric /
                NULLIF((SELECT COUNT(*) FROM hiring_pipeline), 0) * 100, 2
            ) AS overall_conversion_rate
        """
        try:
            result = self.execute_query(query)
            if result:
                return result[0]
            return {}
        except Exception as e:
            self.logger.error(f"Ошибка получения сводки дашборда: {e}")
            return {}

    def get_analytics_by_date_range(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get funnel analytics for a specific date range.
        """
        where_conditions = []
        params = []

        if start_date:
            where_conditions.append("hp.updated_at >= %s")
            params.append(start_date)

        if end_date:
            where_conditions.append("hp.updated_at <= %s::timestamp + INTERVAL '1 day'")
            params.append(end_date)

        where_clause = ""
        if where_conditions:
            where_clause = "WHERE " + " AND ".join(where_conditions)

        query = f"""
        SELECT
            ps.name AS stage_name,
            COUNT(*) AS candidates_count
        FROM hiring_pipeline hp
        JOIN pipeline_stages ps ON hp.stage_id = ps.id
        {where_clause}
        GROUP BY ps.name
        ORDER BY ps.name
        """
        try:
            return self.execute_query(query, tuple(params)) or []
        except Exception as e:
            self.logger.error(f"Ошибка получения аналитики по диапазону дат: {e}")
            return []

    def get_parsing_statistics(self) -> Dict[str, Any]:
        """
        Get parsing statistics - total candidates parsed, unique candidates.
        Note: Filtered and archived counts are not tracked in the database,
        as they are runtime statistics from the parser.
        """
        try:

            total_query = "SELECT COUNT(*) as count FROM consideration_vacancies"
            total_result = self.execute_query(total_query)
            total_parsed = total_result[0].get("count", 0) if total_result else 0


            unique_query = """
            SELECT COUNT(DISTINCT
                CONCAT(first_name, '|', last_name, '|', COALESCE(middle_name, ''), '|', title, '|', city)
            ) as count
            FROM consideration_vacancies
            """
            unique_result = self.execute_query(unique_query)
            unique_candidates = unique_result[0].get("count", 0) if unique_result else 0


            pipeline_query = "SELECT COUNT(*) as count FROM hiring_pipeline"
            pipeline_result = self.execute_query(pipeline_query)
            in_pipeline = pipeline_result[0].get("count", 0) if pipeline_result else 0

            return {
                "total_parsed": total_parsed,
                "unique_candidates": unique_candidates,
                "in_pipeline": in_pipeline,
                "duplicates": total_parsed - unique_candidates,
            }
        except Exception as e:
            self.logger.error(f"Ошибка получения статистики парсинга: {e}")
            return {
                "total_parsed": 0,
                "unique_candidates": 0,
                "in_pipeline": 0,
                "duplicates": 0,
            }
