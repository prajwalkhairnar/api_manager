from fastapi import FastAPI, HTTPException, Query, Path
from fastapi.responses import JSONResponse
from datetime import date, timedelta
from uuid import uuid4
from typing import Optional
from models import (
    Book, BookCreate, BookUpdate, CopiesAdjustment,
    Member, MemberCreate,
    Transaction, BorrowRequest, ExtensionRequest,
    BooksListResponse, MembersListResponse, TransactionsListResponse,
    SearchResponse, GenreStatsResponse, MemberBorrowedBooksResponse,
    OverdueTransactionsResponse, TransactionStatsResponse, MessageResponse,
    ErrorResponse, ErrorDetail,
    GenreEnum, MembershipTypeEnum, TransactionStatusEnum, SearchTypeEnum
)

app = FastAPI(
    title="Library Management System API",
    description="A RESTful API for managing library books, members, and borrowing transactions",
    version="1.0.0"
)

books_db: dict[str, dict] = {}
members_db: dict[str, dict] = {}
transactions_db: dict[str, dict] = {}


def create_error_response(code: str, message: str, details: dict = None) -> JSONResponse:
    return JSONResponse(
        status_code=400 if code.startswith("VALIDATION") or code.startswith("INVALID") else 404 if code.startswith("NOT_FOUND") else 409 if code.startswith("CONFLICT") else 500,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {}
            }
        }
    )


def update_transaction_statuses():
    today = date.today()
    for trans_id, trans in transactions_db.items():
        if trans["status"] == "active" and trans["due_date"] < today:
            trans["status"] = "overdue"


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to Library Management System API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get(
    "/api/v1/books",
    response_model=BooksListResponse,
    tags=["Books"],
    summary="Retrieve all books with optional filtering"
)
async def get_books(
    genre: Optional[GenreEnum] = Query(None, description="Filter by genre"),
    available_only: bool = Query(False, description="Show only available books"),
    limit: int = Query(50, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    filtered_books = list(books_db.values())

    if genre:
        filtered_books = [b for b in filtered_books if b["genre"] == genre]

    if available_only:
        filtered_books = [b for b in filtered_books if b["available_copies"] > 0]

    total = len(filtered_books)
    paginated_books = filtered_books[offset:offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "books": paginated_books
    }


@app.get(
    "/api/v1/books/{book_id}",
    response_model=Book,
    tags=["Books"],
    summary="Retrieve a specific book by ID"
)
async def get_book(
    book_id: str = Path(..., description="UUID of the book")
):
    try:
        uuid4().hex if book_id else None
    except:
        raise HTTPException(status_code=400, detail="Invalid book_id format")

    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    return books_db[book_id]


@app.post(
    "/api/v1/books",
    response_model=Book,
    status_code=201,
    tags=["Books"],
    summary="Create a new book"
)
async def create_book(book: BookCreate):
    for existing_book in books_db.values():
        if existing_book["isbn"] == book.isbn:
            raise HTTPException(status_code=409, detail="Book with ISBN already exists")

    book_id = str(uuid4())
    new_book = {
        "id": book_id,
        "title": book.title,
        "author": book.author,
        "isbn": book.isbn,
        "published_year": book.published_year,
        "genre": book.genre,
        "available_copies": book.total_copies,
        "total_copies": book.total_copies
    }

    books_db[book_id] = new_book
    return new_book


@app.post(
    "/api/v1/books/{book_id}/update",
    response_model=Book,
    tags=["Books"],
    summary="Update book details"
)
async def update_book(
    book_id: str = Path(..., description="UUID of the book"),
    book_update: BookUpdate = None
):
    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    book = books_db[book_id]

    if book_update.title is not None:
        book["title"] = book_update.title
    if book_update.author is not None:
        book["author"] = book_update.author
    if book_update.published_year is not None:
        book["published_year"] = book_update.published_year
    if book_update.genre is not None:
        book["genre"] = book_update.genre
    if book_update.total_copies is not None:
        borrowed_copies = book["total_copies"] - book["available_copies"]
        if book_update.total_copies < borrowed_copies:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot set total_copies below currently borrowed copies ({borrowed_copies})"
            )
        book["available_copies"] = book_update.total_copies - borrowed_copies
        book["total_copies"] = book_update.total_copies

    return book


@app.get(
    "/api/v1/books/search",
    response_model=SearchResponse,
    tags=["Books"],
    summary="Search books by title or author"
)
async def search_books(
    q: str = Query(..., min_length=2, description="Search query"),
    search_type: SearchTypeEnum = Query(SearchTypeEnum.both, description="Search in title, author, or both")
):
    query_lower = q.lower()
    results = []

    for book in books_db.values():
        if search_type == SearchTypeEnum.title:
            if query_lower in book["title"].lower():
                results.append(book)
        elif search_type == SearchTypeEnum.author:
            if query_lower in book["author"].lower():
                results.append(book)
        else:
            if query_lower in book["title"].lower() or query_lower in book["author"].lower():
                results.append(book)

    return {
        "query": q,
        "results": results
    }


@app.get(
    "/api/v1/books/genres/stats",
    response_model=GenreStatsResponse,
    tags=["Books"],
    summary="Get statistics of books by genre"
)
async def get_genre_stats():
    genre_counts = {}

    for book in books_db.values():
        genre = book["genre"]
        genre_counts[genre] = genre_counts.get(genre, 0) + 1

    return {
        "total_books": len(books_db),
        "by_genre": genre_counts
    }


@app.post(
    "/api/v1/books/{book_id}/adjust-copies",
    response_model=Book,
    tags=["Books"],
    summary="Adjust the total number of copies for a book"
)
async def adjust_copies(
    book_id: str = Path(..., description="UUID of the book"),
    adjustment: CopiesAdjustment = None
):
    if book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    book = books_db[book_id]
    new_total = book["total_copies"] + adjustment.adjustment

    if new_total < 0:
        raise HTTPException(status_code=400, detail="Adjustment would result in negative total copies")

    borrowed_copies = book["total_copies"] - book["available_copies"]
    if new_total < borrowed_copies:
        raise HTTPException(
            status_code=400,
            detail=f"Adjustment would result in total copies ({new_total}) less than borrowed copies ({borrowed_copies})"
        )

    book["available_copies"] = new_total - borrowed_copies
    book["total_copies"] = new_total

    return book


@app.get(
    "/api/v1/members",
    response_model=MembersListResponse,
    tags=["Members"],
    summary="Retrieve all members"
)
async def get_members(
    membership_type: Optional[MembershipTypeEnum] = Query(None, description="Filter by membership type"),
    active_only: bool = Query(True, description="Show only active members"),
    limit: int = Query(50, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    filtered_members = list(members_db.values())

    if membership_type:
        filtered_members = [m for m in filtered_members if m["membership_type"] == membership_type]

    if active_only:
        filtered_members = [m for m in filtered_members if m["active"]]

    total = len(filtered_members)
    paginated_members = filtered_members[offset:offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "members": paginated_members
    }


@app.get(
    "/api/v1/members/{member_id}",
    response_model=Member,
    tags=["Members"],
    summary="Retrieve a specific member by ID"
)
async def get_member(
    member_id: str = Path(..., description="UUID of the member")
):
    if member_id not in members_db:
        raise HTTPException(status_code=404, detail="Member not found")

    return members_db[member_id]


@app.post(
    "/api/v1/members",
    response_model=Member,
    status_code=201,
    tags=["Members"],
    summary="Register a new member"
)
async def create_member(member: MemberCreate):
    for existing_member in members_db.values():
        if existing_member["email"] == member.email:
            raise HTTPException(status_code=409, detail="Email already registered")

    member_id = str(uuid4())
    new_member = {
        "id": member_id,
        "name": member.name,
        "email": member.email,
        "phone": member.phone,
        "membership_date": date.today(),
        "membership_type": member.membership_type,
        "active": True
    }

    members_db[member_id] = new_member
    return new_member


@app.post(
    "/api/v1/members/{member_id}/deactivate",
    response_model=MessageResponse,
    tags=["Members"],
    summary="Deactivate a member account"
)
async def deactivate_member(
    member_id: str = Path(..., description="UUID of the member")
):
    if member_id not in members_db:
        raise HTTPException(status_code=404, detail="Member not found")

    active_borrows = [
        t for t in transactions_db.values()
        if t["member_id"] == member_id and t["status"] == "active"
    ]

    if active_borrows:
        raise HTTPException(
            status_code=400,
            detail=f"Member has {len(active_borrows)} active borrow(s). Cannot deactivate."
        )

    members_db[member_id]["active"] = False

    return {
        "message": "Member deactivated successfully",
        "member_id": member_id
    }


@app.post(
    "/api/v1/members/{member_id}/activate",
    response_model=MessageResponse,
    tags=["Members"],
    summary="Reactivate a member account"
)
async def activate_member(
    member_id: str = Path(..., description="UUID of the member")
):
    if member_id not in members_db:
        raise HTTPException(status_code=404, detail="Member not found")

    members_db[member_id]["active"] = True

    return {
        "message": "Member activated successfully",
        "member_id": member_id
    }


@app.get(
    "/api/v1/members/{member_id}/borrowed-books",
    response_model=MemberBorrowedBooksResponse,
    tags=["Members"],
    summary="Get all books currently borrowed by a member"
)
async def get_member_borrowed_books(
    member_id: str = Path(..., description="UUID of the member")
):
    if member_id not in members_db:
        raise HTTPException(status_code=404, detail="Member not found")

    update_transaction_statuses()

    active_borrows = [
        t for t in transactions_db.values()
        if t["member_id"] == member_id and t["status"] in ["active", "overdue"]
    ]

    return {
        "member_id": member_id,
        "active_borrows": active_borrows
    }


@app.get(
    "/api/v1/transactions",
    response_model=TransactionsListResponse,
    tags=["Transactions"],
    summary="Retrieve all transactions"
)
async def get_transactions(
    status: Optional[TransactionStatusEnum] = Query(None, description="Filter by status"),
    member_id: Optional[str] = Query(None, description="Filter by member ID"),
    book_id: Optional[str] = Query(None, description="Filter by book ID"),
    limit: int = Query(50, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    update_transaction_statuses()

    filtered_transactions = list(transactions_db.values())

    if status:
        filtered_transactions = [t for t in filtered_transactions if t["status"] == status]

    if member_id:
        filtered_transactions = [t for t in filtered_transactions if t["member_id"] == member_id]

    if book_id:
        filtered_transactions = [t for t in filtered_transactions if t["book_id"] == book_id]

    total = len(filtered_transactions)
    paginated_transactions = filtered_transactions[offset:offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "transactions": paginated_transactions
    }


@app.get(
    "/api/v1/transactions/{transaction_id}",
    response_model=Transaction,
    tags=["Transactions"],
    summary="Retrieve a specific transaction"
)
async def get_transaction(
    transaction_id: str = Path(..., description="UUID of the transaction")
):
    update_transaction_statuses()

    if transaction_id not in transactions_db:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return transactions_db[transaction_id]


@app.post(
    "/api/v1/transactions/borrow",
    response_model=Transaction,
    status_code=201,
    tags=["Transactions"],
    summary="Create a new borrow transaction"
)
async def borrow_book(borrow: BorrowRequest):
    if borrow.book_id not in books_db:
        raise HTTPException(status_code=404, detail="Book not found")

    if borrow.member_id not in members_db:
        raise HTTPException(status_code=404, detail="Member not found")

    book = books_db[borrow.book_id]
    member = members_db[borrow.member_id]

    if not member["active"]:
        raise HTTPException(status_code=400, detail="Member account is not active")

    if book["available_copies"] <= 0:
        raise HTTPException(status_code=400, detail="Book not available")

    transaction_id = str(uuid4())
    borrow_date = date.today()
    due_date = borrow_date + timedelta(days=borrow.borrow_days)

    new_transaction = {
        "id": transaction_id,
        "book_id": borrow.book_id,
        "member_id": borrow.member_id,
        "borrow_date": borrow_date,
        "due_date": due_date,
        "return_date": None,
        "status": "active"
    }

    transactions_db[transaction_id] = new_transaction
    book["available_copies"] -= 1

    return new_transaction


@app.post(
    "/api/v1/transactions/{transaction_id}/return",
    response_model=MessageResponse,
    tags=["Transactions"],
    summary="Mark a book as returned"
)
async def return_book(
    transaction_id: str = Path(..., description="UUID of the transaction")
):
    if transaction_id not in transactions_db:
        raise HTTPException(status_code=404, detail="Transaction not found")

    transaction = transactions_db[transaction_id]

    if transaction["status"] == "returned":
        raise HTTPException(status_code=400, detail="Book already returned")

    return_date = date.today()
    transaction["return_date"] = return_date
    transaction["status"] = "returned"

    book = books_db[transaction["book_id"]]
    book["available_copies"] += 1

    return {
        "message": "Book returned successfully",
        "transaction_id": transaction_id,
        "return_date": return_date
    }


@app.get(
    "/api/v1/transactions/overdue",
    response_model=OverdueTransactionsResponse,
    tags=["Transactions"],
    summary="Get all overdue transactions"
)
async def get_overdue_transactions():
    update_transaction_statuses()

    overdue = [t for t in transactions_db.values() if t["status"] == "overdue"]

    return {
        "total_overdue": len(overdue),
        "transactions": overdue
    }


@app.post(
    "/api/v1/transactions/{transaction_id}/extend",
    response_model=MessageResponse,
    tags=["Transactions"],
    summary="Extend the due date of a borrow"
)
async def extend_due_date(
    transaction_id: str = Path(..., description="UUID of the transaction"),
    extension: ExtensionRequest = None
):
    if transaction_id not in transactions_db:
        raise HTTPException(status_code=404, detail="Transaction not found")

    transaction = transactions_db[transaction_id]

    if transaction["status"] == "returned":
        raise HTTPException(status_code=400, detail="Cannot extend returned book")

    if not hasattr(transaction, "_extensions"):
        transaction["_extensions"] = 0

    if transaction.get("_extensions", 0) >= 2:
        raise HTTPException(status_code=400, detail="Maximum extensions (2) reached")

    new_due_date = transaction["due_date"] + timedelta(days=extension.extension_days)
    transaction["due_date"] = new_due_date
    transaction["_extensions"] = transaction.get("_extensions", 0) + 1

    if transaction["status"] == "overdue" and new_due_date >= date.today():
        transaction["status"] = "active"

    return {
        "message": "Due date extended successfully",
        "transaction_id": transaction_id,
        "new_due_date": new_due_date
    }


@app.get(
    "/api/v1/transactions/stats",
    response_model=TransactionStatsResponse,
    tags=["Transactions"],
    summary="Get transaction statistics"
)
async def get_transaction_stats():
    update_transaction_statuses()

    total_transactions = len(transactions_db)
    active_borrows = sum(1 for t in transactions_db.values() if t["status"] == "active")
    returned_books = sum(1 for t in transactions_db.values() if t["status"] == "returned")
    overdue_books = sum(1 for t in transactions_db.values() if t["status"] == "overdue")

    book_borrow_counts = {}
    for trans in transactions_db.values():
        book_id = trans["book_id"]
        book_borrow_counts[book_id] = book_borrow_counts.get(book_id, 0) + 1

    most_borrowed = sorted(
        [
            {
                "book_id": book_id,
                "title": books_db.get(book_id, {}).get("title", "Unknown"),
                "borrow_count": count
            }
            for book_id, count in book_borrow_counts.items()
        ],
        key=lambda x: x["borrow_count"],
        reverse=True
    )[:5]

    return {
        "total_transactions": total_transactions,
        "active_borrows": active_borrows,
        "returned_books": returned_books,
        "overdue_books": overdue_books,
        "most_borrowed_books": most_borrowed
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
