from sqlalchemy.testing.pickleable import User

from hotelapp import db, app
from flask_sqlalchemy import SQLAlchemy, query
from hotelapp.model import Guest, Employee,EmployeeRole,Room, RoomState
import bcrypt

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

def load_room(name = None, state = None):
    query = Room.query

    if name:
        query = query.filter(Room.name.contains(name.strip()))
    if state:
        query = query.filter_by(state=state)

    return query.all()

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

if __name__ == '__main__':
    with app.app_context():
        app.run(debug=True)

