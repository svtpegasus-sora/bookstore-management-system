from datetime import date

from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func, text

from models import Author, Book, Edition, Order, OrderDetail, db
from utils.auth import admin_required
from utils.validation import clean_fields, filter_by_sale_date, int_arg, json_body

orders_bp = Blueprint('orders', __name__)


def order_page(query):
    """Sort the orders by date, then return the page asked for by page and per_page."""
    page = int_arg('page', 1, 1, 10 ** 9)
    per_page = min(max(int_arg('per_page', 10, 1, 10 ** 9), 5), 100)
    total_count = query.count()
    orders = query.order_by(Order.SaleDate, Order.OrderID).offset((page - 1) * per_page).limit(per_page).all()
    return {
        "count": total_count,
        "page": page,
        "per_page": per_page,
        "total_pages": (total_count + per_page - 1) // per_page,
        "orders": [order.to_dict() for order in orders],
    }


def parse_items(items, order_id):
    """Turn the items of a request into OrderDetail rows. Every ISBN must exist."""
    if not isinstance(items, list) or not items:
        abort(422, "items must be a list with at least one item. Use DELETE to remove an order")
    rows = []
    for number, item in enumerate(items, start=1):
        fields = clean_fields(OrderDetail, item, ("ItemID", "ISBN", "Quantity"), required=("ISBN",))
        if fields.setdefault("Quantity", 1) < 1:
            abort(422, "Quantity must be at least 1")
        fields.setdefault("ItemID", str(number))
        rows.append(OrderDetail(OrderID=order_id, **fields))

    isbns = {row.ISBN for row in rows}
    known = {isbn for (isbn,) in db.session.query(Edition.ISBN).filter(Edition.ISBN.in_(isbns))}
    if isbns - known:
        abort(400, f"Invalid ISBNs: {', '.join(sorted(isbns - known))}")
    return rows


@orders_bp.route('/orders', methods=['GET'])
def get_all_orders():
    order_id = request.args.get('order_id')
    isbn = request.args.get('isbn')
    book_id = request.args.get('book_id')

    query = filter_by_sale_date(Order.query)
    if order_id:
        query = query.filter(Order.OrderID.contains(order_id, autoescape=True))
    if isbn or book_id:
        query = query.join(OrderDetail).distinct()
    if isbn:
        query = query.filter(OrderDetail.ISBN == isbn)
    if book_id:
        query = query.join(Edition).filter(Edition.BookID == book_id)

    return jsonify(order_page(query)), 200

@orders_bp.route('/orders/search', methods=['GET'])
def search_orders():
    """Search by order ID, book title or author, combined with dates, ISBN and quantity"""
    search_term = request.args.get('search', '')
    isbn = request.args.get('isbn')
    min_quantity = int_arg('min_quantity', None, 0, 10 ** 9)
    book_title = request.args.get('book_title')
    author_last_name = request.args.get('author_last_name')

    query = filter_by_sale_date(Order.query)
    if search_term:
        query = query.filter(Order.OrderID.contains(search_term, autoescape=True))
    if isbn or min_quantity or book_title or author_last_name:
        query = query.join(OrderDetail).distinct()
    if isbn:
        query = query.filter(OrderDetail.ISBN == isbn)
    if min_quantity:
        query = query.filter(OrderDetail.Quantity >= min_quantity)
    if book_title or author_last_name:
        query = query.join(Edition).join(Book)
    if book_title:
        query = query.filter(func.lower(Book.Title).contains(book_title.lower(), autoescape=True))
    if author_last_name:
        query = query.join(Author).filter(
            func.lower(Author.LastName).contains(author_last_name.lower(), autoescape=True))

    return jsonify(order_page(query)), 200

@orders_bp.route('/orders/summary', methods=['GET'])
def get_orders_summary():
    """
    Get summary statistics for orders with optional date range filter
    Utilizes the idx_orders_saledate index
    """
    month = func.date_format(Order.SaleDate, '%Y-%m')
    query = db.session.query(
        month.label('month'),
        func.count(Order.OrderID.distinct()).label('order_count'),
        func.coalesce(func.sum(OrderDetail.Quantity), 0).label('total_items')
    ).outerjoin(OrderDetail, Order.OrderID == OrderDetail.OrderID)

    result = filter_by_sale_date(query).group_by(text('month')).order_by(text('month')).all()

    return jsonify({
        "summary": [
            {"month": row.month, "order_count": row.order_count, "total_items": int(row.total_items)}
            for row in result
        ]
    }), 200

@orders_bp.route('/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    order = db.session.get(Order, order_id)

    if not order:
        return jsonify({"message": "Order not found"}), 404

    return jsonify({"order": order.to_dict()}), 200

@orders_bp.route('/orders', methods=['POST'])
@admin_required
def create_order():
    data = json_body()
    fields = clean_fields(Order, {"SaleDate": date.today().isoformat(), **data}, ("OrderID", "SaleDate"), ("OrderID",))
    order = Order(**fields)
    items = parse_items(data['items'], order.OrderID) if 'items' in data else []
    db.session.add(order)
    db.session.flush()
    db.session.add_all(items)
    db.session.commit()
    return jsonify({"message": "Order created successfully", "order": order.to_dict()}), 201

@orders_bp.route('/orders/<order_id>', methods=['PUT'])
@admin_required
def update_order(order_id):
    """Change the date, the items, or both. When items is present it replaces all items."""
    data = json_body()
    order = db.session.get(Order, order_id)
    if not order:
        abort(404, "Order not found")

    fields = clean_fields(Order, data, ("SaleDate",))
    items = parse_items(data['items'], order_id) if 'items' in data else None

    if 'SaleDate' in fields:
        order.SaleDate = fields['SaleDate']
    if items is not None:
        OrderDetail.query.filter_by(OrderID=order_id).delete()
        db.session.add_all(items)
    db.session.commit()

    return jsonify({"message": "Order updated successfully", "order": order.to_dict()}), 200

@orders_bp.route('/orders/<order_id>', methods=['DELETE'])
@admin_required
def delete_order(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        abort(404, "Order not found")
    OrderDetail.query.filter_by(OrderID=order_id).delete()
    db.session.delete(order)
    db.session.commit()
    return jsonify({"message": "Order deleted successfully"}), 200

@orders_bp.route('/orders/by-isbn/<isbn>', methods=['GET'])
def get_orders_by_isbn(isbn):
    """Get all orders containing a specific ISBN"""
    query = Order.query.join(OrderDetail).filter(OrderDetail.ISBN == isbn).distinct()
    return jsonify({"isbn": isbn, **order_page(filter_by_sale_date(query))}), 200

@orders_bp.route('/orders/books-sold/<book_id>', methods=['GET'])
def get_books_sold(book_id):
    """
    Get sales information for a specific book across all its editions
    Using indexes on Edition.BookID and OrderDetails.ISBN
    """
    # First get all ISBNs for this book
    editions = Edition.query.filter_by(BookID=book_id).all()
    if not editions:
        return jsonify({"message": "No editions found for this book ID"}), 404

    # Get the book details
    book = db.session.get(Book, book_id)
    if not book:
        return jsonify({"message": "Book not found"}), 404

    # Build a query using these ISBNs
    isbn_list = [edition.ISBN for edition in editions]

    # Query for order count and total quantity
    query = db.session.query(
        OrderDetail.ISBN,
        func.count(Order.OrderID.distinct()).label('order_count'),
        func.sum(OrderDetail.Quantity).label('total_quantity')
    ).join(
        Order, OrderDetail.OrderID == Order.OrderID
    ).filter(
        OrderDetail.ISBN.in_(isbn_list)
    )

    query = filter_by_sale_date(query)

    # Group and get results
    results = query.group_by(OrderDetail.ISBN).all()

    # Format the results
    editions_data = {
        edition.ISBN: {
            "format": edition.Formatt,
            "price": float(edition.Price) if edition.Price is not None else None,
            "publication_date": edition.PublicationDate.strftime('%Y-%m-%d') if edition.PublicationDate else None
        } for edition in editions
    }

    sales_data = {}
    for isbn, order_count, total_quantity in results:
        sales_data[isbn] = {
            "order_count": order_count,
            "total_quantity": int(total_quantity),
            **editions_data.get(isbn, {})
        }

    # Add editions with no sales
    for isbn in isbn_list:
        if isbn not in sales_data:
            sales_data[isbn] = {
                "order_count": 0,
                "total_quantity": 0,
                **editions_data.get(isbn, {})
            }

    return jsonify({
        "book_id": book_id,
        "title": book.Title,
        "sales_by_edition": sales_data,
        "total_editions": len(isbn_list),
        "total_orders": sum(data["order_count"] for data in sales_data.values()),
        "total_books_sold": sum(data["total_quantity"] for data in sales_data.values())
    }), 200
