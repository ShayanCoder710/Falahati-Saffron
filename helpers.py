import os
import secrets

from functools import wraps

from flask import current_app, flash, redirect, session, url_for

from constants import IMAGE_EXTENSIONS, STOCK_HELD_STATUSES
from extensions import db
from func import change_stock, release_coupon


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin.login'))
        return view(*args, **kwargs)
    return wrapped


def user_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.user_login'))
        return view(*args, **kwargs)
    return wrapped


def save_product_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    suffix = os.path.splitext(file_storage.filename)[1].lower()
    if suffix not in IMAGE_EXTENSIONS:
        flash('نوع فایل عکس مجاز نیست', 'danger')
        return None
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    filename = f'{secrets.token_hex(16)}{suffix}'
    file_storage.save(os.path.join(folder, filename))
    return filename


def delete_product_image(filename):
    target = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    if os.path.isfile(target):
        os.remove(target)


def cancel_order(order, message):
    if order.status in STOCK_HELD_STATUSES:
        change_stock(order, 1)
    order.status = 'cancelled'
    release_coupon(order)
    db.session.commit()
    flash(message, 'danger')
    return redirect(url_for('main.order_success', oid=order.id))
