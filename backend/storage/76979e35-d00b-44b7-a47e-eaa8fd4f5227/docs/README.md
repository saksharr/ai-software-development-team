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
| `DATABASE_URL` | Database connection URL |
| `SECRET_KEY` | Secret key for JWT authentication |

## API Overview
The API has the following endpoints:
* **GET /books**: Returns a list of all books in the catalog
* **POST /books**: Creates a new book record
* **GET /books/{book_id}**: Returns a specific book record
* **PUT /books/{book_id}**: Updates a book record
* **DELETE /books/{book_id}**: Deletes a book record
* **GET /members**: Returns a list of all members
* **POST /members**: Creates a new member record
* **GET /members/{member_id}**: Returns a specific member record
* **PUT /members/{member_id}**: Updates a member record
* **DELETE /members/{member_id}**: Deletes a member record
* **POST /borrow**: Creates a new borrowing record
* **POST /return**: Creates a new return record
* **GET /fines**: Returns a list of all fines
* **GET /search**: Returns a list of books that match the search query

## License
The Library Management System is licensed under the MIT License.