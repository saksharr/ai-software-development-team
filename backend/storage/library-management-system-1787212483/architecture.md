# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 3.0 |
| Authorization | Role-Based Access Control |  |
| Testing Framework | Pytest | 7.1 |
| Logging | Loguru | 0.6 |
| API Documentation | Swagger UI | 3.0 |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests, validating input data, and returning responses. It will be implemented using FastAPI.
- **Service Layer**: Encapsulates business logic and provides a layer of abstraction between the API layer and the data layer. It will be implemented using Python classes.
- **Data Layer**: Responsible for interacting with the database and performing CRUD operations. It will be implemented using SQLAlchemy.
- **Database**: The system will use a SQLite database for simplicity in the MVP.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /users | Create user | OAuth2 Password |
| POST | /login | Login user | OAuth2 Password |
| GET | /books | Get all books | No |
| POST | /books | Create book | No |
| GET | /books/{book_id} | Get book by ID | No |
| PUT | /books/{book_id} | Update book | No |
| DELETE | /books/{book_id} | Delete book | No |
| GET | /members | Get all members | No |
| POST | /members | Create member | No |
| GET | /members/{member_id} | Get member by ID | No |
| PUT | /members/{member_id} | Update member | No |
| DELETE | /members/{member_id} | Delete member | No |
| GET | /borrowings | Get all borrowings | No |
| POST | /borrowings | Create borrowing | No |
| GET | /borrowings/{borrowing_id} | Get borrowing by ID | No |
| PUT | /borrowings/{borrowing_id} | Update borrowing | No |
| DELETE | /borrowings/{borrowing_id} | Delete borrowing | No |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |

### Table: books
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| genre | VARCHAR(255) | NOT NULL |
| isbn | VARCHAR(255) | NOT NULL |

### Table: members
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| phone | VARCHAR(255) | NOT NULL |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| member_id | INTEGER | NOT NULL |
| book_id | INTEGER | NOT NULL |
| borrowing_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |

## Security Considerations
- **Authentication**: The system will use OAuth2 Password for user authentication.
- **Authorization**: The system will use Role-Based Access Control (RBAC) to authorize users based on their roles.
- **Data Encryption**: The system will use SSL/TLS encryption to secure data in transit.
- **Input Validation**: The system will validate user input to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Server**: The system will be deployed on a Linux-based server with a minimum of 2 GB RAM and 1 CPU core.
- **Database**: The system will use a SQLite database for simplicity in the MVP.
- **API Documentation**: The system will use Swagger UI to generate API documentation.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use OAuth2 Password for user authentication.
- **ADR-003**: Use Role-Based Access Control (RBAC) for authorization.
- **ADR-004**: Use Swagger UI to generate API documentation.