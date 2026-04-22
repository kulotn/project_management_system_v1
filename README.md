# Project Management System

A comprehensive Django-based application designed to streamline academic project management, evaluation, and overall course progression.

## Key Features

- **Project Tracking (`projects` app)**: End-to-end management of projects from proposals to execution, including team assignments and faculty moderation.
- **Reviews & Evaluation (`reviews` & `evaluation` apps)**: Setup evaluation parameters, grade submissions, and coordinate multi-tier reviews involving different committees and faculty.
- **User Personas (`students`, `faculty`, `accounts` apps)**: Robust user permission system mapping custom accounts to specialized student or faculty dashboards.
- **Reporting (`reports` app)**: Quickly gain insights into overall progress and grades.
- **Session Handling (`sessions` app)**: Dedicated academic session management.

## Tech Stack
- **Framework**: Django (Python)
- **Database**: SQLite3
- **Frontend**: Django Templates with HTML, CSS, JavaScript

## Setup Instructions

1. **Clone the generic repository**:
   ```bash
   git clone https://github.com/kulotn/project_management_system_v1.git
   cd project_management_system
   ```

2. **Setup your Python virtual environment**:
   ```bash
   python -m venv venv
   source venv/Scripts/activate  # On Windows
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations**:
   ```bash
   python manage.py migrate
   ```

5. **Start the local development server**:
   ```bash
   python manage.py runserver
   ```
