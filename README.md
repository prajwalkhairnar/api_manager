# Library Management System API

A RESTful API system for managing a library's books, members, and borrowing transactions. Built with FastAPI, this system provides 20 comprehensive endpoints with validation, error handling, and interactive OpenAPI documentation.

## Features

- **20 RESTful API Endpoints** organized into three main categories:
  - 7 Books endpoints
  - 6 Members endpoints
  - 7 Transactions endpoints
- **Comprehensive Data Validation** using Pydantic v2
- **Interactive API Documentation** with Swagger UI and ReDoc
- **In-Memory Storage** for easy testing and development
- **Proper Error Handling** with standardized error responses
- **OpenAPI 3.0 Specification** for easy integration

## Technology Stack

- **Framework**: FastAPI 0.104.1
- **Python Version**: 3.9+
- **Validation**: Pydantic v2.5.0
- **Documentation**: OpenAPI 3.0 (Swagger UI & ReDoc)
- **Storage**: In-memory Python dictionaries

## Project Structure

```
library-api/
├── main.py                 # Main FastAPI application with all endpoints
├── models.py               # Pydantic models with validation
├── swagger.yaml            # OpenAPI 3.0 specification
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download the project**:
   ```bash
   cd library-api
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv

   # On Windows
   venv\Scripts\activate

   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the API

### Start the Server

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: **http://localhost:8000**

### Access Documentation

Once the server is running, you can access the interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints Overview

### Books Endpoints (7)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/books` | Get all books with optional filtering |
| GET | `/api/v1/books/{book_id}` | Get a specific book by ID |
| POST | `/api/v1/books` | Create a new book |
| POST | `/api/v1/books/{book_id}/update` | Update book details |
| GET | `/api/v1/books/search` | Search books by title or author |
| GET | `/api/v1/books/genres/stats` | Get statistics by genre |
| POST | `/api/v1/books/{book_id}/adjust-copies` | Adjust number of copies |

### Members Endpoints (6)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/members` | Get all members with optional filtering |
| GET | `/api/v1/members/{member_id}` | Get a specific member by ID |
| POST | `/api/v1/members` | Register a new member |
| POST | `/api/v1/members/{member_id}/deactivate` | Deactivate a member account |
| POST | `/api/v1/members/{member_id}/activate` | Reactivate a member account |
| GET | `/api/v1/members/{member_id}/borrowed-books` | Get member's borrowed books |

### Transactions Endpoints (7)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/transactions` | Get all transactions with optional filtering |
| GET | `/api/v1/transactions/{transaction_id}` | Get a specific transaction |
| POST | `/api/v1/transactions/borrow` | Create a new borrow transaction |
| POST | `/api/v1/transactions/{transaction_id}/return` | Mark a book as returned |
| GET | `/api/v1/transactions/overdue` | Get all overdue transactions |
| POST | `/api/v1/transactions/{transaction_id}/extend` | Extend due date |
| GET | `/api/v1/transactions/stats` | Get transaction statistics |

## Testing the API

### Using Swagger UI (Recommended)

1. Navigate to http://localhost:8000/docs
2. Explore the available endpoints
3. Click on any endpoint to expand it
4. Click "Try it out" to test the endpoint
5. Fill in the required parameters
6. Click "Execute" to send the request
7. View the response

### Using cURL

#### Create a Book
```bash
curl -X POST "http://localhost:8000/api/v1/books" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Great Gatsby",
    "author": "F. Scott Fitzgerald",
    "isbn": "978-0-7432-7356-5",
    "published_year": 1925,
    "genre": "fiction",
    "total_copies": 5
  }'
```

#### Get All Books
```bash
curl -X GET "http://localhost:8000/api/v1/books"
```

#### Search Books
```bash
curl -X GET "http://localhost:8000/api/v1/books/search?q=gatsby&search_type=title"
```

#### Register a Member
```bash
curl -X POST "http://localhost:8000/api/v1/members" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john.doe@example.com",
    "phone": "+12345678901",
    "membership_type": "basic"
  }'
```

#### Borrow a Book
```bash
curl -X POST "http://localhost:8000/api/v1/transactions/borrow" \
  -H "Content-Type: application/json" \
  -d '{
    "book_id": "<book_id_here>",
    "member_id": "<member_id_here>",
    "borrow_days": 14
  }'
```

### Using Python Requests

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# Create a book
book_data = {
    "title": "1984",
    "author": "George Orwell",
    "isbn": "978-0-452-28423-4",
    "published_year": 1949,
    "genre": "fiction",
    "total_copies": 3
}
response = requests.post(f"{BASE_URL}/books", json=book_data)
print(response.json())

# Get all books
response = requests.get(f"{BASE_URL}/books")
print(response.json())

# Search for books
response = requests.get(f"{BASE_URL}/books/search", params={"q": "orwell", "search_type": "author"})
print(response.json())
```

## Data Models

### Book
- `id`: UUID (auto-generated)
- `title`: String (1-200 chars, required)
- `author`: String (1-100 chars, required)
- `isbn`: String (ISBN-10 or ISBN-13 format, required)
- `published_year`: Integer (1000-2024, required)
- `genre`: Enum (fiction, non-fiction, science, history, biography, technology)
- `available_copies`: Integer (0-1000, auto-managed)
- `total_copies`: Integer (1-1000, required)

### Member
- `id`: UUID (auto-generated)
- `name`: String (1-100 chars, required)
- `email`: Email (valid format, unique, required)
- `phone`: String (E.164 format, optional)
- `membership_date`: Date (auto-set to today)
- `membership_type`: Enum (basic, premium, student)
- `active`: Boolean (default: true)

### Transaction
- `id`: UUID (auto-generated)
- `book_id`: UUID (must exist, required)
- `member_id`: UUID (must exist, required)
- `borrow_date`: Date (auto-set to today)
- `due_date`: Date (calculated from borrow_days)
- `return_date`: Date (nullable, set when returned)
- `status`: Enum (active, returned, overdue)

## Validation Rules

### Book Validation
- ISBN must be valid ISBN-10 (10 digits) or ISBN-13 (13 digits)
- Published year must be between 1000 and 2024
- Total copies must be between 1 and 1000
- Available copies cannot exceed total copies

### Member Validation
- Email must be valid format and unique
- Phone must be in E.164 format: `+[country][number]` (e.g., +12345678901)
- Name must be 1-100 characters

### Transaction Validation
- Book must exist and have available copies
- Member must exist and be active
- Borrow days must be between 1 and 90
- Extension days must be between 1 and 30
- Maximum 2 extensions per transaction

## Error Responses

All errors follow this standardized format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {}
  }
}
```

### HTTP Status Codes
- **200 OK**: Successful GET/POST operation
- **201 Created**: Resource successfully created
- **400 Bad Request**: Validation error or invalid request
- **404 Not Found**: Resource not found
- **409 Conflict**: Resource already exists (duplicate ISBN or email)
- **500 Internal Server Error**: Unexpected server error

## Sample Test Workflow

Here's a complete workflow to test all functionality:

1. **Create Books**:
   - Create 3-5 books with different genres
   - Verify creation with GET /api/v1/books

2. **Register Members**:
   - Register 2-3 members with different membership types
   - Verify with GET /api/v1/members

3. **Borrow Books**:
   - Create borrow transactions for different members
   - Verify available_copies decreases

4. **Search and Filter**:
   - Search books by title/author
   - Filter books by genre and availability
   - Get genre statistics

5. **Manage Transactions**:
   - View all transactions
   - Check overdue transactions
   - Extend due dates
   - Return books

6. **Test Error Cases**:
   - Try to borrow unavailable book
   - Try to create duplicate ISBN
   - Try to register duplicate email
   - Try to deactivate member with active borrows

## Development Notes

### In-Memory Storage
- All data is stored in Python dictionaries
- Data is reset when the server restarts
- Ideal for testing and development
- No database setup required

### Transaction Status Updates
- The system automatically updates transaction statuses to "overdue" when viewing transactions if the due date has passed

### Extensions
- Members can extend borrow periods up to 2 times
- Extensions can be 1-30 days
- Extending an overdue book changes status back to "active" if new due date is in the future

## Troubleshooting

### Port Already in Use
If port 8000 is already in use, specify a different port:
```bash
uvicorn main:app --reload --port 8001
```

### Import Errors
Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Virtual Environment Issues
Ensure the virtual environment is activated before installing dependencies or running the server.

## License

This project is provided as-is for educational and development purposes.

## Contributing

This is a standalone project. Feel free to fork and modify as needed.

## Support

For issues or questions:
1. Check the interactive documentation at `/docs`
2. Review the OpenAPI specification in `swagger.yaml`
3. Examine the code comments and docstrings in `main.py` and `models.py`