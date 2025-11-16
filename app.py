# app.py
from flask import Flask, render_template, request, redirect, url_for, flash, Response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Booking
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from io import BytesIO
from models import Booking
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
from io import BytesIO
from datetime import datetime
from flask import Response
from datetime import date

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///jgraphics.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_admin():
    if not User.query.first():
        admin = User(username='admin', email='admin@jgraphics.com')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

# Public Routes
@app.route('/')
def index():
    today = date.today().strftime("%Y-%m-%d")
    return render_template('booking.html', today = today)

@app.route('/book', methods=['POST'])
def book():
    booking = Booking(
        customer_name=request.form['customer_name'],
        email=request.form['email'],
        phone=request.form['phone'],
        booking_date=datetime.strptime(request.form['booking_date'], '%Y-%m-%d').date(),
        booking_time=request.form.get('booking_time', '09:00'),
        package=request.form['package'],
        special_requests=request.form.get('special_requests', '')
    )
    db.session.add(booking)
    db.session.commit()
    return redirect(url_for('confirmation'))

@app.route('/confirmation')
def confirmation():
    return render_template('confirmation.html')

# Admin Routes
@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    stats = {
        'total': Booking.query.count(),
        'new': Booking.query.filter_by(status='new').count(),
        'today': Booking.query.filter(Booking.booking_date == datetime.today().date()).count(),
        'upcoming': Booking.query.filter(Booking.booking_date >= datetime.today().date()).count()
    }
    recent = Booking.query.order_by(Booking.created_at.desc()).limit(5).all()
    return render_template('dashboard.html', stats=stats, recent=recent)

@app.route('/admin/bookings')
@login_required
def admin_bookings():
    status = request.args.get('status')
    date = request.args.get('date')
    
    query = Booking.query
    if status:
        query = query.filter_by(status=status)
    if date:
        query = query.filter(Booking.booking_date == datetime.strptime(date, '%Y-%m-%d').date())
    
    bookings = query.order_by(Booking.booking_date.desc()).all()
    return render_template('bookings.html', bookings=bookings)

@app.route('/admin/bookings/<int:booking_id>/status', methods=['POST'])
@login_required
def update_status(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = request.form['status']
    db.session.commit()
    flash('Status updated!', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/admin/bookings/<int:booking_id>', methods=['POST'])
@login_required
def update_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.customer_name = request.form['customer_name']
    booking.email = request.form['email']
    booking.phone = request.form['phone']
    booking.booking_date = datetime.strptime(request.form['booking_date'], '%Y-%m-%d').date()
    booking.booking_time = request.form['booking_time']
    booking.package = request.form['package']
    booking.status = request.form['status']
    booking.photo_link = request.form.get('photo_link', '')
    booking.admin_notes = request.form.get('admin_notes', '')
    booking.special_requests = request.form.get('special_requests', '')
    db.session.commit()
    flash('Booking updated!', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/admin/bookings/add', methods=['POST'])
@login_required
def add_booking():
    booking = Booking(
        customer_name=request.form['customer_name'],
        email=request.form['email'],
        phone=request.form['phone'],
        booking_date=datetime.strptime(request.form['booking_date'], '%Y-%m-%d').date(),
        booking_time=request.form.get('booking_time', '09:00'),
        package=request.form['package'],
        special_requests=request.form.get('special_requests', '')
    )
    db.session.add(booking)
    db.session.commit()
    flash('Booking added!', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/admin/password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        if current_user.check_password(request.form['current_password']):
            current_user.set_password(request.form['new_password'])
            db.session.commit()
            flash('Password updated successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('Current password is incorrect', 'danger')
    return render_template('password.html')

# @app.route('/admin/reports')
# @login_required
# def admin_reports():
#     from sqlalchemy import func
#     status_counts = db.session.query(Booking.status, func.count(Booking.id)).group_by(Booking.status).all()
#     return render_template('reports.html', status_counts=dict(status_counts))

@app.route('/admin/reports/pdf')
@login_required
# def download_pdf():
#     buffer = BytesIO()
#     p = canvas.Canvas(buffer, pagesize=letter)
    
#     width, height = letter
    
#     # Header
#     p.setFont("Helvetica-Bold", 16)
#     p.drawString(100, height - 100, "JGraphics - Bookings Report")
#     p.setFont("Helvetica", 12)
#     p.drawString(100, height - 120, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
#     # Bookings Table
#     bookings = Booking.query.all()
#     y = height - 160
    
#     p.setFont("Helvetica-Bold", 10)
#     p.drawString(50, y, "Name")
#     p.drawString(150, y, "Email")
#     p.drawString(300, y, "Date")
#     p.drawString(400, y, "Status")
#     y -= 20
    
#     p.setFont("Helvetica", 9)
#     for booking in bookings:
#         if y < 100:
#             p.showPage()
#             y = height - 100
#         p.drawString(50, y, booking.customer_name[:20])
#         p.drawString(150, y, booking.email[:25])
#         p.drawString(300, y, str(booking.booking_date))
#         p.drawString(400, y, booking.status)
#         y -= 15
    
#     p.save()
#     buffer.seek(0)
#     return Response(buffer, mimetype='application/pdf', 
#                    headers={'Content-Disposition': 'attachment;filename=jgraphics-report.pdf'})
def download_pdf():
    buffer = BytesIO()

    # Document setup
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=40,
        rightMargin=40,
        topMargin=60,
        bottomMargin=40
    )

    elements = []
    styles = getSampleStyleSheet()

    # --- HEADER BAR ---
    header_table = Table(
        [["JGraphics Bookings Report"]],
        colWidths=[500]
    )
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#1E1E2F")),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 18),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
        ('TOPPADDING', (0, 0), (-1, -1), 14),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 20))

    # --- DATE SECTION BOX ---
    date_box = Table(
        [[f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}"]],
        colWidths=[500]
    )
    date_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F2F4F7")),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor("#333333")),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD"))
    ]))
    elements.append(date_box)
    elements.append(Spacer(1, 25))

    # --- TABLE DATA ---
    bookings = Booking.query.all()

    data = [["Name", "Email", "Date", "Status"]]

    for b in bookings:
        data.append([
            b.customer_name,
            b.email,
            str(b.booking_date),
            b.status.upper()
        ])

    # --- TABLE DESIGN ---
    table = Table(
        data,
        colWidths=[1.7*inch, 2.2*inch, 1.2*inch, 1.0*inch]
    )

    table_style = TableStyle([
        # Header
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4A4E69")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 10),

        # Body
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('LEFTPADDING', (0, 1), (-1, -1), 6),
        ('RIGHTPADDING', (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ('TOPPADDING', (0, 1), (-1, -1), 6),

        # Grid / Border
        ('BOX', (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor("#CCCCCC")),
    ])

    # Alternating row colors
    for i in range(1, len(data)):
        bg = colors.HexColor("#FFFFFF") if i % 2 else colors.HexColor("#F7F7F9")
        table_style.add('BACKGROUND', (0, i), (-1, i), bg)

    table.setStyle(table_style)
    elements.append(table)

    # Build
    doc.build(elements)

    buffer.seek(0)
    return Response(
        buffer,
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment;filename=jgraphics-report.pdf"},
    )

@app.route('/admin/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin/reports')
@login_required
def admin_reports():
    from sqlalchemy import func
    status_counts = db.session.query(Booking.status, func.count(Booking.id)).group_by(Booking.status).all()
    bookings = Booking.query.order_by(Booking.created_at.desc()).limit(10).all()
    return render_template('reports.html', status_counts=dict(status_counts), bookings=bookings)

import click

@app.cli.command("create-admin")
@click.argument("username")
@click.argument("email")
@click.argument("password")
def create_admin(username, email, password):
    """Create a new admin user"""
    if User.query.filter_by(username=username).first():
        print("Error: Username already exists")
        return
    
    if User.query.filter_by(email=email).first():
        print("Error: Email already exists")
        return
    
    new_admin = User(username=username, email=email)
    new_admin.set_password(password)
    
    db.session.add(new_admin)
    db.session.commit()
    print(f"Admin user '{username}' created successfully!")


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin()
    app.run(debug=True)