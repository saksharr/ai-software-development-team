# Architecture: Library Management System

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| Authentication | OAuth2 Password | 2.0 |
| Authorization | Role-Based Access Control |  |
| Testing Framework | Pytest | 7.1 |
| Logging | Loguru | 0.7 |
| API Documentation | Swagger UI |  |

## System Components
- **API Layer**: Responsible for handling incoming HTTP requests and returning responses. This layer will be implemented using FastAPI.
- **Service Layer**: Acts as an intermediary between the API layer and the data layer. It encapsulates business logic and provides a clear interface for data access and manipulation.
- **Data Layer**: Responsible for storing and retrieving data from the database. This layer will be implemented using SQLAlchemy and SQLite.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /items | Create item | No |
| GET | /items | Retrieve all items | No |
| GET | /items/{item_id} | Retrieve item by ID | No |
| PUT | /items/{item_id} | Update item | Yes (Librarian) |
| DELETE | /items/{item_id} | Delete item | Yes (Librarian) |
| POST | /users | Create user | No |
| GET | /users | Retrieve all users | No |
| GET | /users/{user_id} | Retrieve user by ID | No |
| PUT | /users/{user_id} | Update user | Yes (Admin) |
| DELETE | /users/{user_id} | Delete user | Yes (Admin) |
| POST | /borrowings | Create borrowing | Yes (Member) |
| GET | /borrowings | Retrieve all borrowings | Yes (Librarian) |
| GET | /borrowings/{borrowing_id} | Retrieve borrowing by ID | Yes (Librarian) |
| PUT | /borrowings/{borrowing_id} | Update borrowing | Yes (Librarian) |
| DELETE | /borrowings/{borrowing_id} | Delete borrowing | Yes (Librarian) |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(255) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(255) | NOT NULL |
| email | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

### Table: items
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| title | VARCHAR(255) | NOT NULL |
| author | VARCHAR(255) | NOT NULL |
| publication_date | DATE | NOT NULL |
| genre | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

### Table: borrowings
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| user_id | INTEGER | NOT NULL |
| item_id | INTEGER | NOT NULL |
| borrowing_date | DATE | NOT NULL |
| return_date | DATE | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

## Security Considerations
- **Authentication**: The system will use OAuth2 Password for user authentication.
- **Authorization**: The system will use Role-Based Access Control to ensure that users with different roles have access to different features and data.
- **Data Encryption**: The system will use encryption to protect sensitive data, such as passwords and credit card numbers.
- **Input Validation**: The system will validate all user input to prevent SQL injection and cross-site scripting (XSS) attacks.

## Deployment Notes
- **Server**: The system will be deployed on a Linux-based server with a minimum of 2 GB RAM and 1 CPU core.
- **Database**: The system will use a SQLite database, which will be stored on the same server as the application.
- **Web Server**: The system will use a WSGI server, such as Gunicorn, to serve the application.
- **Load Balancer**: The system will use a load balancer to distribute incoming traffic across multiple servers.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use FastAPI as the web framework due to its high performance and ease of use.
- **ADR-003**: Use OAuth2 Password for user authentication due to its simplicity and ease of use.
- **ADR-004**: Use Role-Based Access Control for authorization due to its flexibility and ease of use.