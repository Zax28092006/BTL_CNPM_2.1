import math
from datetime import date
from datetime import timedelta
from hotelapp import app, controller, login, db
from hotelapp.model import EmployeeRole, Receipt
from flask import render_template, request, redirect, session, jsonify, url_for
from flask_login import login_user, login_required, logout_user, current_user

def current_guest():
    if current_user.is_authenticated and session.get('user_type') == 'guest':
        return current_user
    return None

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

@app.route('/booking/<int:room_id>', methods=['GET', 'POST'])
@login_required
def book_room(room_id):
    room = controller.get_room_by_id(room_id)
    if not room:
        return redirect(url_for('index'))
    if not current_guest():
        return redirect(url_for('index'))

    guest = current_guest()
    error = None
    occupant_rows = [{
        'name': guest.name or '',
        'cccd': guest.cccd or '',
        'nationality': guest.nationality or '',
        'phone_number': guest.phone_number or '',
    }]
    occupant_count = 1
    if request.method == 'POST':
        try:
            check_in = date.fromisoformat(request.form.get('check_in', ''))
            check_out = date.fromisoformat(request.form.get('check_out', ''))
        except ValueError:
            check_in = check_out = None
            error = 'Vui lòng chọn ngày nhận và trả phòng hợp lệ.'

        names = request.form.getlist('occupant_name')
        cccds = request.form.getlist('occupant_cccd')
        nationalities = request.form.getlist('occupant_nationality')
        phones = request.form.getlist('occupant_phone')
        try:
            occupant_count = int(request.form.get('occupant_count', '1'))
        except ValueError:
            occupant_count = 0
        occupant_rows = [
            {'name': names[i] if i < len(names) else '',
             'cccd': cccds[i] if i < len(cccds) else '',
             'nationality': nationalities[i] if i < len(nationalities) else '',
             'phone_number': phones[i] if i < len(phones) else ''}
            for i in range(max(occupant_count, 1))
        ]

        if not error and (occupant_count < 1 or occupant_count > 3 or any(
            not all(row[field].strip() for field in ('name', 'cccd', 'nationality', 'phone_number'))
            for row in occupant_rows
        )):
            error = 'Mỗi phòng chỉ được tối đa 3 người. Vui lòng khai báo đầy đủ thông tin cho từng người.'

        if not error and (check_in < date.today() or check_out <= check_in):
            error = 'Ngày trả phòng phải sau ngày nhận và ngày nhận không được ở quá khứ.'
        if not error and not controller.room_available_for_dates(room.id, check_in, check_out):
            error = 'Phòng không khả dụng trong khoảng ngày đã chọn.'
        if not error:
            occupants = [{key: row[key].strip() for key in ('name', 'cccd', 'nationality', 'phone_number')}
                         for row in occupant_rows]
            controller.create_room_booking(guest.id, room.id, check_in, check_out, occupants)
            return redirect(url_for('client_bookings'))

    return render_template(
        'client/book_room.html', room=room, booking_error=error,
        occupant_rows=occupant_rows, occupant_count=occupant_count,
        logged_guest={
            'name': guest.name or '', 'cccd': guest.cccd or '',
            'nationality': guest.nationality or '', 'phone_number': guest.phone_number or '',
        },
        check_in=request.form.get('check_in', ''),
        check_out=request.form.get('check_out', ''),
        today=date.today().isoformat(),
        tomorrow=(date.today() + timedelta(days=1)).isoformat(),
    )

@app.route('/api/rooms/<int:room_id>/availability')
def check_room_availability(room_id):
    check_in_raw = request.args.get('check_in', '')
    check_out_raw = request.args.get('check_out', '')
    try:
        check_in = date.fromisoformat(check_in_raw)
        check_out = date.fromisoformat(check_out_raw)
    except ValueError:
        return jsonify({'available': False, 'message': 'Vui lòng chọn ngày nhận và trả phòng hợp lệ.'}), 400

    if check_in < date.today() or check_out <= check_in:
        return jsonify({'available': False, 'message': 'Ngày trả phòng phải sau ngày nhận và ngày nhận không được ở quá khứ.'}), 400

    available = controller.room_available_for_dates(room_id, check_in, check_out)
    return jsonify({
        'available': available,
        'message': 'Phòng còn trống trong khoảng ngày này.' if available else 'Phòng đã được đặt hoặc không khả dụng trong khoảng ngày này.',
    })

@app.route('/client/bookings')
@login_required
def client_bookings():
    guest = current_guest()
    if not guest:
        return redirect(url_for('index'))
    tickets = controller.load_guest_bookings(guest.id)
    bookings = []
    for ticket in tickets:
        nights = (ticket.check_out_date - ticket.check_in_date).days
        total = (ticket.room.price or 0) * nights
        bookings.append({
            'id': ticket.id,
            'code': f'DP-{ticket.id:05d}',
            'room_name': ticket.room.name,
            'check_in_display': ticket.check_in_date.strftime('%d/%m/%Y'),
            'check_out_display': ticket.check_out_date.strftime('%d/%m/%Y'),
            'nights': nights,
            'guest_count': len(ticket.occupants),
            'status': 'pending',
            'status_label': 'Chờ xác nhận',
            'payment_status': 'unpaid',
            'payment_status_label': 'Chưa thanh toán',
            'rental_status_label': 'Chưa nhận phòng',
            'total_display': f'{total:,.0f} VNĐ',
            'delete_url': url_for('delete_client_booking', ticket_id=ticket.id),
        })
    return render_template(
        'client/bookings.html', bookings=bookings,
        show_client_bottom_nav=True,
        client_bookings_url=url_for('client_bookings'),
        client_booking_url=url_for('index'),
        client_profile_url=url_for('index'),
        client_nav_urls={'bookings': url_for('client_bookings')},
    )

@app.route('/client/bookings/<int:ticket_id>/delete', methods=['POST'])
@login_required
def delete_client_booking(ticket_id):
    guest = current_guest()
    if not guest:
        return redirect(url_for('index'))
    controller.delete_guest_booking(ticket_id, guest.id)
    return redirect(url_for('client_bookings'))

@app.route('/admin/')
def admin():
    name = (request.args.get('name') or '').strip() or None
    state = (request.args.get('state') or '').strip() or None
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except (TypeError, ValueError):
        page = 1
    page_size = app.config['PAGE_SIZE']
    pages = math.ceil(controller.count_rooms(name=name, state=state) / page_size)
    if pages and page > pages:
        page = pages
    rooms = controller.load_room(name=name, state=state, page=page)
    all_rooms = controller.load_all_rooms()

    number_room_delete = (request.args.get('number_room_delete') or '').strip() or None
    return render_template(
        'admin/index.html', rooms=rooms, all_rooms=all_rooms,
        pages=pages, current_page=page, current_name=name or '', current_state=state or '',
    )



@app.route('/admin/stats')
@login_required
def stats_view():
    if session.get('user_type') != 'employee' or current_user.role != EmployeeRole.ADMIN:
        return redirect(url_for('index'))

    today = date.today()
    report_error = None
    try:
        month = int(request.args.get('month', today.month))
        year = int(request.args.get('year', today.year))
        if month < 1 or month > 12 or year < 2020 or year > 2100:
            raise ValueError
    except (TypeError, ValueError):
        month, year = today.month, today.year
        report_error = 'Tháng hoặc năm không hợp lệ. Đang hiển thị kỳ hiện tại.'

    month_start = date(year, month, 1)
    month_end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    receipts = (Receipt.query
                .filter(Receipt.check_in_date < month_end,
                        Receipt.check_out_date > month_start)
                .order_by(Receipt.check_in_date, Receipt.id)
                .all())

    totals_by_room = {}
    rented_days_by_room = {}
    rooms_by_id = {room.id: room for room in controller.load_all_rooms()}
    for room_id in rooms_by_id:
        rented_days_by_room[room_id] = 0

    for receipt in receipts:
        ticket = receipt.ordered_room_ticket
        if not ticket or not ticket.room:
            continue
        nights = (min(receipt.check_out_date, month_end) - max(receipt.check_in_date, month_start)).days
        if nights <= 0:
            continue
        room_name = ticket.room.name
        if room_name not in totals_by_room:
            totals_by_room[room_name] = {'revenue': 0, 'rentals': 0}
        totals_by_room[room_name]['revenue'] += (ticket.room.price or 0) * nights
        totals_by_room[room_name]['rentals'] += 1
        rented_days_by_room[ticket.room.id] = rented_days_by_room.get(ticket.room.id, 0) + nights

    total_revenue = sum(row['revenue'] for row in totals_by_room.values())
    total_rentals = sum(row['rentals'] for row in totals_by_room.values())

    def money_display(value):
        return f'{value:,.0f}'.replace(',', '.') + ' VNĐ'

    revenue_rows = []
    for room_name, values in sorted(totals_by_room.items()):
        revenue = values['revenue']
        revenue_rows.append({
            'room_type': room_name,
            'revenue_display': money_display(revenue),
            'rentals_count': values['rentals'],
            'ratio_display': f'{(revenue / total_revenue * 100) if total_revenue else 0:.2f}%',
        })

    days_in_month = (month_end - month_start).days
    room_usage_rows = []
    for room in sorted(rooms_by_id.values(), key=lambda item: item.name):
        rented_days = rented_days_by_room[room.id]
        if rented_days == 0:
            continue
        room_usage_rows.append({
            'room_name': room.name,
            'rented_days': rented_days,
            'ratio_display': f'{rented_days / days_in_month * 100:.2f}%',
        })

    return render_template(
        'admin/stats.html',
        is_admin_authorized=True,
        revenue_report_url=url_for('stats_view'),
        selected_month=month,
        selected_year=year,
        report_error=report_error,
        revenue_rows=revenue_rows,
        revenue_summary={
            'total_revenue_display': money_display(total_revenue),
            'total_rentals': total_rentals,
            'total_ratio_display': '100.00%' if total_revenue else '0.00%',
        },
        revenue_chart_labels=[row['room_type'] for row in revenue_rows],
        revenue_chart_values=[round(totals_by_room[row['room_type']]['revenue'], 2) for row in revenue_rows],
        room_usage_rows=room_usage_rows,
        room_usage_chart_labels=[row['room_name'] for row in room_usage_rows],
        room_usage_chart_values=[row['rented_days'] for row in room_usage_rows],
    )

@app.route('/register')
def register_view():
    return render_template('register.html')
@app.route('/login')
def login_view():
    return render_template('login.html')

login.login_view = 'login_view'

@app.route('/login',methods=['POST'])
def login_guest():
    username = request.form.get('username')
    password = request.form.get('password')
    mgs = ''

    guest = controller.login_guest(username, password)
    if guest:
        login_user(user=guest)
        session["user_type"] = "guest"
        next_url = request.form.get('next') or request.args.get('next') or '/'
        if next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)
        return redirect('/')
    else:
        return redirect('/login')

@app.route('/admin',methods=['POST'])
def login_admin():
    username = request.form.get('username')
    password = request.form.get('password')
    rooms = controller.load_all_rooms()
    mgs = ''
    emp = controller.login_admin(username, password)
    rooms = controller.load_all_rooms()

    if emp:
        login_user(user=emp)
        session["user_type"] = "employee"
        return redirect(url_for('admin'))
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
        'client_bookings_url': url_for('client_bookings') if current_guest() else None,
        'client_nav_urls': {
            'bookings': url_for('client_bookings') if current_guest() else None,
        },
    }

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        app.run(debug=True)
