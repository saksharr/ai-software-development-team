# API Reference

## Book Endpoints
* **GET /books**: Returns a list of all books in the catalog.
* **POST /books**: Creates a new book record.
* **GET /books/{book_id}**: Returns a specific book record.
* **PUT /books/{book_id}**: Updates a book record.
* **DELETE /books/{book_id}**: Deletes a book record.

## Member Endpoints
* **GET /members**: Returns a list of all members.
* **POST /members**: Creates a new member record.
* **GET /members/{member_id}**: Returns a specific member record.
* **PUT /members/{member_id}**: Updates a member record.
* **DELETE /members/{member_id}**: Deletes a member record.

## Borrowing Endpoints
* **POST /borrow**: Creates a new borrowing record.
* **GET /borrow/{borrow_id}**: Returns a specific borrowing record.
* **PUT /borrow/{borrow_id}**: Updates a borrowing record.
* **DELETE /borrow/{borrow_id}**: Deletes a borrowing record.

## Search Endpoints
* **GET /search/books**: Searches for books by title, author, or ISBN.
* **GET /search/members**: Searches for members by name or contact information.