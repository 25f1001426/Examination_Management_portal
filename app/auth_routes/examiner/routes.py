from flask import Blueprint, render_template
from ...utils.role_validator import role_required
from flask import Blueprint, redirect, url_for, flash, request, abort
from flask_login import current_user
from ...extensions import db
from ...models import Examination, ExaminationSlot, Booking
from ...services import slots as slot_service
from ...services import evaluation as eval_service
from ...services.errors import ServiceError
from .forms import ProfileForm, SlotForm

examiner_bp = Blueprint('examiner', __name__, url_prefix='/examiner')


def _fail(e):
    if e.status_code in (403, 404):
        abort(e.status_code)
    flash(str(e), 'danger')


def _my_exam_or_403(exam_id):
    exam = db.get_or_404(Examination, exam_id)
    if current_user not in exam.examiners:
        abort(403)
    return exam


def _my_slot_or_403(slot_id):
    slot = db.get_or_404(ExaminationSlot, slot_id)
    if slot.examiner_id != current_user.id:
        abort(403)
    return slot

#Dashboard for examiner
@examiner_bp.route('/dashboard')
@role_required('examiner')
def dashboard():
    mine = (Booking.query .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id).filter(ExaminationSlot.examiner_id == current_user.id))
    stats = {
        'exams': len(current_user.assigned_examinations),
        'slots': ExaminationSlot.query.filter_by(examiner_id=current_user.id).count(),
        'students': mine.filter(Booking.status.in_(('booked', 'completed'))).count(),
        'evaluated': mine.filter(Booking.status == 'completed').count(),
        'pending': (mine.join(Examination, Booking.examination_id == Examination.id) .filter(Booking.status == 'booked', Examination.status == 'closed') .count()),
    }
    return render_template('examiner/dashboard.html', stats=stats)


#  Profile 
@examiner_bp.route('/profile', methods=['GET', 'POST'])
@role_required('examiner')
def profile():
    p = current_user.examiner_profile
    form = ProfileForm()
    if request.method == 'GET':
        form.name.data, form.department.data = current_user.name, p.department
        form.phone.data, form.bio.data = p.phone, p.bio
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        p.department = form.department.data.strip()
        p.phone = (form.phone.data or '').strip()
        p.bio = (form.bio.data or '').strip()
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('examiner.profile'))
    return render_template('examiner/profile.html', form=form)


#  Assigned examinations 
@examiner_bp.route('/exams')
@role_required('examiner')
def exams():
    items = sorted(current_user.assigned_examinations, key=lambda e: e.exam_date, reverse=True)
    my_counts = {e.id: sum(1 for s in e.slots if s.examiner_id == current_user.id) for e in items}
    return render_template('examiner/my_examinations.html', exams=items, my_counts=my_counts)


@examiner_bp.route('/exams/<int:exam_id>', methods=['GET', 'POST'])
@role_required('examiner')
def exam_detail(exam_id):
    exam = _my_exam_or_403(exam_id)
    form = SlotForm()
    if form.validate_on_submit():
        try:
            slot_service.create_slot(current_user, exam.id, form.start_time.data,form.end_time.data, form.capacity.data)
            flash('Slot created.', 'success')
            return redirect(url_for('examiner.exam_detail', exam_id=exam.id))
        except ServiceError as e:
            _fail(e)
    my_slots = sorted((s for s in exam.slots if s.examiner_id == current_user.id),
                      key=lambda s: s.start_time)
    return render_template('examiner/examination.html', exam=exam, form=form, slots=my_slots)


@examiner_bp.route('/exams/<int:exam_id>/publish', methods=['POST'])
@role_required('examiner')
def publish(exam_id):
    exam = _my_exam_or_403(exam_id)
    try:
        n = eval_service.publish_results(current_user, exam.id)
        flash(f'{n} result(s) published.' if n else 'Nothing new to publish.', 'success')
    except ServiceError as e:
        _fail(e)
    return redirect(url_for('examiner.exam_detail', exam_id=exam.id))


#  Slots 
@examiner_bp.route('/slots/<int:slot_id>/edit', methods=['GET', 'POST'])
@role_required('examiner')
def slot_edit(slot_id):
    slot = _my_slot_or_403(slot_id)
    try:
        slot_service.edit_slot(current_user, slot.id)
    except ServiceError as e:
        _fail(e)
        return redirect(url_for('examiner.exam_detail', exam_id=slot.examination_id))
    form = SlotForm(obj=slot)
    if form.validate_on_submit():
        try:
            slot_service.update_slot(current_user, slot.id, form.start_time.data, form.end_time.data, form.capacity.data)
            flash('Slot updated.', 'success')
            return redirect(url_for('examiner.exam_detail', exam_id=slot.examination_id))
        except ServiceError as e:
            _fail(e)
    return render_template('examiner/slot_form.html', form=form, slot=slot)


@examiner_bp.route('/slots/<int:slot_id>/delete', methods=['POST'])
@role_required('examiner')
def slot_delete(slot_id):
    slot = _my_slot_or_403(slot_id)
    exam_id = slot.examination_id
    try:
        slot_service.delete_slot(current_user, slot.id)
        flash('Slot deleted.', 'success')
    except ServiceError as e:
        _fail(e)
    return redirect(url_for('examiner.exam_detail', exam_id=exam_id))


@examiner_bp.route('/slots/<int:slot_id>')
@role_required('examiner')
def slot_students(slot_id):
    slot = _my_slot_or_403(slot_id)
    bookings = sorted(slot.bookings, key=lambda b: b.student.name.lower())
    return render_template('examiner/booked_students.html', slot=slot, bookings=bookings)


#  Evaluation 
@examiner_bp.route('/bookings/<int:booking_id>/evaluate', methods=['GET', 'POST'])
@role_required('examiner')
def evaluate(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    if booking.slot.examiner_id != current_user.id:
        abort(403)
    exam = booking.examination
    if request.method == 'POST':
        scores = {r.id: request.form.get(f'score_{r.id}', '') for r in exam.rubrics}
        try:
            eval_service.evaluate_booking(current_user, booking.id, scores,  request.form.get('remarks', ''))
            flash('Evaluation saved.', 'success')
            return redirect(url_for('examiner.slot_students', slot_id=booking.slot_id))
        except ServiceError as e:
            _fail(e)
    ev = booking.evaluation
    existing = {s.rubric_id: s.marks for s in ev.scores} if ev else {}
    return render_template('examiner/evaluate.html', booking=booking, exam=exam,existing=existing, remarks=ev.remarks if ev else '')

@examiner_bp.route('/history')
@role_required('examiner')
def history():
    items = (Booking.query
             .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
             .filter(ExaminationSlot.examiner_id == current_user.id,
                     Booking.status == 'completed')
             .order_by(ExaminationSlot.start_time.desc()).all())
    return render_template('examiner/history.html', bookings=items)

# examiner_bp = Blueprint('examiner', __name__, url_prefix='/examiner')


# @examiner_bp.route('/dashboard')
# @role_required('examiner')
# def dashboard():
#     return render_template('examiner/dashboard.html')