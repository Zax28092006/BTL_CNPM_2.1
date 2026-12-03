from sqlalchemy.testing.pickleable import User

from hotelapp import db, app
from flask_sqlalchemy import SQLAlchemy, query
from hotelapp.model import Guest, Employee, EmployeeRole, Room, RoomState, OrderedRoomTicket, OrderedRoomGuest, Receipt
import bcrypt
from datetime import date

def hash_password(password):
    pw_bytes = password.encode('utf-8')
    hashed = bcrypt.hashpw(pw_bytes, bcrypt.gensalt(rounds=12))
    return hashed.decode('utf-8')


def register_guest(username, password,name, cccd,phone_number, nationality):
    password = hash_password(password)
    guest = Guest(username = username, name = name, password = str(password), cccd = cccd, phone_number = phone_number, nationality = nationality)

    db.session.add(guest)
    db.session.commit()

def register_employee(username, password, name, role):
    password = hash_password(password)
    employee = Employee(username = username, password = str(password), name = name, role = role)
    db.session.add(employee)
    db.session.commit()

def login_guest(username, password):
    guest_tmp = Guest.query.filter_by(username=username.strip()).first()
    if guest_tmp and bcrypt.checkpw(password.encode('utf-8'), guest_tmp.password.encode('utf-8')):
        return guest_tmp
    return None

def login_employee(username, password):
    employee_tmp = Employee.query.filter_by(username=username.strip()).first()
    if employee_tmp and bcrypt.checkpw(password.encode('utf-8'), employee_tmp.password.encode('utf-8')):
        return employee_tmp
    return None

def login_admin(username, password):
    employee_tmp = Employee.query.filter_by(username=username.strip()).first()
    if employee_tmp and bcrypt.checkpw(password.encode('utf-8'), employee_tmp.password.encode('utf-8')) and employee_tmp.role == EmployeeRole.ADMIN:
        return employee_tmp
    return None

def get_guest_by_id(guest_id):
    return Guest.query.get(int(guest_id))

def get_employee_by_id(employee_id):
    return Employee.query.get(int(employee_id))

def load_room(name = None, state = None, page=1):
    query = _room_query(name=name, state=state)

    page_size = app.config['PAGE_SIZE']
    page = max(int(page), 1)
    start = (page - 1) * page_size
    return query.order_by(Room.id).slice(start, start + page_size).all()

def load_all_rooms(name=None, state=None):
    return _room_query(name=name, state=state).order_by(Room.id).all()

def _room_query(name=None, state=None):
    query = Room.query

    if name:
        query = query.filter(Room.name.contains(name.strip()))
    if state:
        try:
            state = RoomState(state)
        except ValueError:
            return query.filter(db.false())
        query = query.filter(Room.state == state)

    return query

def count_rooms(name=None, state=None):
    return _room_query(name=name, state=state).count()

def add_room(name, price,size, state,floor_chua,description):
    room = Room(name = name, state = state,size=size,price=price,floor_chua=floor_chua,description=description,guest_count=0)

    db.session.add(room)
    db.session.commit()

def delete_room(name):
    room = Room.query.filter(Room.name.contains(name.strip())).first()
    if room:
        db.session.delete(room)
        db.session.commit()
        return "success"
    else:
        return "error"

def update_room(room_id, name, price, state, size, floor_chua, description):
    room = Room.query.get(int(room_id))
    if not room:
        return False
    room.name = name.strip()
    room.price = float(price)
    room.state = RoomState(state)
    room.size = int(size) if size else None
    room.floor_chua = int(floor_chua) if floor_chua else None
    room.description = description
    db.session.commit()
    return True

def get_room_by_id(room_id):
    return Room.query.get(int(room_id))

def room_available_for_dates(room_id, check_in, check_out):
    room = get_room_by_id(room_id)
    if not room or room.state in (RoomState.FULL, RoomState.MAINTENANCE):
        return False
    booking_conflict = OrderedRoomTicket.query.filter(
        OrderedRoomTicket.room_id == room_id,
        OrderedRoomTicket.check_in_date < check_out,
        OrderedRoomTicket.check_out_date > check_in,
    ).first()
    receipt_conflict = Receipt.query.join(OrderedRoomTicket).filter(
        OrderedRoomTicket.room_id == room_id,
        Receipt.check_in_date < check_out,
        Receipt.check_out_date > check_in,
    ).first()
    return not booking_conflict and not receipt_conflict

def create_room_booking(guest_id, room_id, check_in, check_out, occupants):
    ticket = OrderedRoomTicket(
        guest_id=guest_id,
        room_id=room_id,
        check_in_date=check_in,
        check_out_date=check_out,
    )
    db.session.add(ticket)
    db.session.flush()
    for occupant in occupants:
        db.session.add(OrderedRoomGuest(booking_id=ticket.id, **occupant))
    db.session.commit()
    return ticket

def load_guest_bookings(guest_id):
    return (OrderedRoomTicket.query.filter_by(guest_id=guest_id)
            .order_by(OrderedRoomTicket.id.desc()).all())

def delete_guest_booking(ticket_id, guest_id):
    ticket = OrderedRoomTicket.query.filter_by(id=ticket_id, guest_id=guest_id).first()
    if not ticket:
        return False
    db.session.delete(ticket)
    db.session.commit()
    return True

if __name__ == '__main__':
    with app.app_context():
        register_employee('admin','admin','admin',EmployeeRole.ADMIN)

