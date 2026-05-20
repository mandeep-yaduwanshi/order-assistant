from langchain.tools import tool
from sqlalchemy import func
from database import (
    LocalSession,
    Product,
    Customer,
    Order,
    OrderItem,
    StatusHistory,
    Feedback,
    ReturnRequest,
)
from datetime import datetime
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


TAX_RATE = 0.18
DEMO_CUSTOMER_ID = 1


def now_str():
    return datetime.now().strftime("%d-%m-%Y %H:%M")


def send_email(subject, html_body):
    host = os.getenv("SMTP_HOST", "")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASS", "")
    to_addr = os.getenv("ORDER_EMAIL_TO", "")

    if not host or not user or not to_addr:
        return "Email skipped (SMTP env vars not set)"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr
    msg.attach(MIMEText(html_body, "html"))

    try:
        server = smtplib.SMTP(host, port)
        server.starttls()
        server.login(user, password)
        server.sendmail(user, [to_addr], msg.as_string())
        server.quit()
        return f"Email sent to {to_addr}"
    except Exception as e:
        return f"Email failed: {e}"


def order_table_html(order):
    rows = ""
    for i, item in enumerate(order.items, start=1):
        rows += f"<tr><td>{i}</td><td>{item.product_name}</td><td>{item.quantity}</td></tr>"
    html = f"""
    <h3>Order #{order.id} Confirmation</h3>
    <p>Customer ID: {order.customer_id}</p>
    <p>Status: {order.status}</p>
    <p>Delivery to: {order.delivery_address}</p>
    <table border="1" cellpadding="6" cellspacing="0">
        <thead><tr><th>S.No</th><th>Item Name</th><th>Quantity</th></tr></thead>
        <tbody>{rows}</tbody>
    </table>
    <p>Subtotal: &#8377;{order.total - order.tax:,.2f}</p>
    <p>GST (18%): &#8377;{order.tax:,.2f}</p>
    <p><b>Total: &#8377;{order.total:,.2f}</b></p>
    """
    return html


@tool
def list_products(category: str = "all", brand: str = "all", search: str = "", max_price: float = 0.0):
    """
    Browse the product catalog. Optionally filter by category, brand, search keyword in name, or max price.

    Args:
        category: 'TV', 'Fridge', 'Microwave', 'Mobile' or 'all'
        brand: brand name or 'all'
        search: keyword that appears in product name or description
        max_price: only show products at or under this price. 0 means no limit.
    """
    with LocalSession() as session:
        q = session.query(Product)
        if category != "all":
            q = q.filter(func.lower(Product.category) == category.lower())
        if brand != "all":
            q = q.filter(func.lower(Product.brand) == brand.lower())
        if search:
            like = f"%{search.lower()}%"
            q = q.filter(func.lower(Product.name).like(like) | func.lower(Product.description).like(like))
        if max_price and max_price > 0:
            q = q.filter(Product.price <= max_price)

        rows = q.order_by(Product.category, Product.price).all()
        if not rows:
            return "No products match those filters."
        return [p.to_dict() for p in rows]


@tool
def recommend_products(category: str = "all", limit: int = 5):
    """
    Recommend popular products. If the customer has previous orders we bias toward categories they bought.

    Args:
        category: limit recommendations to this category, or 'all'
        limit: how many products to return
    """
    with LocalSession() as session:
        past_categories = (
            session.query(Product.category)
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .filter(Order.customer_id == DEMO_CUSTOMER_ID)
            .distinct()
            .all()
        )
        cats = [c[0] for c in past_categories]

        q = session.query(Product)
        if category != "all":
            q = q.filter(func.lower(Product.category) == category.lower())
        elif cats:
            q = q.filter(Product.category.in_(cats))

        rows = q.order_by(Product.popularity.desc()).limit(limit).all()
        if not rows:
            rows = session.query(Product).order_by(Product.popularity.desc()).limit(limit).all()
        return [p.to_dict() for p in rows]


@tool
def place_order(items: list, delivery_address: str = "", delivery_option: str = "standard"):
    """
    Place a new order for the current customer. Reduces stock, adds tax, records history and emails the order table.

    Args:
        items: list of objects like [{"product_id": 1, "quantity": 2}]. product_id is required, quantity defaults to 1.
        delivery_address: where to ship. If empty the saved customer address is used.
        delivery_option: 'standard', 'express' or 'pickup'
    """
    if not items:
        return "Cannot place order: items list is empty."

    with LocalSession() as session:
        customer = session.get(Customer, DEMO_CUSTOMER_ID)
        if not customer:
            return "Customer not found."

        address = delivery_address or customer.address

        order = Order(
            customer_id=customer.id,
            status="confirmed",
            delivery_address=address,
            delivery_option=delivery_option,
            created_at=now_str(),
            updated_at=now_str(),
        )
        session.add(order)
        session.flush()

        subtotal = 0.0
        for it in items:
            pid = int(it.get("product_id"))
            qty = int(it.get("quantity", 1))
            product = session.get(Product, pid)
            if not product:
                session.rollback()
                return f"Product id {pid} not found."
            if product.stock < qty:
                session.rollback()
                return f"Not enough stock for {product.name}. Available: {product.stock}"
            product.stock -= qty
            line = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                quantity=qty,
                unit_price=product.price,
            )
            session.add(line)
            subtotal += product.price * qty

        order.tax = round(subtotal * TAX_RATE, 2)
        order.total = round(subtotal + order.tax, 2)

        session.add(StatusHistory(order_id=order.id, status="confirmed", note="Order placed", at=now_str()))
        session.commit()
        session.refresh(order)

        mail_result = send_email(f"Order #{order.id} Confirmation", order_table_html(order))

        return {
            "message": "Order placed successfully",
            "email": mail_result,
            "order": order.to_dict(),
        }


@tool
def get_order(order_id: int):
    """
    Get full details of a single order including its items.

    Args:
        order_id: the order id to fetch
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        return order.to_dict()


@tool
def list_my_orders():
    """
    List all past and current orders for the current customer, most recent first.
    """
    with LocalSession() as session:
        orders = (
            session.query(Order)
            .filter(Order.customer_id == DEMO_CUSTOMER_ID)
            .order_by(Order.id.desc())
            .all()
        )
        if not orders:
            return "You have no orders yet."
        return [o.to_dict() for o in orders]


@tool
def modify_order(order_id: int, add_items: list = None, remove_item_ids: list = None, new_address: str = ""):
    """
    Modify an existing order before it ships. Add new items, remove items by their order_item id, or change address.

    Args:
        order_id: order to change
        add_items: list like [{"product_id": 3, "quantity": 1}]
        remove_item_ids: list of order_item ids to remove
        new_address: new delivery address
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        if order.status in ["shipped", "out_for_delivery", "delivered", "cancelled", "returned"]:
            return f"Order {order_id} cannot be modified (status: {order.status})."

        subtotal_change = 0.0

        if remove_item_ids:
            for rid in remove_item_ids:
                line = session.get(OrderItem, int(rid))
                if line and line.order_id == order.id:
                    product = session.get(Product, line.product_id)
                    if product:
                        product.stock += line.quantity
                    subtotal_change -= line.unit_price * line.quantity
                    session.delete(line)

        if add_items:
            for it in add_items:
                pid = int(it.get("product_id"))
                qty = int(it.get("quantity", 1))
                product = session.get(Product, pid)
                if not product:
                    return f"Product id {pid} not found."
                if product.stock < qty:
                    return f"Not enough stock for {product.name}. Available: {product.stock}"
                product.stock -= qty
                line = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    product_name=product.name,
                    quantity=qty,
                    unit_price=product.price,
                )
                session.add(line)
                subtotal_change += product.price * qty

        if new_address:
            order.delivery_address = new_address

        old_subtotal = order.total - order.tax
        new_subtotal = old_subtotal + subtotal_change
        order.tax = round(new_subtotal * TAX_RATE, 2)
        order.total = round(new_subtotal + order.tax, 2)
        order.updated_at = now_str()

        session.add(StatusHistory(order_id=order.id, status=order.status, note="Order modified", at=now_str()))
        session.commit()
        session.refresh(order)
        return {"message": "Order updated", "order": order.to_dict()}


@tool
def cancel_order(order_id: int):
    """
    Cancel an order if it has not been shipped yet. Restores stock.

    Args:
        order_id: order to cancel
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        if order.status in ["shipped", "out_for_delivery", "delivered"]:
            return f"Order {order_id} has already shipped and cannot be cancelled."
        if order.status == "cancelled":
            return f"Order {order_id} is already cancelled."

        for line in order.items:
            product = session.get(Product, line.product_id)
            if product:
                product.stock += line.quantity

        order.status = "cancelled"
        order.updated_at = now_str()
        session.add(StatusHistory(order_id=order.id, status="cancelled", note="Order cancelled by customer", at=now_str()))
        session.commit()
        return f"Order {order_id} has been cancelled and stock restored."


@tool
def track_order(order_id: int):
    """
    Get the current status and full status history of an order.

    Args:
        order_id: the order to track
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        history = [h.to_dict() for h in order.history]
        return {
            "order_id": order.id,
            "current_status": order.status,
            "delivery_option": order.delivery_option,
            "history": history,
        }


@tool
def advance_status(order_id: int, new_status: str, note: str = ""):
    """
    Move an order to the next stage. Used to simulate dispatch and delivery in the demo.

    Args:
        order_id: order to update
        new_status: one of 'processing', 'shipped', 'out_for_delivery', 'delivered'
        note: optional note for the status entry
    """
    allowed = ["processing", "shipped", "out_for_delivery", "delivered"]
    if new_status not in allowed:
        return f"Status must be one of {allowed}"

    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        order.status = new_status
        order.updated_at = now_str()
        session.add(StatusHistory(order_id=order.id, status=new_status, note=note or f"Order {new_status}", at=now_str()))
        session.commit()
        return f"Order {order_id} is now {new_status}."


@tool
def request_return(order_id: int, reason: str):
    """
    Request a return or refund for a delivered order.

    Args:
        order_id: the order to return
        reason: why the customer wants to return
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        if order.status != "delivered":
            return f"Returns are only allowed for delivered orders. Current status: {order.status}"

        r = ReturnRequest(
            order_id=order.id,
            reason=reason,
            status="requested",
            refund_amount=order.total,
            created_at=now_str(),
        )
        session.add(r)
        order.status = "returned"
        order.updated_at = now_str()
        session.add(StatusHistory(order_id=order.id, status="returned", note=f"Return requested: {reason}", at=now_str()))
        session.commit()
        session.refresh(r)
        return {"message": "Return request submitted", "return": r.to_dict()}


@tool
def submit_feedback(order_id: int, rating: int, comment: str = ""):
    """
    Save customer feedback for an order.

    Args:
        order_id: the order being reviewed
        rating: 1 to 5
        comment: optional text feedback
    """
    if rating < 1 or rating > 5:
        return "Rating must be between 1 and 5."

    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        fb = Feedback(order_id=order.id, rating=rating, comment=comment, created_at=now_str())
        session.add(fb)
        session.commit()
        return "Thanks for your feedback!"


@tool
def sales_report():
    """
    Admin tool. Returns a sales summary that excludes cancelled and returned orders from revenue.
    Cancelled and returned orders are still shown separately so admin can see lost revenue.
    """
    excluded = ["cancelled", "returned"]

    with LocalSession() as session:
        total_orders = session.query(func.count(Order.id)).scalar() or 0

        active_orders = (
            session.query(func.count(Order.id))
            .filter(~Order.status.in_(excluded))
            .scalar()
            or 0
        )

        net_revenue = (
            session.query(func.sum(Order.total))
            .filter(~Order.status.in_(excluded))
            .scalar()
            or 0.0
        )

        cancelled_count = (
            session.query(func.count(Order.id))
            .filter(Order.status == "cancelled")
            .scalar()
            or 0
        )
        cancelled_value = (
            session.query(func.sum(Order.total))
            .filter(Order.status == "cancelled")
            .scalar()
            or 0.0
        )

        returned_count = (
            session.query(func.count(Order.id))
            .filter(Order.status == "returned")
            .scalar()
            or 0
        )
        refund_value = (
            session.query(func.sum(Order.total))
            .filter(Order.status == "returned")
            .scalar()
            or 0.0
        )

        status_rows = (
            session.query(Order.status, func.count(Order.id))
            .group_by(Order.status)
            .all()
        )
        status_breakdown = {s: c for s, c in status_rows}

        top_rows = (
            session.query(OrderItem.product_name, func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(~Order.status.in_(excluded))
            .group_by(OrderItem.product_name)
            .order_by(func.sum(OrderItem.quantity).desc())
            .limit(5)
            .all()
        )
        top_products = [{"name": n, "qty_sold": int(q)} for n, q in top_rows]

        cat_rows = (
            session.query(Product.category, func.sum(OrderItem.quantity * OrderItem.unit_price))
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .filter(~Order.status.in_(excluded))
            .group_by(Product.category)
            .all()
        )
        category_revenue = {c: round(float(v or 0), 2) for c, v in cat_rows}

        fb_count = session.query(func.count(Feedback.id)).scalar() or 0
        fb_avg = session.query(func.avg(Feedback.rating)).scalar() or 0.0
        recent_comments = (
            session.query(Feedback)
            .filter(Feedback.comment != "")
            .order_by(Feedback.id.desc())
            .limit(5)
            .all()
        )
        feedback_summary = {
            "total_feedback": int(fb_count),
            "avg_rating": round(float(fb_avg), 2),
            "recent_comments": [
                {"order_id": f.order_id, "rating": f.rating, "comment": f.comment, "at": f.created_at}
                for f in recent_comments
            ],
        }

        return {
            "total_orders_placed": int(total_orders),
            "active_orders": int(active_orders),
            "net_revenue": round(float(net_revenue), 2),
            "cancelled_orders": int(cancelled_count),
            "cancelled_value_lost": round(float(cancelled_value), 2),
            "returned_orders": int(returned_count),
            "refund_value": round(float(refund_value), 2),
            "status_breakdown": status_breakdown,
            "top_products": top_products,
            "category_revenue": category_revenue,
            "feedback": feedback_summary,
        }


@tool
def product_analytics(product_id: int = 0, product_name: str = ""):
    """
    Admin tool. Returns analytics for a single product including units sold, revenue, number of orders, average feedback rating and recent feedback comments from orders that contained this product.

    Args:
        product_id: id of the product to analyze
        product_name: alternative way to find the product by name (partial match)
    """
    excluded = ["cancelled", "returned"]

    with LocalSession() as session:
        product = None
        if product_id:
            product = session.get(Product, int(product_id))
        elif product_name:
            product = (
                session.query(Product)
                .filter(func.lower(Product.name).like(f"%{product_name.lower()}%"))
                .first()
            )

        if not product:
            return "Product not found. Provide a valid product_id or product_name."

        units_sold = (
            session.query(func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(OrderItem.product_id == product.id)
            .filter(~Order.status.in_(excluded))
            .scalar()
            or 0
        )

        revenue = (
            session.query(func.sum(OrderItem.quantity * OrderItem.unit_price))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(OrderItem.product_id == product.id)
            .filter(~Order.status.in_(excluded))
            .scalar()
            or 0.0
        )

        orders_count = (
            session.query(func.count(func.distinct(Order.id)))
            .join(OrderItem, OrderItem.order_id == Order.id)
            .filter(OrderItem.product_id == product.id)
            .filter(~Order.status.in_(excluded))
            .scalar()
            or 0
        )

        cancelled_for_product = (
            session.query(func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(OrderItem.product_id == product.id)
            .filter(Order.status == "cancelled")
            .scalar()
            or 0
        )

        returned_for_product = (
            session.query(func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .filter(OrderItem.product_id == product.id)
            .filter(Order.status == "returned")
            .scalar()
            or 0
        )

        avg_rating = (
            session.query(func.avg(Feedback.rating))
            .join(Order, Order.id == Feedback.order_id)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .filter(OrderItem.product_id == product.id)
            .scalar()
            or 0.0
        )

        rating_count = (
            session.query(func.count(Feedback.id))
            .join(Order, Order.id == Feedback.order_id)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .filter(OrderItem.product_id == product.id)
            .scalar()
            or 0
        )

        comments = (
            session.query(Feedback)
            .join(Order, Order.id == Feedback.order_id)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .filter(OrderItem.product_id == product.id)
            .filter(Feedback.comment != "")
            .order_by(Feedback.id.desc())
            .limit(10)
            .all()
        )
        comment_list = [
            {"order_id": c.order_id, "rating": c.rating, "comment": c.comment, "at": c.created_at}
            for c in comments
        ]

        return {
            "product": product.to_dict(),
            "units_sold": int(units_sold),
            "revenue": round(float(revenue), 2),
            "orders_count": int(orders_count),
            "cancelled_units": int(cancelled_for_product),
            "returned_units": int(returned_for_product),
            "current_stock": product.stock,
            "avg_rating": round(float(avg_rating), 2),
            "rating_count": int(rating_count),
            "recent_comments": comment_list,
        }


@tool
def email_order(order_id: int):
    """
    Re-send the order summary table to the configured email address.

    Args:
        order_id: order to email
    """
    with LocalSession() as session:
        order = session.get(Order, order_id)
        if not order:
            return f"Order {order_id} not found."
        return send_email(f"Order #{order.id} Summary", order_table_html(order))
