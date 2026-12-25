from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func, or_

from models import Author, Book, db
from utils.auth import admin_required
from utils.crud import create_row, delete_row, update_row
from utils.validation import int_arg

authors_bp = Blueprint('authors', __name__)

AUTHOR_FIELDS = ("AuthID", "FirstName", "LastName", "Birthday", "CountryOfResidence", "HrsWritingPerDay")


def filter_authors(query, name, country):
    if name:
        query = query.filter(or_(
            Author.FirstName.contains(name, autoescape=True), Author.LastName.contains(name, autoescape=True)))
    if country:
        query = query.filter(Author.CountryOfResidence.contains(country, autoescape=True))
    return query.order_by(Author.LastName, Author.FirstName)


def with_book_count(rows):
    return [{**author.to_dict(), "book_count": book_count} for author, book_count in rows]


@authors_bp.route('/authors', methods=['GET'])
def get_all_authors():
    query = filter_authors(Author.query, request.args.get('name'), request.args.get('country'))
    if first_name := request.args.get('first_name'):
        query = query.filter(Author.FirstName.contains(first_name, autoescape=True))
    if last_name := request.args.get('last_name'):
        query = query.filter(Author.LastName.contains(last_name, autoescape=True))
    writing_hours = int_arg('min_writing_hours', None, 0, 24)
    if writing_hours is not None:
        query = query.filter(Author.HrsWritingPerDay >= writing_hours)

    authors = [author.to_dict() for author in query]
    return jsonify({"count": len(authors), "authors": authors})


@authors_bp.route('/authors/prolific', methods=['GET'])
def get_prolific_authors():
    """Authors with the most books"""
    book_count = func.count(Book.BookID)
    rows = (db.session.query(Author, book_count).join(Book).group_by(Author.AuthID)
            .order_by(book_count.desc()).limit(int_arg('limit', 10, 1, 100)))
    authors = with_book_count(rows)
    return jsonify({"count": len(authors), "authors": authors})


@authors_bp.route('/authors/search', methods=['GET'])
def search_authors():
    name, country = request.args.get('q'), request.args.get('country')
    min_books = int_arg('min_books', None, 0, 10 ** 9)
    if not name and not country and min_books is None:
        abort(400, "At least one search parameter is required")

    if min_books is None:
        authors = [author.to_dict() for author in filter_authors(Author.query, name, country)]
    else:
        book_count = func.count(Book.BookID)
        rows = (db.session.query(Author, book_count).join(Book).group_by(Author.AuthID)
                .having(book_count >= min_books))
        authors = with_book_count(filter_authors(rows, name, country))
    return jsonify({"count": len(authors), "authors": authors})


@authors_bp.route('/authors/<auth_id>', methods=['GET'])
def get_author(auth_id):
    author = db.get_or_404(Author, auth_id, description="Author not found")
    return jsonify({
        "author": author.to_dict(),
        "book_count": len(author.books),
        "books": [book.to_dict() for book in author.books],
    })


@authors_bp.route('/authors', methods=['POST'])
@admin_required
def create_author():
    return create_row(Author, AUTHOR_FIELDS, required=("AuthID", "FirstName", "LastName"))


@authors_bp.route('/authors/<auth_id>', methods=['PUT'])
@admin_required
def update_author(auth_id):
    return update_row(Author, auth_id, AUTHOR_FIELDS)


@authors_bp.route('/authors/<auth_id>', methods=['DELETE'])
@admin_required
def delete_author(auth_id):
    return delete_row(Author, auth_id, children="books")
