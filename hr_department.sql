-- Расширения
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Таблицы-справочники
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE department (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE gender_types (
    id SERIAL PRIMARY KEY,
    name VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE employee_statuses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE employment_forms (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE work_formats (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- Основные таблицы
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    last_name VARCHAR(50) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    phone VARCHAR(20),
    email VARCHAR(100) NOT NULL UNIQUE,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

select * from consideration_vacancies

DELETE FROM consideration_vacancies;

CREATE TABLE consideration_vacancies (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    title VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    age INTEGER,
    gender VARCHAR(20),
    total_experience INTEGER, -- работа в МЕСЯЦАХ
    education VARCHAR(100),
    employment_form VARCHAR(50),
    work_format VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE new_employees  (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    title VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    age INTEGER,
    gender VARCHAR(20),
    total_experience INTEGER, -- работа в МЕСЯЦАХ
    education VARCHAR(100),
    employment_form VARCHAR(50),
    work_format VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    last_name VARCHAR(50) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    gender_id INTEGER REFERENCES gender_types(id) ON DELETE SET NULL,
    age INTEGER,
    birth_date DATE NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100) NOT NULL UNIQUE,
    address TEXT,
    
    hire_date DATE NOT NULL,
    department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
    section_id INTEGER,
    status_id INTEGER REFERENCES employee_statuses(id) ON DELETE SET NULL,
    employment_form_id INTEGER REFERENCES employment_forms(id) ON DELETE SET NULL,
    work_format_id INTEGER REFERENCES work_formats(id) ON DELETE SET NULL,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Вставка справочных данных
INSERT INTO gender_types (name) VALUES 
('Мужской'),
('Женский');

INSERT INTO employee_statuses (name) VALUES 
('Работает'),
('В отпуске'),
('Уволен'),
('Декрет'),
('Больничный');

INSERT INTO employment_forms (name) VALUES 
('Полная занятость'),
('Частичная занятость'),
('Проектная работа'),
('Стажировка');

INSERT INTO work_formats (name) VALUES 
('Удаленно'),
('Гибридный'),
('В офисе');

INSERT INTO department (name) VALUES 
('ГГ-76'),
('ТРПО-28'),
('ОБФКС-123'),
('ОАИП-098'),
('ИСИП-4');

INSERT INTO roles (name) VALUES 
('админ'),
('менеджер'),
('руководитель');

-- Вставка сотрудников
INSERT INTO employees (
    last_name, first_name, middle_name, 
	gender_id, age, birth_date, 
    phone, email, 
	address, 
	hire_date, department_id, section_id, 
    status_id, employment_form_id, work_format_id
) VALUES 
('Громов', 'Денис', 'Алексеевич', 1, 29, '1996-05-15', '+7(999)111-22-33', 'gromov@gmail.com', 'г. Москва, ул. Ленина, д. 10', '2024-01-15', 1, 101, 1, 1, 2),
('Мельникова', 'Алина', 'Евгеньевна', 2, 26, '1999-08-20', '+7(999)222-33-44', 'melnikova@gmail.com', 'г. Москва, ул. Пушкина, д. 5', '2024-02-01', 2, 201, 1, 1, 3),
('Ткаченко', 'Артем', 'Витальевич', 1, 31, '1994-11-10', '+7(999)333-44-55', 'tkachenko@gmail.com', 'г. Москва, ул. Гагарина, д. 15', '2023-09-10', 3, 301, 2, 1, 1),
('Морозова', 'Юлия', 'Олеговна', 2, 24, '2001-03-25', '+7(999)444-55-66', 'morozova@gmail.com', 'г. Москва, ул. Тверская, д. 20', '2024-03-01', 4, 401, 1, 2, 2);

-- Вставка пользователей
INSERT INTO users (last_name, first_name, middle_name, role_id, phone, email, login, password_hash) VALUES 
('Админов', 'Админ', 'Админович', (SELECT id FROM roles WHERE name='админ'), '+7(999)111-22-33', 'admin@gmail.com', 'admin1', 'hash_123456'),
('Менеджеров', 'Менеджер', 'Менеджерович', (SELECT id FROM roles WHERE name='менеджер'), '+7(999)444-55-66', 'anna@gmail.com', 'manager1', 'hash_123456'),
('Руководилов', 'Руководитель', 'Руководителович', (SELECT id FROM roles WHERE name='руководитель'), '+7(999)777-88-99', 'petr@gmail.com', 'visor1', 'hash_123456');

-- Обновление паролей (хеширование)
UPDATE users SET password_hash = crypt('admin123', gen_salt('bf')) WHERE login = 'admin1';
UPDATE users SET password_hash = crypt('manager123', gen_salt('bf')) WHERE login = 'manager1';
UPDATE users SET password_hash = crypt('visor123', gen_salt('bf')) WHERE login = 'visor1';

