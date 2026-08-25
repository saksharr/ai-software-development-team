# Architecture: school management system

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
| ORM | SQLAlchemy | 2.0 |
| Web Framework | FastAPI | 0.115 |
| API Client | requests | 2.28 |
| Authentication | OAuth2 Password Flow |  |
| Authorization | Role-Based Access Control |  |
| Logging | Loguru | 0.7 |
| Testing Framework | Pytest | 7.1 |
| Type Hinting | Pydantic | 1.9 |
| API Documentation | Swagger UI |  |

## System Components
- **API Layer**: This layer is responsible for handling incoming HTTP requests, validating input data, and returning responses to the clients. It will be implemented using FastAPI.
- **Service Layer**: This layer encapsulates the business logic of the system, interacting with the data layer to perform operations such as adding students, teachers, and managing attendance, marks, fees, timetables, and generating reports.
- **Data Layer**: This layer is responsible for storing and retrieving data from the database. It will be implemented using SQLite with SQLAlchemy as the ORM.

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /students | Create student | No |
| GET | /students | Retrieve all students | Yes |
| GET | /students/{student_id} | Retrieve student by ID | Yes |
| PUT | /students/{student_id} | Update student | Yes |
| DELETE | /students/{student_id} | Delete student | Yes |
| POST | /teachers | Create teacher | No |
| GET | /teachers | Retrieve all teachers | Yes |
| GET | /teachers/{teacher_id} | Retrieve teacher by ID | Yes |
| PUT | /teachers/{teacher_id} | Update teacher | Yes |
| DELETE | /teachers/{teacher_id} | Delete teacher | Yes |
| POST | /attendance | Create attendance record | Yes |
| GET | /attendance | Retrieve all attendance records | Yes |
| GET | /attendance/{attendance_id} | Retrieve attendance record by ID | Yes |
| PUT | /attendance/{attendance_id} | Update attendance record | Yes |
| DELETE | /attendance/{attendance_id} | Delete attendance record | Yes |
| POST | /marks | Create mark record | Yes |
| GET | /marks | Retrieve all mark records | Yes |
| GET | /marks/{mark_id} | Retrieve mark record by ID | Yes |
| PUT | /marks/{mark_id} | Update mark record | Yes |
| DELETE | /marks/{mark_id} | Delete mark record | Yes |
| POST | /fees | Create fee record | Yes |
| GET | /fees | Retrieve all fee records | Yes |
| GET | /fees/{fee_id} | Retrieve fee record by ID | Yes |
| PUT | /fees/{fee_id} | Update fee record | Yes |
| DELETE | /fees/{fee_id} | Delete fee record | Yes |
| POST | /timetables | Create timetable record | Yes |
| GET | /timetables | Retrieve all timetable records | Yes |
| GET | /timetables/{timetable_id} | Retrieve timetable record by ID | Yes |
| PUT | /timetables/{timetable_id} | Update timetable record | Yes |
| DELETE | /timetables/{timetable_id} | Delete timetable record | Yes |
| POST | /reports | Generate report | Yes |

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| username | VARCHAR(50) | NOT NULL |
| password | VARCHAR(255) | NOT NULL |
| role | VARCHAR(20) | NOT NULL |

### Table: students
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(100) | NOT NULL |
| email | VARCHAR(100) | NOT NULL |
| phone | VARCHAR(20) | NOT NULL |
| address | TEXT | NOT NULL |

### Table: teachers
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| name | VARCHAR(100) | NOT NULL |
| email | VARCHAR(100) | NOT NULL |
| phone | VARCHAR(20) | NOT NULL |
| address | TEXT | NOT NULL |

### Table: attendance
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| student_id | INTEGER | NOT NULL |
| date | DATE | NOT NULL |
| status | VARCHAR(10) | NOT NULL |

### Table: marks
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| student_id | INTEGER | NOT NULL |
| subject | VARCHAR(50) | NOT NULL |
| mark | DECIMAL(3, 2) | NOT NULL |

### Table: fees
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| student_id | INTEGER | NOT NULL |
| amount | DECIMAL(10, 2) | NOT NULL |
| payment_date | DATE | NOT NULL |

### Table: timetables
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
| student_id | INTEGER | NOT NULL |
| subject | VARCHAR(50) | NOT NULL |
| time | TIME | NOT NULL |

## Security Considerations
- **Authentication**: The system will use OAuth2 Password Flow for authentication.
- **Authorization**: The system will use Role-Based Access Control for authorization.
- **Data Encryption**: The system will use SSL/TLS encryption for data transmission.
- **Input Validation**: The system will validate all user input data to prevent SQL injection and cross-site scripting (XSS) attacks.
- **Error Handling**: The system will handle errors in a way that prevents sensitive information from being exposed.

## Deployment Notes
- **Server**: The system will be deployed on a Linux-based server with a minimum of 2 GB RAM and 1 CPU core.
- **Database**: The system will use SQLite as the database management system.
- **Web Framework**: The system will use FastAPI as the web framework.
- **API Client**: The system will use requests as the API client.
- **Logging**: The system will use Loguru for logging.
- **Testing Framework**: The system will use Pytest for testing.

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP.
- **ADR-002**: Use FastAPI as the web framework for its high performance and ease of use.
- **ADR-003**: Use OAuth2 Password Flow for authentication and Role-Based Access Control for authorization.
- **ADR-004**: Use SSL/TLS encryption for data transmission and input validation to prevent SQL injection and XSS attacks.