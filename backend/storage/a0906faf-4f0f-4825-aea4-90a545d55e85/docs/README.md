# Library Management System

## Overview
The Library Management System is designed to manage the daily operations of a library, including book cataloguing, member management, borrowing/return tracking, fine calculation, and search functionality.

## Features
* Book cataloguing
* Member management
* Borrowing/return tracking
* Fine calculation
* Search functionality

## Quick Start
1. Clone the repository: `git clone https://github.com/username/library-management-system.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `uvicorn main:app --host 0.0.0.0 --port 8000`

## Environment Variables
| Variable | Description |
| --- | --- |
| DATABASE_URL | Database connection URL |
| JWT_SECRET_KEY | Secret key for JWT authentication |

## API Overview
The API has the following endpoints:
* **GET /books**: Returns a list of all books in the catalog.
* **GET /members**: Returns a list of all members.
* **POST /borrow**: Creates a new borrowing record.

## License
The Library Management System is licensed under the MIT License.