# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Authentication | OAuth2 Password | 3.4 |
| Authorization | JWT | 1.7 |
| Web Framework | FastAPI | 0.115 |
| Testing Framework | Pytest | 7.1 |
| Logging | Loguru | 0.8 |
| API Documentation | Swagger UI | 3.50 |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests, validating input data, and returning responses to the client.
- **Service Layer**: Contains business logic that interacts with the data layer to perform operations such as adding, editing, and deleting book records.
- **Data Layer**: Responsible for storing and retrieving data from the database using SQLAlchemy.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /api/v1/users | Create user | No |
| POST | /api/v1/books | Create book | No |
| GET | /api/v1/books | Get all books | No |
| GET | /api/v1/books/{book_id} | Get book by ID | No |
| PUT | /api/v1/books/{book_id} | Update book | Auth |
| DELETE | /api/v1/books/{book_id} | Delete book | Auth |
| POST | /api/v1/login | Login user | No |
| GET | /api/v1/me | Get current user | Auth |
| GET | /api/v1/admin/dashboard | Get admin dashboard | Auth |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | UNIQUE |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: books
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| isbn | VARCHAR(255) | UNIQUE |
| user_id | INTEGER | FK |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| book_id | INTEGER | FK |
| user_id | INTEGER | FK |
| borrow_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |

## Security Considerations
- **Authentication**: The system uses OAuth2 Password for user authentication, which involves sending a username and password in the request body to the /api/v1/login endpoint.
- **Authorization**: The system uses JWT for authorization, which involves generating a token upon successful login and including it in the Authorization header for subsequent requests.
- **Data Validation**: The system uses Pydantic models to validate incoming request data and ensure it conforms to the expected schema.
- **Input Sanitization**: The system uses the `html` library to sanitize user input and prevent XSS attacks.

## Deployment Notes
- **Environment**: The system is designed to run on a Linux-based environment with Python 3.9 installed.
- **Containerization**: The system uses Docker to containerize the application and ensure consistent deployment across environments.
- **Orchestration**: The system uses Kubernetes to orchestrate the deployment and scaling of the application.

## Architecture Decisions (ADRs)

### ADR-001: Use SQLite for simplicity in MVP
- **Decision**: The system will use SQLite as the database management system for the MVP.
- **Rationale**: SQLite is a lightweight and easy-to-use database management system that is well-suited for small-scale applications like the Library Management System.
- **Consequences**: The use of SQLite will simplify the development and testing process, but may limit the scalability of the system in the long term.

### ADR-002: Use OAuth2 Password for user authentication
- **Decision**: The system will use OAuth2 Password for user authentication.
- **Rationale**: OAuth2 Password is a widely-used and well-established authentication protocol that provides a secure and flexible way to authenticate users.
- **Consequences**: The use of OAuth2 Password will provide a secure and scalable way to authenticate users, but may require additional configuration and setup.

### ADR-003: Use JWT for authorization
- **Decision**: The system will use JWT for authorization.
- **Rationale**: JWT is a widely-used and well-established authorization protocol that provides a secure and flexible way to authenticate and authorize users.
- **Consequences**: The use of JWT will provide a secure and scalable way to authenticate and authorize users, but may require additional configuration and setup.