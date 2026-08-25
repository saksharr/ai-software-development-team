# Architecture

## Tech Stack
| Technology | Description |
| --- | --- |
| FastAPI | Python web framework for building APIs |
| SQLite | Relational database management system |
| JWT | JSON Web Tokens for authentication |
| Pydantic | Python library for building robust, scalable data models |

## System Components
The system consists of the following components:
* **API Layer**: Handles incoming requests, validates data, and interacts with the database.
* **Database Layer**: Manages data storage and retrieval using SQLite.
* **Authentication Layer**: Handles user authentication using JWT.
* **Admin Dashboard**: Provides a user-friendly interface for admins to view system reports and statistics.

## API Design
The API will have the following endpoints:
### User Endpoints
* **POST /users**: Creates a new user with default role 'member'.
* **POST /users/login**: Authenticates a user and returns a JWT token.
* **GET /users/me**: Returns the currently logged-in user's details.

### Book Endpoints
* **POST /books**: Creates a new book record.
* **GET /books**: Returns a list of all book records.
* **GET /books/{book_id}**: Returns a specific book record by ID.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.

### Member Endpoints
* **POST /members**: Creates a new member record (only accessible by admins).
* **GET /members**: Returns a list of all member records (only accessible by admins).
* **GET /members/{member_id}**: Returns a specific member record by ID (only accessible by admins).
* **PUT /members/{member_id}**: Updates a member record (only accessible by admins).
* **DELETE /members/{member_id}**: Deletes a member record (only accessible by admins).

### Borrowing/Return Endpoints
* **POST /borrowings**: Creates a new borrowing record.
* **GET /borrowings**: Returns a list of all borrowing records.
* **GET /borrowings/{borrowing_id}**: Returns a specific borrowing record by ID.
* **PUT /borrowings/{borrowing_id}**: Updates a borrowing record.
* **DELETE /borrowings/{borrowing_id}**: Deletes a borrowing record.

### Overdue Notifications
* **GET /overdue**: Returns a list of members with overdue books.

### Admin Dashboard Endpoints
* **GET /admin/dashboard**: Returns system reports and statistics.

## Database Schema
The database will have the following tables:
* **users**: Stores user details (id, name, email, password, role).
* **books**: Stores book records (id, title, author, publisher, ISBN).
* **members**: Stores member records (id, name, email, contact_details).
* **borrowings**: Stores borrowing records (id, book_id, member_id, borrowing_date, return_date, fine_amount).

## Security Considerations
* **Authentication**: JWT tokens will be used to authenticate users.
* **Authorization**: Role-based access control will be implemented to restrict access to certain features and data.
* **Data Encryption**: Data will be encrypted using SSL/TLS.

## Deployment Notes
The system will be deployed on a cloud-based server using a containerization platform (e.g. Docker).

## Architecture Decision Records (ADRs)
* **ADR-1**: Use FastAPI as the web framework due to its high performance and scalability.
* **ADR-2**: Use SQLite as the database management system due to its ease of use and low overhead.
* **ADR-3**: Implement JWT authentication for secure user authentication.