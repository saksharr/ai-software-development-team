# Installation Guide

## Prerequisites
* Python 3.8 or higher
* pip 20.0 or higher
* SQLite 3.32 or higher

## Setup
1. Clone the repository: `git clone https://github.com/username/library-management-system.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Create a database: `sqlite3 database.db`
4. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`