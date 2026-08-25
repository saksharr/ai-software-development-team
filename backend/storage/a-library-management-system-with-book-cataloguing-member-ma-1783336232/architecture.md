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
* **API Layer**: Handles incoming requests and sends responses to the client.
* **Service Layer**: Encapsulates the business logic of the system.
* **Repository Layer**: Responsible for data access and storage.
* **Database**: Stores data for the system.

## API Design
The API will have the following endpoints:
### Book Endpoints
* **GET /books**: Returns a list of all books in the system.
* **GET /books/{book_id}**: Returns a book by ID.
* **POST /books**: Creates a new book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.
### Member Endpoints
* **GET /members**: Returns a list of all members in the system.
* **GET /members/{member_id}**: Returns a member by ID.
* **POST /members**: Creates a new member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.
### Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **GET /borrow/{borrow_id}**: Returns a borrowing record by ID.
* **PUT /borrow/{borrow_id}**: Updates a borrowing record.
* **DELETE /borrow/{borrow_id}**: Deletes a borrowing record.

## Database Schema
The database schema consists of the following tables:
* **books**: Stores book records.
* **members**: Stores member records.
* **borrowings**: Stores borrowing records.

The following is the schema for each table:
### Books Table
| Column Name | Data Type |
| --- | --- |
| id | integer |
| title | text |
| author | text |
| genre | text |

### Members Table
| Column Name | Data Type |
| --- | --- |
| id | integer |
| name | text |
| email | text |

### Borrowings Table
| Column Name | Data Type |
| --- | --- |
| id | integer |
| book_id | integer |
| member_id | integer |
| borrow_date | date |
| return_date | date |

## Security Considerations
The system will implement the following security measures:
* **JWT Authentication**: The system will use JSON Web Tokens to authenticate users.
* **Input Validation**: The system will validate all user input to prevent SQL injection and cross-site scripting attacks.

## Deployment Notes
The system will be deployed on a cloud platform and will be accessible via a web interface.

## Architecture Decision Records (ADRs)
The following ADRs have been made for the system:
* **ADR-1**: The system will use a microservices architecture to allow for scalability and flexibility.
* **ADR-2**: The system will use a relational database to store data.
* **ADR-3**: The system will use JWT authentication to secure user data.