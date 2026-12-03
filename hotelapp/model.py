from enum import Enum as UserEnum
from sqlalchemy import Column, String, Float, Integer, Text, ForeignKey, Enum, Date
from sqlalchemy.orm import relationship
from hotelapp import db, len_password
from flask_login import UserMixin

class BaseModel(db.Model):
    __abstract__ = True
    id = Column(Integer, primary_key=True, autoincrement=True)

class CategoryGuest(UserEnum):
    DOMESTIC = 'Domestic'
    FOREIGN = 'Foreign'

class EmployeeRole(UserEnum):
    EMPLOYEE = 'EMPLOYEE'
    ADMIN = 'Admin'

class RoomState(UserEnum):
    AVAILABLE = 'AVAILABLE'
    FULL = 'FULL'
    MAINTENANCE = 'MAINTENANCE'
    RESERVED = 'RESERVED'

class Employee(BaseModel,UserMixin):
    __tablename__ = "employee"
    name = Column(String(50), nullable=False)
    role = Column(Enum(EmployeeRole), nullable=False, default=EmployeeRole.EMPLOYEE)

    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(len_password), nullable=False)

    receipt = relationship('Receipt', backref='employee', lazy=True)

class Guest(BaseModel,UserMixin):
    __tablename__ = "guest"
    name = Column(String(50), nullable=False)
    cccd = Column(String(15), nullable=False, unique=True)
    nationality = Column(String(50), nullable=False, default="Việt Nam")
    phone_number = Column(String(50), nullable=False)

    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(len_password), nullable=False)

    ordered_ticket = relationship('OrderedRoomTicket', backref='guest', lazy=True)
    receipt = relationship('Receipt', backref='guest', lazy=True)

    def __str__(self):
        return self.name

class Room(BaseModel):
    __tablename__ = "room"
    name = Column(String(50), nullable=False,unique=True)
    price = Column(Float, default=0.0)
    state = Column(Enum(RoomState), nullable=False, default=RoomState.AVAILABLE)
    size = Column(Integer)
    floor_chua = Column(Integer)
    description = Column(Text)
    guest_count = Column(Integer)
    image = Column(String(100), nullable=True)

    ordered_ticket = relationship('OrderedRoomTicket', backref='room', lazy=True)

class OrderedRoomTicket(BaseModel):
    __tablename__ = "ordered_room_ticket"
    check_in_date = Column(Date, nullable=False)
    check_out_date = Column(Date, nullable=False)

    guest_id = Column(Integer, ForeignKey('guest.id'), nullable=False)
    room_id = Column(Integer, ForeignKey('room.id'), nullable=False)
    occupants = relationship('OrderedRoomGuest', backref='booking', cascade='all, delete-orphan', lazy=True)
    receipt = relationship('Receipt', backref='ordered_room_ticket', uselist=False, lazy=True)

class OrderedRoomGuest(BaseModel):
    __tablename__ = "ordered_room_guest"
    booking_id = Column(Integer, ForeignKey('ordered_room_ticket.id'), nullable=False)
    name = Column(String(100), nullable=False)
    cccd = Column(String(30), nullable=False)
    nationality = Column(String(50), nullable=False)
    phone_number = Column(String(50), nullable=False)

class Receipt(BaseModel):
    __tablename__ = "receipt"
    check_in_date = Column(Date, nullable=False)
    check_out_date = Column(Date, nullable=False)

    guest_id = Column(Integer, ForeignKey('guest.id'), nullable=False)
    employee_id = Column(Integer, ForeignKey('employee.id'), nullable=False)
    ordered_room_ticket_id = Column(Integer, ForeignKey('ordered_room_ticket.id'), nullable=False, unique=True)


if __name__ == "__main__":
    from hotelapp import app
    with app.app_context():
        db.create_all()

        sample_rooms = [
            {
                "name": "Phòng 101",
                "price": 650000.0,
                "state": "AVAILABLE",
                "size": 3,
                "floor_chua": 1,
                "description": "Phòng tiêu chuẩn tầng 1, không gian gọn gàng, đầy đủ tiện nghi cơ bản.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194945/690369051.jpg"
            },
            {
                "name": "Phòng 102",
                "price": 650000.0,
                "state": "RESERVED",
                "size": 3,
                "floor_chua": 1,
                "description": "Phòng tiêu chuẩn tầng 1, phù hợp khách lưu trú ngắn ngày.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194933/651617343.jpg"
            },
            {
                "name": "Phòng 103",
                "price": 750000.0,
                "state": "FULL",
                "size": 3,
                "floor_chua": 1,
                "description": "Phòng tiêu chuẩn rộng hơn ở tầng 1, bố trí thoải mái cho 3 khách.",
                "guest_count": 0,
                "image":"https://res.cloudinary.com/k5jbeen5/image/upload/v1796194932/651610854.jpg"
            },
            {
                "name": "Phòng 201",
                "price": 950000.0,
                "state": "AVAILABLE",
                "size": 3,
                "floor_chua": 2,
                "description": "Phòng cao cấp tầng 2, thiết kế hiện đại, thoáng mát.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194945/690369051.jpg"
            },
            {
                "name": "Phòng 202",
                "price": 950000.0,
                "state": "MAINTENANCE",
                "size": 3,
                "floor_chua": 2,
                "description": "Phòng cao cấp tầng 2 đang bảo trì định kỳ.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194933/651617343.jpg"
            },
            {
                "name": "Phòng 203",
                "price": 1050000.0,
                "state": "AVAILABLE",
                "size": 3,
                "floor_chua": 2,
                "description": "Phòng cao cấp tầng 2 với không gian rộng rãi cho tối đa 4 khách.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194932/651610854.jpg"
            },
            {
                "name": "Phòng 301",
                "price": 1450000.0,
                "state": "AVAILABLE",
                "size": 3,
                "floor_chua": 3,
                "description": "Suite gia đình tầng 3, phù hợp gia đình đi cùng nhau.",
                "guest_count": 0,
                "image":"https://res.cloudinary.com/k5jbeen5/image/upload/v1796194945/690369051.jpg"
            },
            {
                "name": "Phòng 302",
                "price": 1550000.0,
                "state": "RESERVED",
                "size": 3,
                "floor_chua": 3,
                "description": "Suite gia đình tầng 3 rộng rãi, tiện nghi đầy đủ.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194933/651617343.jpg"
            },
            {
                "name": "Phòng 303",
                "price": 1650000.0,
                "state": "FULL",
                "size": 3,
                "floor_chua": 3,
                "description": "Suite gia đình cao cấp nhất tầng 3, sức chứa đến 6 khách.",
                "guest_count": 0,
                "image": "https://res.cloudinary.com/k5jbeen5/image/upload/v1796194932/651610854.jpg"
            },
        ]

        for s in sample_rooms:
            room = Room(name=s['name'], price=s['price'], state=s['state'], size=s['size']
                     , floor_chua=s['floor_chua'], description=s['description'], guest_count=0,image=s['image'])
            db.session.add(room)

        db.session.commit()
