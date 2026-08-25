# Architecture

## Tech Stack
The following table outlines the tech stack for the Library Management System:
| Component | Technology |
| --- | --- |
| Backend | FastAPI |
| Database | SQLite |
| Frontend | Not specified |

## System Components
The system consists of the following components:
* **API Layer**: Handles incoming requests and sends responses to the client.
* **Service Layer**: Encapsulates the business logic of the system.
* **Repository Layer**: Responsible for data access and storage.
* **Database**: Stores data in a relational database management system.

## API Design
The API will have the following endpoints:
### Book Endpoints
* **GET /books**: Returns a list of all books in the catalog.
* **GET /books/{book_id}**: Returns a specific book by ID.
* **POST /books**: Creates a new book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.
### Member Endpoints
* **GET /members**: Returns a list of all members.
* **GET /members/{member_id}**: Returns a specific member by ID.
* **POST /members**: Creates a new member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.
### Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **GET /borrow/{borrow_id}**: Returns a specific borrowing record by ID.
* **PUT /borrow/{borrow_id}**: Updates a borrowing record.
* **DELETE /borrow/{borrow_id}**: Deletes a borrowing record.
### Search Endpoints
* **GET /search**: Returns a list of books that match the search query.

## Database Schema
The database schema will consist of the following tables:
* **books**: Stores book records with columns for title, author, publisher, publication date, and ISBN.
* **members**: Stores member records with columns for name, contact information, and membership status.
* **borrowings**: Stores borrowing records with columns for book ID, member ID, borrow date, and return date.

## Security Considerations
The system will implement the following security measures:
* **JWT Authentication**: Uses JSON Web Tokens to authenticate and authorize users.
* **Input Validation**: Validates user input to prevent SQL injection and cross-site scripting attacks.

## Deployment Notes
The system will be deployed on a cloud-based platform with the following considerations:
* **Scalability**: The system will be designed to scale horizontally to accommodate a large number of users.
* **Data Backup**: The system will have regular data backups to ensure data integrity.

## Architecture Decision Records (ADRs)
The following ADRs have been made for the system:
* **ADR-1**: Use a relational database management system for data storage.
* **ADR-2**: Implement JWT authentication for user authentication and authorization.
