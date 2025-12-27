from datetime import date, datetime
from enum import Enum
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator
import re


class GenreEnum(str, Enum):
    fiction = "fiction"
    non_fiction = "non-fiction"
    science = "science"
    history = "history"
    biography = "biography"
    technology = "technology"


class MembershipTypeEnum(str, Enum):
    basic = "basic"
    premium = "premium"
    student = "student"


class TransactionStatusEnum(str, Enum):
    active = "active"
    returned = "returned"
    overdue = "overdue"


class SearchTypeEnum(str, Enum):
    title = "title"
    author = "author"
    both = "both"


class BookCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    author: str = Field(..., min_length=1, max_length=100)
    isbn: str = Field(...)
    published_year: int = Field(..., ge=1000, le=2024)
    genre: GenreEnum
    total_copies: int = Field(..., ge=1, le=1000)

    @field_validator('isbn')
    @classmethod
    def validate_isbn(cls, v: str) -> str:
        isbn_clean = re.sub(r'[^0-9X]', '', v.upper())
        if len(isbn_clean) == 10:
            if not re.match(r'^[0-9]{9}[0-9X]$', isbn_clean):
                raise ValueError('Invalid ISBN-10 format')
        elif len(isbn_clean) == 13:
            if not re.match(r'^[0-9]{13}$', isbn_clean):
                raise ValueError('Invalid ISBN-13 format')
        else:
            raise ValueError('ISBN must be 10 or 13 characters')
        return v


class Book(BaseModel):
    id: str
    title: str
    author: str
    isbn: str
    published_year: int
    genre: GenreEnum
    available_copies: int
    total_copies: int


class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    author: Optional[str] = Field(None, min_length=1, max_length=100)
    published_year: Optional[int] = Field(None, ge=1000, le=2024)
    genre: Optional[GenreEnum] = None
    total_copies: Optional[int] = Field(None, ge=1, le=1000)


class CopiesAdjustment(BaseModel):
    adjustment: int


class MemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = None
    membership_type: MembershipTypeEnum

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if not re.match(r'^\+[1-9]\d{1,14}$', v):
            raise ValueError('Phone must be in E.164 format (+[country][number])')
        return v


class Member(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone: Optional[str]
    membership_date: date
    membership_type: MembershipTypeEnum
    active: bool


class BorrowRequest(BaseModel):
    book_id: str
    member_id: str
    borrow_days: int = Field(..., ge=1, le=90)


class Transaction(BaseModel):
    id: str
    book_id: str
    member_id: str
    borrow_date: date
    due_date: date
    return_date: Optional[date]
    status: TransactionStatusEnum

    @model_validator(mode='after')
    def validate_dates(self):
        if self.due_date <= self.borrow_date:
            raise ValueError('due_date must be after borrow_date')
        if self.return_date and self.return_date < self.borrow_date:
            raise ValueError('return_date cannot be before borrow_date')
        return self


class ExtensionRequest(BaseModel):
    extension_days: int = Field(..., ge=1, le=30)


class BooksListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    books: list[Book]


class MembersListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    members: list[Member]


class TransactionsListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    transactions: list[Transaction]


class SearchResponse(BaseModel):
    query: str
    results: list[Book]


class GenreStatsResponse(BaseModel):
    total_books: int
    by_genre: dict[str, int]


class MemberBorrowedBooksResponse(BaseModel):
    member_id: str
    active_borrows: list[Transaction]


class OverdueTransactionsResponse(BaseModel):
    total_overdue: int
    transactions: list[Transaction]


class TransactionStatsResponse(BaseModel):
    total_transactions: int
    active_borrows: int
    returned_books: int
    overdue_books: int
    most_borrowed_books: list[dict]


class MessageResponse(BaseModel):
    message: str
    member_id: Optional[str] = None
    transaction_id: Optional[str] = None
    return_date: Optional[date] = None
    new_due_date: Optional[date] = None


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict = {}


class ErrorResponse(BaseModel):
    error: ErrorDetail
