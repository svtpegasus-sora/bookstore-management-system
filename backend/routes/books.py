from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload, selectinload

from models import Author, Book, Edition, Info, Order, OrderDetail, db
from utils.auth import admin_required
from utils.validation import clean_fields, int_arg, json_body, last_days

books_bp = Blueprint('books', __name__)

INFO_FIELDS = ("Genre", "SeriesID", "VolumeNumber", "StaffComment")
EDITION_FIELDS = ("ISBN", "Formatt", "PubID", "PublicationDate", "Pages", "PrintRunSizeK", "Price")

# Everything Book.to_dict_extended() reads, so that a list needs two queries and not three per book.
BOOK_LOADS = (joinedload(Book.author), joinedload(Book.info), selectinload(Book.editions))


def book_list(query):
    books = [book.to_dict_extended() for book in query.options(*BOOK_LOADS)]
    return {"count": len(books), "books": books}


def sold_between(start, end):
    """Copies sold per book in a period"""
    return (db.session.query(Edition.BookID, func.sum(OrderDetail.Quantity).label('total_sold'))
            .join(OrderDetail).join(Order)
            .filter(Order.SaleDate.between(start, end))
            .group_by(Edition.BookID))


@books_bp.route('/books', methods=['GET'])
def get_all_books():
    args = request.args
    query = Book.query
    if args.get('title'):
        query = query.filter(Book.Title.contains(args['title'], autoescape=True))
    if args.get('author_id'):
        query = query.filter(Book.AuthID == args['author_id'])
    if args.get('genre'):
        query = query.filter(Book.info.has(Info.Genre.contains(args['genre'], autoescape=True)))
    if args.get('series_id'):
        query = query.filter(Book.info.has(Info.SeriesID == args['series_id']))

    sort_columns = {'title': (Book.Title,), 'author': (Author.LastName, Author.FirstName)}
    columns = sort_columns.get(args.get('sort_by', 'title'), ())
    if columns and args.get('sort_by') == 'author':
        query = query.join(Author)
    descending = args.get('order', 'asc').lower() == 'desc'
    query = query.order_by(*(column.desc() if descending else column for column in columns))
    return jsonify(book_list(query))


@books_bp.route('/books/bestsellers', methods=['GET'])
def get_bestselling_books():
    _, start, end = last_days()
    best = sold_between(start, end).order_by(func.sum(OrderDetail.Quantity).desc()).limit(int_arg('limit', 10, 1, 100))
    total_sold = {book_id: int(total) for book_id, total in best}
    books = {book.BookID: book for book in Book.query.options(*BOOK_LOADS).filter(Book.BookID.in_(total_sold))}
    return jsonify({
        "count": len(total_sold),
        "bestsellers": [
            {**books[book_id].to_dict_extended(), "total_sold": total} for book_id, total in total_sold.items()
        ],
    })


@books_bp.route('/books/search', methods=['GET'])
def search_books():
    """Search by title, author name or genre"""
    term = request.args.get('q', '')
    if len(term) < 2:
        abort(400, "Search query must be at least 2 characters")
    return jsonify(book_list(Book.query.filter(or_(
        Book.Title.contains(term, autoescape=True),
        Book.author.has(or_(
            Author.FirstName.contains(term, autoescape=True), Author.LastName.contains(term, autoescape=True))),
        Book.info.has(Info.Genre.contains(term, autoescape=True)),
    ))))


@books_bp.route('/books/series/<series_id>', methods=['GET'])
def get_series_books(series_id):
    query = Book.query.join(Info).filter(Info.SeriesID == series_id).order_by(Info.VolumeNumber)
    return jsonify({"series_id": series_id, **book_list(query)})


@books_bp.route('/books/<book_id>', methods=['GET'])
def get_book(book_id):
    """A book, with the copies sold in the last days unless include_sales=false"""
    book = db.get_or_404(Book, book_id, description="Book not found")
    result = {"book": book.to_dict_extended()}
    if request.args.get('include_sales', 'true').lower() == 'true':
        days, start, end = last_days()
        sold = sold_between(start, end).filter(Edition.BookID == book_id).first()
        result["sales_data"] = {"days": days, "total_sold": int(sold.total_sold) if sold else 0}
    return jsonify(result)


@books_bp.route('/books', methods=['POST'])
@admin_required
def create_book():
    data = json_body()
    fields = clean_fields(Book, data, ("BookID", "Title", "AuthID"), required=("BookID", "Title"))
    if db.session.get(Book, fields['BookID']):
        abort(400, "Book with this ID already exists")
    book = Book(**fields)
    if 'info' in data:
        book.info = Info(**clean_fields(Info, data['info'], INFO_FIELDS))

    editions = data.get('editions', [])
    if not isinstance(editions, list):
        abort(422, "editions must be a list")
    for edition in editions:
        if isinstance(edition, dict) and 'Format' in edition:
            edition = {**edition, "Formatt": edition['Format']}  # the column name carries a typo
        book.editions.append(Edition(**clean_fields(Edition, edition, EDITION_FIELDS, ("ISBN",))))

    db.session.add(book)
    db.session.commit()
    return jsonify({"message": "Book created successfully", "book": book.to_dict_extended()}), 201


@books_bp.route('/books/<book_id>', methods=['PUT'])
@admin_required
def update_book(book_id):
    book = db.get_or_404(Book, book_id, description="Book not found")
    data = json_body()
    for name, value in clean_fields(Book, data, ("Title", "AuthID")).items():
        setattr(book, name, value)
    if 'info' in data:
        info_fields = clean_fields(Info, data['info'], INFO_FIELDS)
        if not book.info:
            book.info = Info()
        for name, value in info_fields.items():
            setattr(book.info, name, value)
    db.session.commit()
    return jsonify({"message": "Book updated successfully", "book": book.to_dict_extended()})


@books_bp.route('/books/<book_id>', methods=['DELETE'])
@admin_required
def delete_book(book_id):
    book = db.get_or_404(Book, book_id, description="Book not found")
    # Without this check SQLAlchemy would blank the BookID of these rows and leave them orphaned.
    if book.editions or book.awards or book.ratings or book.checkouts:
        abort(400, "Cannot delete book with associated editions, awards, ratings or checkouts")
    db.session.delete(book)
    db.session.commit()
    return jsonify({"message": "Book deleted successfully"})


@books_bp.route('/editions', methods=['GET'])
def get_editions():
    args = request.args
    query = Edition.query
    if args.get('book_id'):
        query = query.filter(Edition.BookID == args['book_id'])
    if args.get('format'):
        query = query.filter(Edition.Formatt.contains(args['format'], autoescape=True))
    if args.get('publisher_id'):
        query = query.filter(Edition.PubID == args['publisher_id'])
    max_price = args.get('max_price', type=float)
    if max_price is not None:
        query = query.filter(Edition.Price <= max_price)
    editions = [edition.to_dict() for edition in query]
    return jsonify({"count": len(editions), "editions": editions})


@books_bp.route('/editions/<isbn>', methods=['GET'])
def get_edition(isbn):
    edition = db.get_or_404(Edition, isbn, description="Edition not found")
    return jsonify({"edition": edition.to_dict(), "book": edition.book.to_dict() if edition.book else None})
