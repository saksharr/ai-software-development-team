# Installation Guide

## Prerequisites
* Python 3.9 or later
* pip 21.0 or later
* Git 2.33 or later

## Setup
1. Clone the repository: `git clone https://github.com/your-repo/task-management-app.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Database Setup
1. Create a new database: `sqlite3 task_management.db`
2. Run the database migrations: `alembic upgrade head`

## Environment Variables
1. Set the `DATABASE_URL` environment variable: `export DATABASE_URL=sqlite:///task_management.db`
2. Set the `SECRET_KEY` environment variable: `export SECRET_KEY=your_secret_key`