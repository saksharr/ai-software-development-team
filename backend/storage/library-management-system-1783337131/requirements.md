# Requirements Document

## Overview
The Library Management System is designed to manage the daily operations of a library, including book cataloguing, member management, borrowing/return tracking, overdue notifications, and an admin dashboard. The system will have user authentication with different roles (admin, librarian, member) to ensure secure access to features and data.

## Functional Requirements
1. User Registration: The system shall allow new users to register with their details and assign a default role of 'member'.
2. User Login: The system shall allow registered users to log in with their credentials and authenticate their role.
3. Book Cataloguing: The system shall allow librarians to add, edit, and delete book records, including title, author, publisher, and ISBN.
4. Member Management: The system shall allow admins to add, edit, and delete member records, including name, email, and contact details.
5. Borrowing/Return Tracking: The system shall allow librarians to track borrowed books, including borrowing date, return date, and fine amounts.
6. Overdue Notifications: The system shall send automated notifications to members with overdue books.
7. Admin Dashboard: The system shall provide an admin dashboard for admins to view system reports, member statistics, and book inventory.

## Non-Functional Requirements
The system shall have a user-friendly interface, be scalable to accommodate increasing user and book data, and ensure data security and integrity.

## User Stories
* As a member, I want to be able to search for books by title, author, or genre so that I can find books of interest.
* As a librarian, I want to be able to manage book inventory so that I can ensure accurate tracking of books.
* As an admin, I want to be able to view system reports so that I can monitor system performance and make informed decisions.

## Acceptance Criteria
* The system shall allow users to register and log in successfully.
* The system shall display book catalogues and member records accurately.
* The system shall send overdue notifications to members with borrowed books.
* The system shall provide an admin dashboard with system reports and statistics.

## Assumptions and Constraints
Assumptions:
* The system will be used in a single library location.
* The system will have a maximum of 1000 registered members.
Constraints:
* The system shall be developed using open-source technologies.
* The system shall be deployed on a cloud-based server.