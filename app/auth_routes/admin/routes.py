from flask import Blueprint, render_template, redirect, url_for, flash, request
from ...extensions import db
from ...models import (User, Course, Examination, ExaminationSlot, Booking)
from ...services.errors import ServiceError
from ...services.exam_status import validate_timelines
from ...utils.role_validator import role_required
from .forms import CourseForm, ExaminationForm

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

PER_PAGE = 10


def _approved_examiners():
    return (User.query.join(User.examiner_profile)
            .filter(User.role == 'examiner')
            .filter_by(is_approved=True, is_active=True).order_by(User.name).all())

## Dashboard for admin
@admin_bp.route('/dashboard')
@role_required('admin')
def dashboard():
    stats = {
        'courses': Course.query.count(),
        'examinations': Examination.query.count(),
        'examiners': User.query.filter_by(role='examiner').count(),
        'students': User.query.filter_by(role='student').count(),
        'slots': ExaminationSlot.query.count(),
        'bookings': Booking.query.filter(Booking.status != 'cancelled').count(),
        'pending_examiners': User.query.join(User.examiner_profile) .filter(User.role == 'examiner').filter_by(is_approved=False).count(),
    }
    return render_template('admin/dashboard.html', stats=stats)


# Courses page for admin(ek baar course create krne ke baad uske liye exam creation hoga)
@admin_bp.route('/courses')
@role_required('admin')
def courses():
    q = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    query = Course.query
    if q:
        like = f'%{q}%'
        query = query.filter(db.or_(Course.name.ilike(like), Course.code.ilike(like)))
    pagination = query.order_by(Course.name).paginate(page=page, per_page=PER_PAGE,error_out=False) #pagination splits large query results or lists into smaller chunks
    return render_template('admin/courses.html', pagination=pagination, q=q)

@admin_bp.route('/courses/new', methods=['GET', 'POST'])
@role_required('admin')
def course_new():
    form = CourseForm()
    if form.validate_on_submit():
        db.session.add(Course(name=form.name.data.strip(),code=form.code.data.strip().upper(),description=(form.description.data or '').strip()))
        db.session.commit()
        flash('Course created.', 'success')
        return redirect(url_for('admin.courses'))
    return render_template('admin/course_form.html', form=form, title='New course')


@admin_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def course_edit(course_id):
    course = db.get_or_404(Course, course_id)
    form = CourseForm(obj=course, course_id=course.id)
    if form.validate_on_submit():
        course.name = form.name.data.strip()
        course.code = form.code.data.strip().upper()
        course.description = (form.description.data or '').strip()
        db.session.commit()
        flash('Course updated.', 'success')
        return redirect(url_for('admin.courses'))
    return render_template('admin/course_form.html', form=form, title='Edit course')


@admin_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@role_required('admin')
def course_delete(course_id):
    course = db.get_or_404(Course, course_id)
    has_bookings = (Booking.query.join(Examination, Booking.examination_id == Examination.id).filter(Examination.course_id == course.id).first())
    if has_bookings:
        flash('This course has booking history and cannot be deleted.', 'danger')
    else:
        db.session.delete(course)
        db.session.commit()
        flash('Course deleted.', 'success')
    return redirect(url_for('admin.courses'))

# Examination management routes fr admin
def _fill_exam_form_choices(form):
    form.course_id.choices = [(c.id, f'{c.code} - {c.name}')for c in Course.query.order_by(Course.name)]
    form.examiner_ids.choices = [(u.id, u.name) for u in _approved_examiners()]


def _apply_exam_form(exam, form):
    exam.name = form.name.data.strip()
    exam.course_id = form.course_id.data
    exam.exam_date = form.exam_date.data
    exam.duration_minutes = form.duration_minutes.data
    exam.total_marks = form.total_marks.data
    exam.slot_creation_start = form.slot_creation_start.data
    exam.slot_creation_end = form.slot_creation_end.data
    exam.booking_start = form.booking_start.data
    exam.booking_end = form.booking_end.data
    exam.examiners = (User.query.filter(User.id.in_(form.examiner_ids.data)).all()if form.examiner_ids.data else [])


@admin_bp.route('/examinations')
@role_required('admin')
def examinations():
    q = request.args.get('q', '').strip()
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    query = Examination.query.join(Course)
    if q:
        like = f'%{q}%'
        conds = [Examination.name.ilike(like), Course.name.ilike(like)]
        if q.isdigit():
            conds.append(Examination.id == int(q))
        query = query.filter(db.or_(*conds))
    if status:
        query = query.filter(Examination.status == status)
    pagination = query.order_by(Examination.exam_date.desc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False)
    return render_template('admin/examinations.html', pagination=pagination, q=q,
                           status=status)


@admin_bp.route('/examinations/new', methods=['GET', 'POST'])
@role_required('admin')
def examination_new():
    form = ExaminationForm()
    _fill_exam_form_choices(form)
    if form.validate_on_submit():
        try:
            validate_timelines(form.slot_creation_start.data, form.slot_creation_end.data,form.booking_start.data, form.booking_end.data)
        except ServiceError as e:
            flash(str(e), 'danger')
        else:
            exam = Examination()
            _apply_exam_form(exam, form)
            db.session.add(exam)
            db.session.commit()
            flash('Examination created. Add rubrics next.', 'success')
            return redirect(url_for('admin.examinations'))
    return render_template('admin/examination_form.html', form=form, title='New examination')


@admin_bp.route('/examinations/<int:exam_id>/edit', methods=['GET', 'POST'])
@role_required('admin')
def examination_edit(exam_id):
    exam = db.get_or_404(Examination, exam_id)
    form = ExaminationForm(obj=exam)
    _fill_exam_form_choices(form)
    if request.method == 'GET':
        form.examiner_ids.data = [u.id for u in exam.examiners]
    if form.validate_on_submit():
        try:
            validate_timelines(form.slot_creation_start.data, form.slot_creation_end.data, form.booking_start.data, form.booking_end.data)
        except ServiceError as e:
            flash(str(e), 'danger')
        else:
            _apply_exam_form(exam, form)
            db.session.commit()
            flash('Examination updated.', 'success')
            return redirect(url_for('admin.examinations'))
    return render_template('admin/examination_form.html', form=form, title='Edit examination')


@admin_bp.route('/examinations/<int:exam_id>/delete', methods=['POST'])
@role_required('admin')
def examination_delete(exam_id):
    exam = db.get_or_404(Examination, exam_id)
    if Booking.query.filter_by(examination_id=exam.id).first():
        flash('This examination has bookings and cannot be deleted.', 'danger')
    else:
        db.session.delete(exam)
        db.session.commit()
        flash('Examination deleted.', 'success')
    return redirect(url_for('admin.examinations'))