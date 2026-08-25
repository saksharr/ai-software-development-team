# Installation Guide

## Prerequisites
* Python 3.8 or later
* pip 20.0 or later
* SQLite 3.32 or later

## Setup
1. Clone the repository: `git clone https://github.com/your-repo/library-management-system.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Create a new database: `sqlite3 database.db`
4. Run the migrations: `alembic upgrade head`

## Running the Application
1. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`