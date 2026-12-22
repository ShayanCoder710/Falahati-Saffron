from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func

from extensions import db
from func import (
    clean_text, data_html, hash_password, is_valid_phone, is_valid_username,
    verify_password,
)
from constants import USERNAME_TAKEN
from helpers import user_required
from models import User

bp = Blueprint('auth', __name__)


@bp.route('/api/username-available', methods=['GET'])
def username_available():
    username = (request.args.get('username') or '').strip()[:80]
    try:
        ignore_id = int(request.args.get('ignore_id') or 0)
    except ValueError:
        ignore_id = 0
    available = False
    if is_valid_username(username):
        query = User.query.filter(func.lower(User.username) == username.lower())
        if ignore_id:
            query = query.filter(User.id != ignore_id)
        available = query.first() is None
    return data_html(available=available, checked=username)


@bp.route('/register', methods=['GET', 'POST'])
def user_register():
    if request.method != 'POST':
        return render_template('user_register.html', form={})
    username = clean_text(request.form.get('username'), 80)
    password = request.form.get('password', '')
    full_name = clean_text(request.form.get('full_name'), 200)
    phone = clean_text(request.form.get('phone'), 20)
    address = clean_text(request.form.get('address'), 2000)
    if not username or not password:
        flash('نام کاربری و رمز عبور الزامی است', 'danger')
    elif len(password) > 256:
        flash('رمز عبور خیلی بلند است', 'danger')
    elif len(password) < 6:
        flash('رمز عبور باید حداقل ۶ حرف باشد', 'danger')
    elif username is None or full_name is None or phone is None or address is None:
        flash('اطلاعات وارد شده بیش از حد طولانی است', 'danger')
    elif not is_valid_username(username):
        flash('نام کاربری باید بین ۳ تا ۸۰ حرف و بدون فاصله باشد', 'danger')
    elif not is_valid_phone(phone):
        flash('شماره موبایل معتبر نیست', 'danger')
    elif password != request.form.get('password_confirm', ''):
        flash('رمز عبور و تکرار آن مطابقت ندارد', 'danger')
    elif User.query.filter(func.lower(User.username) == username.lower()).first():
        flash(USERNAME_TAKEN, 'danger')
    else:
        user = User(username=username, full_name=full_name, phone=phone, address=address)
        user.password_hash = hash_password(password)
        db.session.add(user)
        db.session.commit()
        session['user_id'] = user.id
        session.modified = True
        flash('ثبت‌نام با موفقیت انجام شد', 'success')
        return redirect(url_for('main.home'))
    return render_template('user_register.html', form=request.form)


@bp.route('/login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        user = User.query.filter(func.lower(User.username) == username.lower()).first() if username else None
        if user and verify_password(user.password_hash, request.form.get('password', '')):
            session['user_id'] = user.id
            session.permanent = True
            flash('ورود موفقیت آمیز بود', 'success')
            return redirect(url_for('auth.profile'))
        flash('نام کاربری یا رمز عبور اشتباه است', 'danger')
    return render_template('user_login.html', form=request.form if request.method == 'POST' else {})


@bp.route('/logout')
def user_logout():
    session.pop('user_id', None)
    session.modified = True
    flash('از حساب خود خارج شدید', 'info')
    return redirect(url_for('main.home'))


@bp.route('/profile', methods=['GET', 'POST'])
@user_required
def profile():
    user = db.session.get(User, session['user_id'])
    if user is None:
        session.pop('user_id', None)
        return redirect(url_for('auth.user_login'))
    orders = user.orders
    context = {
        'user': user,
        'active_orders': len([o for o in orders if o.status != 'cancelled']),
        'pending_orders': len([o for o in orders if o.status == 'pending']),
    }
    if request.method != 'POST':
        return render_template('profile.html', **context)
    new_username = clean_text(request.form.get('username'), 80)
    full_name = clean_text(request.form.get('full_name'), 200)
    phone = clean_text(request.form.get('phone'), 20)
    address = clean_text(request.form.get('address'), 2000)
    if not new_username:
        flash('نام کاربری نمی‌تواند خالی باشد', 'danger')
        return render_template('profile.html', **context)
    if not is_valid_username(new_username):
        flash('نام کاربری باید بین ۳ تا ۸۰ حرف و بدون فاصله باشد', 'danger')
        return render_template('profile.html', **context)
    if not is_valid_phone(phone):
        flash('شماره موبایل معتبر نیست', 'danger')
        return render_template('profile.html', **context)
    if full_name is None or address is None:
        flash('اطلاعات وارد شده بیش از حد طولانی است', 'danger')
        return render_template('profile.html', **context)
    taken = User.query.filter(
        func.lower(User.username) == new_username.lower(),
        User.id != user.id,
    ).first()
    if taken:
        flash('این نام کاربری توسط کاربر دیگری در استفاده است', 'danger')
        return render_template('profile.html', **context)
    user.username = new_username
    user.full_name = full_name
    user.phone = phone
    user.address = address
    db.session.commit()
    flash('اطلاعات حساب به‌روز شد', 'success')
    return redirect(url_for('auth.profile'))
