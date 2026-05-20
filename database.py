from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship
from datetime import datetime


DB_URL = "sqlite:///shop.db"

engine = create_engine(DB_URL)
LocalSession = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False)
    brand = Column(String(100), default="")
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    description = Column(String(500), default="")
    popularity = Column(Integer, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "brand": self.brand,
            "price": self.price,
            "stock": self.stock,
            "description": self.description,
            "popularity": self.popularity,
        }


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), default="")
    phone = Column(String(20), default="")
    address = Column(String(300), default="")
    created_at = Column(String(20), default="")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
        }


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    status = Column(String(30), default="pending")
    total = Column(Float, default=0.0)
    tax = Column(Float, default=0.0)
    delivery_address = Column(String(300), default="")
    delivery_option = Column(String(50), default="standard")
    created_at = Column(String(20), default="")
    updated_at = Column(String(20), default="")

    items = relationship("OrderItem", backref="order", cascade="all, delete-orphan")
    history = relationship("StatusHistory", backref="order", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "status": self.status,
            "total": self.total,
            "tax": self.tax,
            "delivery_address": self.delivery_address,
            "delivery_option": self.delivery_option,
            "created_at": self.created_at,
            "items": [i.to_dict() for i in self.items],
        }


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    product_name = Column(String(200), default="")
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0.0)

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
        }


class StatusHistory(Base):
    __tablename__ = "status_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    status = Column(String(30), nullable=False)
    note = Column(String(300), default="")
    at = Column(String(20), default="")

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "status": self.status,
            "note": self.note,
            "at": self.at,
        }


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    rating = Column(Integer, default=5)
    comment = Column(String(500), default="")
    created_at = Column(String(20), default="")

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "rating": self.rating,
            "comment": self.comment,
            "created_at": self.created_at,
        }


class ReturnRequest(Base):
    __tablename__ = "returns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    reason = Column(String(500), default="")
    status = Column(String(30), default="requested")
    refund_amount = Column(Float, default=0.0)
    created_at = Column(String(20), default="")

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "reason": self.reason,
            "status": self.status,
            "refund_amount": self.refund_amount,
            "created_at": self.created_at,
        }


def init_db():
    Base.metadata.create_all(engine)
    seed()


def seed():
    now = datetime.now().strftime("%d-%m-%Y %H:%M")
    with LocalSession() as session:
        if session.query(Customer).count() == 0:
            demo = Customer(
                name="Demo Customer",
                email="demo@example.com",
                phone="9999999999",
                address="221B Baker Street",
                created_at=now,
            )
            session.add(demo)

        if session.query(Product).count() == 0:
            items = [
                Product(name="Samsung 55 inch 4K TV", category="TV", brand="Samsung", price=54999.0, stock=10, description="55 inch 4K Smart TV with HDR", popularity=90),
                Product(name="LG OLED 65 inch TV", category="TV", brand="LG", price=149999.0, stock=5, description="65 inch OLED TV", popularity=80),
                Product(name="Sony Bravia 50 inch TV", category="TV", brand="Sony", price=64999.0, stock=8, description="50 inch Smart LED TV", popularity=70),
                Product(name="Whirlpool Double Door Fridge", category="Fridge", brand="Whirlpool", price=32999.0, stock=12, description="265L Double Door Refrigerator", popularity=85),
                Product(name="Samsung Side by Side Fridge", category="Fridge", brand="Samsung", price=84999.0, stock=4, description="600L Side by Side with water dispenser", popularity=75),
                Product(name="LG Single Door Fridge", category="Fridge", brand="LG", price=16999.0, stock=20, description="190L Single Door Fridge", popularity=60),
                Product(name="IFB 20L Convection Microwave", category="Microwave", brand="IFB", price=12499.0, stock=15, description="20L Convection Microwave Oven", popularity=78),
                Product(name="Samsung Solo Microwave 23L", category="Microwave", brand="Samsung", price=7999.0, stock=18, description="23L Solo Microwave", popularity=65),
                Product(name="LG Grill Microwave 28L", category="Microwave", brand="LG", price=14999.0, stock=10, description="28L Grill Microwave", popularity=70),
                Product(name="iPhone 15 Pro", category="Mobile", brand="Apple", price=134900.0, stock=25, description="6.1 inch Pro model 256GB", popularity=95),
                Product(name="Samsung Galaxy S24", category="Mobile", brand="Samsung", price=74999.0, stock=30, description="6.2 inch Galaxy S24 256GB", popularity=88),
                Product(name="OnePlus 12", category="Mobile", brand="OnePlus", price=64999.0, stock=20, description="6.7 inch OnePlus 12 256GB", popularity=72),
                Product(name="Google Pixel 8", category="Mobile", brand="Google", price=54999.0, stock=15, description="6.2 inch Pixel 8 128GB", popularity=68),
            ]
            session.add_all(items)

        session.commit()
