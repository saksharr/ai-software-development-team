# Architecture

## Tech Stack
The following table outlines the tech stack for the Library Management System:
| Component | Technology |
| --- | --- |
| Backend | FastAPI |
| Database | SQLite |
| Frontend | Not specified |
| Authentication | JWT |

## System Components
The system consists of the following components:
* **API Layer**: Handles incoming requests, interacts with the database, and returns responses.
* **Database Layer**: Stores and manages data using SQLite.
* **Authentication Layer**: Handles user authentication using JWT.

## API Design
The API will have the following endpoints:
### Book Endpoints
* **GET /books**: Returns a list of all books in the catalog.
* **POST /books**: Creates a new book record.
* **GET /books/{book_id}**: Returns a specific book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.
### Member Endpoints
* **GET /members**: Returns a list of all members.
* **POST /members**: Creates a new member record.
* **GET /members/{member_id}**: Returns a specific member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.
### Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **GET /borrow/{borrow_id}**: Returns a specific borrowing record.
* **PUT /borrow/{borrow_id}**: Updates a borrowing record.
* **DELETE /borrow/{borrow_id}**: Deletes a borrowing record.
### Search Endpoints
* **GET /search/books**: Searches for books by title, author, or ISBN.
* **GET /search/members**: Searches for members by name or contact information.

## Database Schema
The database schema consists of the following tables:
* **books**: Stores book records with columns for title, author, publisher, publication date, and ISBN.
* **members**: Stores member records with columns for name, contact information, and membership status.
* **borrowings**: Stores borrowing records with columns for book ID, member ID, borrow date, and return date.

## Security Considerations
The system will implement the following security measures:
* **JWT Authentication**: Uses JSON Web Tokens to authenticate users.
* **Password Protection**: Stores passwords securely using a password hashing algorithm.
* **Data Encryption**: Encrypts sensitive data in transit using HTTPS.

## Deployment Notes
The system will be deployed on a cloud-based platform, such as AWS or Google Cloud, to ensure scalability and reliability.

## Architecture Decision Records (ADRs)
The following ADRs have been made:
* **ADR-1**: Use FastAPI as the backend framework due to its high performance and ease of use.
* **ADR-2**: Use SQLite as the database management system due to its simplicity and ease of use.
* **ADR-3**: Implement JWT authentication to ensure secure user authentication.
