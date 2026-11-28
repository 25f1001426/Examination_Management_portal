from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import current_user
from ...extensions import db
from ...models import Course, Examination, ExaminationSlot, Booking, Evaluation
from ...services import booking as booking_service
from ...services.errors import ServiceError
from ...services.exam_status import auto_close_expired
from ...utils.role_validator import role_required
from .forms import ProfileForm

student_bp = Blueprint('student', __name__, url_prefix='/student')

VISIBLE = ('booking_open', 'closed', 'completed')   # drafts are never shown to students
def _my_bookings():
    return Booking.query.filter(Booking.student_id == current_user.id)

#Dashboard 
@student_bp.route('/dashboard')
@role_required('student')
def dashboard():
    auto_close_expired()
    mine = _my_bookings()
    published = (Evaluation.query.join(Booking, Evaluation.booking_id == Booking.id) .filter(Booking.student_id == current_user.id, Evaluation.is_published.is_(True)).count())
    stats = {
        'upcoming': mine.filter(Booking.status == 'booked').count(),
        'completed': mine.filter(Booking.status == 'completed').count(),
        'cancelled': mine.filter(Booking.status == 'cancelled').count(),
        'results': published,
        'open_exams': Examination.query.filter_by(status='booking_open').count(),
    }
    return render_template('student/dashboard.html', stats=stats)

#Profile 
@student_bp.route('/profile', methods=['GET', 'POST'])
@role_required('student')
def profile():
    form = ProfileForm()
    if request.method == 'GET':
        form.name.data = current_user.name
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('student.profile'))
    return render_template('student/profile.html', form=form)
#Browse examinations 
@student_bp.route('/exams')
@role_required('student')
def exams():
    auto_close_expired()
    q = request.args.get('q', '').strip()
    course_id = request.args.get('course_id', type=int)
    status = request.args.get('status', '')
    query = Examination.query.join(Course).filter(Examination.status.in_(VISIBLE))
    if q:
        like = f'%{q}%'
        query = query.filter(db.or_(Examination.name.ilike(like), Course.name.ilike(like),Course.code.ilike(like)))
    if course_id:
        query = query.filter(Examination.course_id == course_id)
    if status in VISIBLE:
        query = query.filter(Examination.status == status)
    items = query.order_by(Examination.exam_date).all()
    mine = {b.examination_id: b for b in _my_bookings().filter(Booking.status != 'cancelled')}
    return render_template('student/examinations.html', exams=items, mine=mine, q=q, course_id=course_id, status=status, courses=Course.query.order_by(Course.name).all())


@student_bp.route('/exams/<int:exam_id>')
@role_required('student')
def exam_slots(exam_id):
    auto_close_expired()
    exam = db.get_or_404(Examination, exam_id)
    if exam.status not in VISIBLE:
        abort(404)
    mine = _my_bookings().filter(Booking.examination_id == exam.id, Booking.status != 'cancelled').first()
    slots = sorted(exam.slots, key=lambda s: s.start_time)
    return render_template('student/slots.html', exam=exam, slots=slots, mine=mine)
#Book and cancel 
@student_bp.route('/slots/<int:slot_id>/book', methods=['POST'])
@role_required('student')
def book(slot_id):
    slot = db.get_or_404(ExaminationSlot, slot_id)
    try:
        booking_service.book_slot(current_user, slot.id)
        flash('Slot booked successfully.', 'success')
        return redirect(url_for('student.my_bookings'))
    except ServiceError as e:
        if e.status_code in (403, 404):
            abort(e.status_code)
        flash(str(e), 'danger')
    return redirect(url_for('student.exam_slots', exam_id=slot.examination_id))

@student_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@role_required('student')
def cancel(booking_id):
    try:
        booking_service.cancel_booking(current_user, booking_id)
        flash('Booking cancelled.', 'success')
    except ServiceError as e:
        if e.status_code in (403, 404):
            abort(e.status_code)
        flash(str(e), 'danger')
    return redirect(url_for('student.my_bookings'))
#bookings
@student_bp.route('/bookings')
@role_required('student')
def my_bookings():
    items = _my_bookings().order_by(Booking.booked_at.desc()).all()
    return render_template('student/my_bookings.html', bookings=items)

@student_bp.route('/schedule')
@role_required('student')
def schedule():
    auto_close_expired()
    items = (_my_bookings().join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id) .filter(Booking.status == 'booked') .order_by(ExaminationSlot.start_time).all())
    return render_template('student/schedule.html', bookings=items)

@student_bp.route('/history')
@role_required('student')
def history():
    items = (_my_bookings().join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id) .filter(Booking.status.in_(('completed', 'cancelled'))) .order_by(ExaminationSlot.start_time.desc()).all())
    return render_template('student/history.html', bookings=items)

#Results 
@student_bp.route('/results')
@role_required('student')
def results():
    items = (Evaluation.query.join(Booking, Evaluation.booking_id == Booking.id) .filter(Booking.student_id == current_user.id, Evaluation.is_published.is_(True)) .order_by(Evaluation.evaluated_at.desc()).all())
    return render_template('student/results.html', evaluations=items)