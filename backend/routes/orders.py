from datetime import date

from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func, select, text
from sqlalchemy.orm import joinedload, selectinload

from models import Author, Book, Edition, Order, OrderDetail, db
from utils.auth import admin_required
from utils.validation import clean_fields, filter_by_sale_date, int_arg, json_body

orders_bp = Blueprint('orders', __name__)

# Everything Order.to_dict() reads, loaded in three queries however many orders there are.
WITH_BOOK = selectinload(Order.order_details).joinedload(OrderDetail.edition).joinedload(Edition.book)
ORDER_LOADS = (
    WITH_BOOK.joinedload(Book.author),
    WITH_BOOK.joinedload(Book.info),
    WITH_BOOK.selectinload(Book.editions),
)


def order_page(query, by_line=False, **extra):
    """Sort the orders by date, then return the page asked for by page and per_page.

    by_line: the query uses has_line(). Both the count and the page then have to look at every matching
    line, so a window function gets both at once. Without it, two index reads are faster.
    """
    page = int_arg('page', 1, 1, 10 ** 9)
    per_page = min(max(int_arg('per_page', 10, 1, 10 ** 9), 5), 100)
    start = (page - 1) * per_page
    oldest_first = (Order.SaleDate, Order.OrderID)

    if by_line:
        rows = (query.options(*ORDER_LOADS).add_columns(func.count().over())
                .order_by(*oldest_first).offset(start).limit(per_page).all())
        orders = [order for order, _ in rows]
        total = rows[0][1] if rows else query.count()
    else:
        total = query.count()
        end = min(start + per_page, total)
        query = query.options(*ORDER_LOADS)
        if start >= total:
            orders = []
        elif start <= total // 2:
            orders = query.order_by(*oldest_first).offset(start).limit(end - start).all()
        else:
            # MySQL reads and drops every row before the offset, so reach late pages from the other end.
            newest_first = [column.desc() for column in oldest_first]
            orders = query.order_by(*newest_first).offset(total - end).limit(end - start).all()[::-1]

    return jsonify({
        **extra,
        "count": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
        "orders": [order.to_dict() for order in orders],
    })


def has_line(*conditions, join_book=False, join_author=False):
    """Condition: the order has a line that meets all conditions.

    EXISTS instead of JOIN + DISTINCT: with the join, MySQL walked all orders by date when few or no
    lines matched. See docs/query-performance.md.
    """
    line = select(OrderDetail.OrderID).where(OrderDetail.OrderID == Order.OrderID, *conditions)
    if join_book:
        line = line.join(Edition).join(Book)
    if join_author:
        line = line.join(Author)
    return line.correlate(Order).exists()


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
@orders_bp.route('/orders/search', methods=['GET'])
def search_orders():
    """List orders. All filters are optional and can be combined."""
    args = request.args
    order_id = args.get('search') or args.get('order_id')
    title, author = args.get('book_title'), args.get('author_last_name')
    min_quantity = int_arg('min_quantity', None, 0, 10 ** 9)

    query = filter_by_sale_date(Order.query)
    if order_id:
        query = query.filter(Order.OrderID.startswith(order_id, autoescape=True))  # uses the primary key

    # The collation ignores case, so no LOWER() is needed.
    line = []
    if args.get('isbn'):
        line.append(OrderDetail.ISBN == args['isbn'])
    if min_quantity:
        line.append(OrderDetail.Quantity >= min_quantity)
    if args.get('book_id'):
        line.append(Book.BookID == args['book_id'])
    if title:
        line.append(Book.Title.contains(title, autoescape=True))
    if author:
        line.append(Author.LastName.contains(author, autoescape=True))
    if line:
        query = query.filter(has_line(*line, join_book=bool(args.get('book_id') or title or author),
                                      join_author=bool(author)))
    return order_page(query, by_line=bool(line))


@orders_bp.route('/orders/by-isbn/<isbn>', methods=['GET'])
def get_orders_by_isbn(isbn):
    query = filter_by_sale_date(Order.query).filter(has_line(OrderDetail.ISBN == isbn))
    return order_page(query, by_line=True, isbn=isbn)


@orders_bp.route('/orders/summary', methods=['GET'])
def get_orders_summary():
    """Orders and items sold per month"""
    items = (select(func.sum(OrderDetail.Quantity)).where(OrderDetail.OrderID == Order.OrderID)
             .correlate(Order).scalar_subquery())
    query = db.session.query(
        func.date_format(Order.SaleDate, '%Y-%m').label('month'),
        func.count().label('order_count'),
        func.coalesce(func.sum(items), 0).label('total_items')
    ).select_from(Order)
    result = filter_by_sale_date(query).group_by(text('month')).order_by(text('month'))

    return jsonify({
        "summary": [
            {"month": row.month, "order_count": row.order_count, "total_items": int(row.total_items)}
            for row in result
        ]
    })


@orders_bp.route('/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    order = db.session.get(Order, order_id, options=ORDER_LOADS) or abort(404, "Order not found")
    return jsonify({"order": order.to_dict()})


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
    order = db.get_or_404(Order, order_id, description="Order not found")
    fields = clean_fields(Order, data, ("SaleDate",))
    items = parse_items(data['items'], order_id) if 'items' in data else None

    if 'SaleDate' in fields:
        order.SaleDate = fields['SaleDate']
    if items is not None:
        OrderDetail.query.filter_by(OrderID=order_id).delete()
        db.session.add_all(items)
    db.session.commit()
    return jsonify({"message": "Order updated successfully", "order": order.to_dict()})


@orders_bp.route('/orders/<order_id>', methods=['DELETE'])
@admin_required
def delete_order(order_id):
    order = db.get_or_404(Order, order_id, description="Order not found")
    OrderDetail.query.filter_by(OrderID=order_id).delete()
    db.session.delete(order)
    db.session.commit()
    return jsonify({"message": "Order deleted successfully"})


@orders_bp.route('/orders/books-sold/<book_id>', methods=['GET'])
def get_books_sold(book_id):
    """Orders and copies sold for each edition of a book"""
    editions = Edition.query.options(joinedload(Edition.book)).filter_by(BookID=book_id).all()
    if not editions:
        abort(404, "No editions found for this book ID")

    query = db.session.query(
        OrderDetail.ISBN,
        func.count(Order.OrderID.distinct()),
        func.sum(OrderDetail.Quantity)
    ).join(Order).filter(OrderDetail.ISBN.in_([edition.ISBN for edition in editions]))
    sold = {
        isbn: (order_count, int(quantity))
        for isbn, order_count, quantity in filter_by_sale_date(query).group_by(OrderDetail.ISBN)
    }

    sales = {}
    for edition in editions:
        order_count, quantity = sold.get(edition.ISBN, (0, 0))
        sales[edition.ISBN] = {
            "order_count": order_count,
            "total_quantity": quantity,
            "format": edition.Formatt,
            "price": float(edition.Price) if edition.Price is not None else None,
            "publication_date": edition.PublicationDate.isoformat() if edition.PublicationDate else None,
        }

    return jsonify({
        "book_id": book_id,
        "title": editions[0].book.Title,
        "sales_by_edition": sales,
        "total_editions": len(editions),
        "total_orders": sum(entry["order_count"] for entry in sales.values()),
        "total_books_sold": sum(entry["total_quantity"] for entry in sales.values()),
    })
