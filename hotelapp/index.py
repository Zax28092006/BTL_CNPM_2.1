import math
from hotelapp import app, controller, login
from flask import render_template, request, redirect, session, jsonify
from flask_login import login_user, login_required, logout_user

@app.route('/')
def index():
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except (TypeError, ValueError):
        page = 1

    count = controller.count_rooms()
    page_size = app.config['PAGE_SIZE']
    pages = math.ceil(count / page_size)
    if pages and page > pages:
        page = pages
    rooms = controller.load_room(page=page)
    return render_template('index.html',
                           rooms=rooms,
                           pages=pages,
                           current_page=page)

@app.route('/admin/')
def admin():
    name = (request.args.get('name') or '').strip() or None
    state = (request.args.get('state') or '').strip() or None
    rooms = controller.load_room(name=name, state=state)

    number_room_delete = (request.args.get('number_room_delete') or '').strip() or None
    rooms_delete = controller.load_room(name=number_room_delete) if number_room_delete else []

    return render_template('admin/index.html', rooms=rooms)



@app.route('/admin/stats')
def stats_view():
    return render_template('admin/stats.html')

@app.route('/register')
def register_view():
    return render_template('register.html')
@app.route('/login')
def login_view():
    return render_template('login.html')

@app.route('/login',methods=['POST'])
def login_guest():
    username = request.form.get('username')
    password = request.form.get('password')
    mgs = ''

    guest = controller.login_guest(username, password)
    if guest:
        login_user(user=guest)
        session["user_type"] = "guest"
        return redirect('/')
    else:
        return redirect('/login')

@app.route('/admin',methods=['POST'])
def login_admin():
    username = request.form.get('username')
    password = request.form.get('password')
    rooms = controller.load_room()
    mgs = ''
    emp = controller.login_admin(username, password)
    rooms = controller.load_room()

    if emp:
        login_user(user=emp)
        session["user_type"] = "employee"
        return render_template('admin/index.html', rooms=rooms,rooms_delete=rooms)
    else:
        return redirect('/login')
@app.route('/admin/register-employee')
def register_employee_view():
    return render_template('admin/register_employee.html')
@app.route('/register',methods=['POST'])
def register_guest():
    name = request.form.get('name')
    username = request.form.get('username')
    password = request.form.get('password')
    confirm = request.form.get('confirm')
    nationality = request.form.get('nationality')
    cccd = request.form.get('cccd')
    phone_number = request.form.get('phone_number')
    mgs = ''
    if not password or not confirm or password != confirm:
        mgs = 'Mật khẩu Không Trùng Khớp'
    else:
        data = request.form.copy()
        del data['confirm']

        controller.register_guest(**data)
        return render_template('login.html')

    return render_template('register.html',mgs=mgs)

@app.route('/logout')
def logout_view():
    logout_user()
    return redirect('/')

@app.route('/admin/delete-room', methods=['POST'])
def delete_room():
    name = request.form.get('name_room_delete')
    confirm_delete = bool(request.form.get('confirm_delete'))
    if confirm_delete:
        controller.delete_room(name)
    return redirect('/admin')

@app.route('/admin/add-room',methods=['POST'])
def add_room():
    name = request.form.get('room_number')
    floor_chua = request.form.get('floor_chua')
    state = request.form.get('state')
    size = request.form.get('size')
    description = request.form.get('description')
    price = request.form.get('room_price')

    controller.add_room(name=name,state=state,size=size,description=description,price=price,floor_chua=floor_chua)
    return redirect('/admin')

@app.route('/admin/update-room', methods=['POST'])
def update_room():
    controller.update_room(
        room_id=request.form.get('room_id'),
        name=request.form.get('name', ''),
        price=request.form.get('price', 0),
        state=request.form.get('state', 'AVAILABLE'),
        size=request.form.get('size'),
        floor_chua=request.form.get('floor_chua'),
        description=request.form.get('description', ''),
    )
    return redirect('/admin/')

@app.route('/admin/room/<int:room_id>')
def get_room_for_edit(room_id):
    room = controller.get_room_by_id(room_id)
    if not room:
        return jsonify({'error': 'Không tìm thấy phòng'}), 404
    return jsonify({
        'id': room.id,
        'name': room.name,
        'price': room.price,
        'state': room.state.value if room.state else 'AVAILABLE',
        'size': room.size,
        'floor_chua': room.floor_chua,
        'description': room.description,
    })


@login.user_loader
def load_user(user_id):
    uid = int(user_id)
    user_type = session.get("user_type")

    if user_type == "employee":
        return controller.get_employee_by_id(uid)
    if user_type == "guest":
        return controller.get_guest_by_id(uid)



@app.route('/admin/register-employee', methods=['POST'])
def add_employee():
    name = request.form.get('name')
    username = request.form.get('username')
    password = request.form.get('password')
    confirm = request.form.get('confirm_password')
    role = request.form.get('role')
    mgs = ''

    if not password or not confirm or password != confirm:
        mgs = 'Mật khẩu Không Trùng Khớp'
    else:
        data = request.form.copy()
        del data['confirm_password']
        mgs = 'Thêm thành công'
        controller.register_employee(**data)
        return render_template('admin/register_employee.html',mgs=mgs)

    return render_template('admin/register_employee.html', mgs=mgs)


@app.context_processor
def common_responses():
    return {
        'rooms' : controller.load_room(),
    }

if __name__ == '__main__':
    with app.app_context():
        app.run(debug=True)
