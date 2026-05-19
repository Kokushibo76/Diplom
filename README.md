# HR Department - Система управления персоналом

Система управления персоналом с интеграцией API hh.ru для парсинга резюме и вакансий. Приложение включает в себя модуль авторизации, управление сотрудниками, аналитику найма и автоматическую рассылку уведомлений.

## Содержание

- [Требования](#требования)
- [Установка](#установка)
- [Настройка базы данных](#настройка-базы-данных)
- [Конфигурация](#конфигурация)
- [Запуск приложения](#запуск-приложения)
- [Сборка исполняемого файла](#сборка-исполняемого-файла)
- [Использование приложения](#использование-приложения)
- [Структура проекта](#структура-проекта)

## Требования

- **Python**: 3.10 или выше
- **PostgreSQL**: 12 или выше
- **Операционная система**: Windows 10/11

## Установка

### 1. Клонирование проекта

Скопируйте проект в желаемую директорию.

### 2. Создание виртуального окружения

Откройте терминал в папке проекта и выполните:

python -m venv .venv


### 3. Активация виртуального окружения

.venv\Scripts\activate


### 4. Установка зависимостей

pip install -r requirements.txt


**Зависимости включают:**
- `customtkinter` - современный UI фреймворк
- `psycopg2-binary` - драйвер PostgreSQL
- `requests` - HTTP клиент для API hh.ru
- `pandas`, `numpy` - обработка данных
- `reportlab` - генерация PDF отчетов
- `pyinstaller` - сборка .exe файла

## Настройка базы данных

### 1. Создание базы данных

В PostgreSQL создайте новую базу данных:

CREATE DATABASE hr_department;


### 2. Применение SQL скриптов

Выполните SQL скрипты из папки `sql/` в следующем порядке:

1. **hiring_pipeline.sql** - создание таблиц для pipeline найма
2. **analytics_views.sql** - создание представлений для аналитики

Выполнить можно через pgAdmin или командную строку:

```bash
psql -U postgres -d hr_department -f sql/hiring_pipeline.sql
psql -U postgres -d hr_department -f sql/analytics_views.sql
```

### 3. Настройка подключения к БД

Отредактируйте файл `config.json` (создайте его на основе `config.example.json`):

```json
{
  "db": {
    "host": "localhost",
    "port": 5432,
    "database": "hr_department",
    "user": "postgres",
    "password": "ваш_пароль"
  }
}
```

## Конфигурация

### Создание config.json

Скопируйте `config.example.json` в `config.json` и отредактируйте:

```bash
copy config.example.json config.json
```

### Основные параметры конфигурации

```json
{
  "employer_id": "ID_работодателя_hh.ru",
  "hh_token": "токен_доступа_hh.ru",
  "refresh_token": "токен_обновления",
  "client_id": "client_id_приложения",
  "client_secret": "client_secret_приложения",
  "redirect_uri": "https://corpkometa.ru/",
  "app_name": "HR_Parcer",
  "output_dir": "C:\\Users\\user\\Desktop\\Resume",
  "scan_time": "14:00",
  "repeat_interval_minutes": 0,
  "debug_mode": false,
  "filters": {
    "cities": ["Москва"],
    "work_formats": ["На месте работодателя"],
    "employment_types": ["Полная занятость"],
    "download_viewed_vacancies": false
  },
  "smtp": {
    "enabled": false,
    "email_from": "",
    "email_pass": "",
    "email_to": "",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587
  },
  "db": {
    "host": "localhost",
    "port": 5432,
    "database": "hr_department",
    "user": "postgres",
    "password": "1"
  }
}
```

### Параметры фильтров

- **cities**: Города для поиска резюме
- **work_formats**: Форматы работы (удаленно, в офисе и т.д.)
- **employment_types**: Типы занятости (полная, частичная)
- **download_viewed_vacancies**: Загружать ли просмотренные вакансии

### Настройка SMTP (опционально)

Для отправки уведомлений по email:

```json
"smtp": {
  "enabled": true,
  "email_from": "your_email@gmail.com",
  "email_pass": "app_password",
  "email_to": "recipient@example.com",
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587
}


**Примечание**: Для Gmail используйте App Password, а не обычный пароль.

## Запуск приложения

### Запуск из исходного кода

Активируйте виртуальное окружение и выполните:

.venv\Scripts\activate
python main_auth_modern.py


### Запуск .exe файла (после сборки)

Перейдите в папку `dist\HR Department\` и запустите:

"HR Department.exe"


## Сборка исполняемого файла

Для создания standalone .exe файла используйте скрипт сборки:

### Автоматическая сборка

build.bat

Скрипт автоматически:
1. Установит зависимости
2. Очистит предыдущие сборки
3. Соберет .exe с помощью PyInstaller
4. Скопирует конфигурационные файлы в папку сборки

Результат будет в папке: `dist\HR Department\HR Department.exe`

### Ручная сборка

pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --onedir --name "HR Department" --add-data "config.example.json;." --collect-all customtkinter --collect-all tkinterdnd2 --collect-submodules reportlab main_auth_modern.py


## Использование приложения

### Авторизация

При первом запуске приложение покажет окно авторизации:

1. **Вход в систему**: Введите логин и пароль зарегистрированного пользователя
2. **Регистрация**: Нажмите "Регистрация" для создания нового аккаунта
3. **Восстановление пароля**: Нажмите "Восстановить пароль" если забыли пароль

### Роли пользователей

Приложение поддерживает три роли пользователей:

#### 1. Администратор (Admin)
- Полный доступ ко всем функциям
- Управление пользователями
- Настройка системы
- Просмотр всей аналитики

#### 2. Менеджер (Manager)
- Управление вакансиями и кандидатами
- Работа с pipeline найма
- Просмотр аналитики по своим вакансиям

#### 3. Зритель (Visor)
- Только просмотр данных
- Доступ к аналитике в режиме read-only

### Основные функции

#### Парсинг резюме с hh.ru

1. Настройте фильтры в конфигурационном файле
2. Укажите время автоматического сканирования (`scan_time`)
3. Приложение будет автоматически загружать резюме по заданным критериям

#### Pipeline найма

Система отслеживает этапы найма:
- Новый
- На рассмотрении
- Собеседование
- Нанят
- Отклонен

#### Аналитика и отчеты

- Просмотр воронки найма
- Экспорт данных в PDF
- Аналитические представления из SQL views

### Горячие клавиши и интерфейс

Интерфейс построен на modern UI с поддержкой темной/светлой темы.

## Структура проекта

HRapp/
├── app/                      # Основная логика приложения
│   ├── auth_service.py       # Сервис авторизации
│   ├── db_client.py          # Клиент базы данных
│   ├── config.py             # Конфигурация
│   ├── hh_client.py          # Клиент API hh.ru
│   ├── scheduler.py          # Планировщик задач
│   ├── smtp_client.py        # SMTP клиент для email
│   └── ...
├── ui/                       # Пользовательский интерфейс
│   ├── admin_window_modern.py
│   ├── manager_window.py
│   └── visor_window.py
├── hh_parser_ui/             # UI модуля парсера
├── sql/                      # SQL скрипты
│   ├── hiring_pipeline.sql
│   └── analytics_views.sql
├── main_auth_modern.py       # Точка входа
├── config.example.json       # Пример конфигурации
├── config.json               # Ваша конфигурация (создается пользователем)
├── requirements.txt          # Зависимости Python
├── build.bat                 # Скрипт сборки .exe
└── README.md                 # Этот файл

## Troubleshooting

### Ошибка подключения к базе данных

Убедитесь, что:
- PostgreSQL запущен
- База данных `hr_department` создана
- Параметры в `config.json` корректны
- Пользователь БД имеет необходимые права

### Ошибка импорта модулей

Активируйте виртуальное окружение и переустановите зависимости:

pip install -r requirements.txt --force-reinstall


### Проблемы с hh.ru API

- Убедитесь, что токен доступа актуален
- Проверьте `employer_id` и другие параметры API
- При необходимости обновите `refresh_token`

### Ошибка при сборке .exe

Убедитесь, что PyInstaller установлен:

pip install pyinstaller --upgrade


## Поддержка

При возникновении проблем проверьте:
1. Логи приложения (если включен `debug_mode: true`)
2. Конфигурацию в `config.json`
3. Состояние базы данных PostgreSQL

## Лицензия

Проект является дипломной работой.
