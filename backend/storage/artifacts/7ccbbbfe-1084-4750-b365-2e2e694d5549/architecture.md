# Architecture

## Tech Stack
The following table outlines the tech stack for the Library Management System:
| Component | Technology |
| --- | --- |
| Backend | FastAPI |
| Database | SQLite |
| Frontend | Not Applicable (API-only) |
| Authentication | JWT |

## System Components
The system consists of the following components:
* **API Layer**: Handles incoming requests, interacts with the database, and returns responses to clients.
* **Database Layer**: Stores and manages data for the system, including book and member records.

## API Design
The API will have the following endpoints:
* **GET /books**: Returns a list of all book records.
* **POST /books**: Creates a new book record.
* **GET /books/{book_id}**: Returns a specific book record by ID.
* **PUT /books/{book_id}**: Updates a specific book record by ID.
* **DELETE /books/{book_id}**: Deletes a specific book record by ID.
* **GET /members**: Returns a list of all member records.
* **POST /members**: Creates a new member record.
* **GET /members/{member_id}**: Returns a specific member record by ID.
* **PUT /members/{member_id}**: Updates a specific member record by ID.
* **DELETE /members/{member_id}**: Deletes a specific member record by ID.
* **POST /borrow**: Creates a new borrowing record.
* **POST /return**: Creates a new return record.
* **GET /search**: Returns a list of book records matching the search query.

## Database Schema
The database schema will consist of the following tables:
* **books**: Stores book records with the following columns:
 + id (primary key)
 + title
 + author
 + publisher
 + publication_date
 + isbn
* **members**: Stores member records with the following columns:
 + id (primary key)
 + name
 + contact_information
 + membership_status
* **borrowings**: Stores borrowing records with the following columns:
 + id (primary key)
 + book_id (foreign key)
 + member_id (foreign key)
 + borrow_date
 + due_date
 + return_date
* **fines**: Stores fine records with the following columns:
 + id (primary key)
 + borrowing_id (foreign key)
 + fine_amount

## Security Considerations
The system will implement the following security measures:
* **JWT Authentication**: Clients will authenticate using JSON Web Tokens.
* **Input Validation**: The API will validate all incoming requests to prevent SQL injection and cross-site scripting attacks.
* **Error Handling**: The API will handle errors and exceptions to prevent sensitive information from being leaked.

## Deployment Notes
The system will be deployed on a cloud-based platform, such as AWS or Google Cloud, to ensure scalability and reliability.

## Architecture Decision Records (ADRs)
The following ADRs have been made for the system:
* **ADR-1**: Use FastAPI as the backend framework due to its high performance and ease of use.
* **ADR-2**: Use SQLite as the database management system due to its simplicity and ease of use.
* **ADR-3**: Implement JWT authentication to ensure secure client authentication.
