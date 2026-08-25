# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| Authentication | PyJWT | 2.4 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Testing Framework | Pytest | 7.1 |
| Logging | Loguru | 0.8 |
| API Documentation | Swagger UI | 3.52 |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests, validating input data, and returning responses in a standardized format.
- **Service Layer**: Contains business logic and operations that interact with the data layer to perform tasks such as user authentication, book cataloguing, and borrowing/return tracking.
- **Data Layer**: Responsible for storing and retrieving data from the database, using an Object-Relational Mapping (ORM) tool like SQLAlchemy to interact with the database.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user account | No |
| POST | /login | User login | No |
| GET | /books | Retrieve all books | Yes |
| POST | /books | Create new book | Yes |
| GET | /members | Retrieve all members | Yes |
| POST | /borrow | Borrow a book | Yes |
| POST | /return | Return a borrowed book | Yes |
| GET | /admin/dashboard | Admin dashboard | Admin |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | |
| role | VARCHAR(255) | |

### Table: books
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | |
| author | VARCHAR(255) | |
| publication_date | DATE | |
| status | VARCHAR(255) | |

### Table: members
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| name | VARCHAR(255) | |
| email | VARCHAR(255) | UNIQUE |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| member_id | INTEGER | FK |
| book_id | INTEGER | FK |
| borrow_date | DATE | |
| return_date | DATE | |

## Security Considerations
- **Authentication**: The system uses PyJWT for user authentication, with a secret key stored securely on the server.
- **Authorization**: The system checks user roles to determine access to certain endpoints and operations.
- **Data Encryption**: The system uses HTTPS to encrypt data in transit.
- **Input Validation**: The system validates user input to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Server**: The system will be deployed on a Linux-based server with a web server like Nginx or Apache.
- **Database**: The system will use a SQLite database for simplicity in the MVP.
- **Scaling**: The system will be designed to scale horizontally to handle increased traffic.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use PyJWT for user authentication.
- **ADR-003**: Use SQLAlchemy as the ORM tool to interact with the database.
- **ADR-004**: Use FastAPI as the web framework to build the API.