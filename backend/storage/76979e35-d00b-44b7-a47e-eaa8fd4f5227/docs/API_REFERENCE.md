# API Reference

## Endpoints
### Books
* **GET /books**: Returns a list of all books in the catalog
* **POST /books**: Creates a new book record
* **GET /books/{book_id}**: Returns a specific book record
* **PUT /books/{book_id}**: Updates a book record
* **DELETE /books/{book_id}**: Deletes a book record

### Members
* **GET /members**: Returns a list of all members
* **POST /members**: Creates a new member record
* **GET /members/{member_id}**: Returns a specific member record
* **PUT /members/{member_id}**: Updates a member record
* **DELETE /members/{member_id}**: Deletes a member record

### Borrowings
* **POST /borrow**: Creates a new borrowing record
* **POST /return**: Creates a new return record

### Fines
* **GET /fines**: Returns a list of all fines

### Search
* **GET /search**: Returns a list of books that match the search query