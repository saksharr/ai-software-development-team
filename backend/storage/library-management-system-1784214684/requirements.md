# Requirements Document

## Overview
The Library Management System is a web-based application designed to manage library operations efficiently. The system will enable users to catalog books, manage member information, track borrowing and returning of books, send overdue notifications, and provide an admin dashboard for monitoring and control.

## Functional Requirements

### Book Cataloguing
1. The system shall allow librarians to add, edit, and delete book records.
2. The system shall enable librarians to search for books by title, author, or ISBN.
3. The system shall display book information, including title, author, publication date, and availability.
4. The system shall allow librarians to update book availability and track borrowing history.

### Member Management
1. The system shall allow librarians to add, edit, and delete member records.
2. The system shall enable librarians to search for members by name, email, or member ID.
3. The system shall display member information, including name, email, and membership status.
4. The system shall allow librarians to update member information and track borrowing history.

### Borrowing and Returning
1. The system shall enable members to borrow books within their borrowing limit.
2. The system shall track borrowing history and display borrowed books for each member.
3. The system shall allow members to return borrowed books.
4. The system shall update book availability and member borrowing history upon return.

### Overdue Notifications
1. The system shall send overdue notifications to members with borrowed books.
2. The system shall track overdue books and display them in the admin dashboard.
3. The system shall allow librarians to customize notification settings.

### Admin Dashboard
1. The system shall provide an admin dashboard for monitoring and control.
2. The system shall display key performance indicators, including member count, book count, and borrowing history.
3. The system shall allow administrators to view and manage member and book records.
4. The system shall enable administrators to customize notification settings.

### User Authentication
1. The system shall implement user authentication with different roles (admin, librarian, member).
2. The system shall verify user credentials upon login.
3. The system shall restrict access to authorized users based on their roles.

### User Stories

#### As a member, I want to be able to borrow books, so that I can read them.
#### As a librarian, I want to be able to add and manage book records, so that I can maintain an accurate catalog.
#### As an admin, I want to be able to view and manage member and book records, so that I can monitor and control library operations.

### Acceptance Criteria

#### For borrowing books:
- The system shall allow members to borrow books within their borrowing limit.
- The system shall track borrowing history and display borrowed books for each member.
- The system shall update book availability and member borrowing history upon return.

#### For adding and managing book records:
- The system shall allow librarians to add, edit, and delete book records.
- The system shall enable librarians to search for books by title, author, or ISBN.
- The system shall display book information, including title, author, publication date, and availability.

#### For viewing and managing member and book records:
- The system shall provide an admin dashboard for monitoring and control.
- The system shall display key performance indicators, including member count, book count, and borrowing history.
- The system shall allow administrators to view and manage member and book records.

### Assumptions and Constraints

#### Assumptions:
- The system shall be developed using a web-based framework (e.g., React, Angular).
- The system shall be deployed on a cloud-based platform (e.g., AWS, Google Cloud).
- The system shall be accessible via a web browser.

#### Constraints:
- The system shall be developed within a 6-month timeframe.
- The system shall be tested and deployed within a 3-month timeframe.
- The system shall be developed with a budget of $100,000.