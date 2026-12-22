import secrets

from datetime import datetime, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy.orm import selectinload

from config import ADMIN_PASSWORD, ADMIN_USERNAME
from constants import INVALID_NUMBER, STOCK_HELD_STATUSES, VALID_STATUSES
from extensions import db
from func import (
    FOOTER_FIELDS, INVALID, about_content, change_stock, clean_text,
    consume_coupon, footer_values, normalize_coupon, optional_text,
    order_stock_available, parse_int, parse_jalali_date, parse_number,
    parse_optional_int, release_coupon, save_about_content, save_footer_values,
)
from helpers import admin_required, delete_product_image, save_product_image
from models import Coupon, Discount, Order, OrderItem, Product, User

bp = Blueprint('admin', __name__)


@bp.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = clean_text(request.form.get('username'), 80) or ''
        password = request.form.get('password', '') or ''
        if (len(password) <= 256
                and secrets.compare_digest(username.encode('utf-8'), ADMIN_USERNAME.encode('utf-8'))
                and secrets.compare_digest(password.encode('utf-8'), ADMIN_PASSWORD.encode('utf-8'))):
            session['admin_id'] = 1
            session.permanent = True
            flash('ورود موفقیت آمیز بود', 'success')
            return redirect(url_for('admin.dashboard'))
        flash('نام کاربری یا رمز عبور اشتباه است', 'danger')
    return render_template('admin/login.html')


@bp.route('/admin/logout')
def logout():
    session.pop('admin_id', None)
    session.modified = True
    flash('خروج از پنل ادمین', 'info')
    return redirect(url_for('admin.login'))


@bp.route('/admin')
@admin_required
def dashboard():
    return render_template(
        'admin/dashboard.html',
        products_count=Product.query.count(),
        orders_count=Order.query.count(),
        users_count=User.query.count(),
        pending_orders=Order.query.filter_by(status='pending').count(),
        paid_orders=Order.query.filter_by(status='paid').count(),
        recent_orders=Order.query.order_by(Order.created_at.desc()).limit(10).all(),
        low_stock_products=Product.query.filter(Product.stock < 5).all(),
    )


@bp.route('/admin/products')
@admin_required
def products():
    items = Product.query.options(selectinload(Product.discounts)).all()
    return render_template('admin/products.html', products=items)


@bp.route('/admin/products/add', methods=['GET', 'POST'])
@admin_required
def product_add():
    if request.method == 'POST':
        name = clean_text(request.form.get('name'), 200)
        price = parse_number(request.form.get('price'))
        stock = parse_int(request.form.get('stock'), 0, minimum=0, maximum=1000000)
        if not name:
            flash('نام و قیمت محصول الزامی است', 'danger')
            return render_template('admin/product_form.html', form=request.form)
        if price is None or price < 0 or price > 99999999 or stock is INVALID:
            flash(INVALID_NUMBER, 'danger')
            return render_template('admin/product_form.html', form=request.form)
        product = Product(
            code=optional_text(request.form.get('code'), 100),
            name=name,
            description=optional_text(request.form.get('description'), 5000),
            price=price,
            stock=stock,
            category=optional_text(request.form.get('category'), 100),
            image=save_product_image(request.files.get('image')),
        )
        db.session.add(product)
        db.session.commit()
        flash('محصول با موفقیت اضافه شد', 'success')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html')


@bp.route('/admin/products/edit/<int:pid>', methods=['GET', 'POST'])
@admin_required
def product_edit(pid):
    product = db.session.get(Product, pid)
    if product is None:
        abort(404)
    if request.method == 'POST':
        name = clean_text(request.form.get('name'), 200)
        price = parse_number(request.form.get('price'))
        stock = parse_int(request.form.get('stock'), 0, minimum=0, maximum=1000000)
        raw_code = request.form.get('code', '')
        raw_description = request.form.get('description', '')
        raw_category = request.form.get('category', '')
        too_long = (len(raw_code) > 100 or len(raw_description) > 5000
                    or len(raw_category) > 100)
        global_discounts = Discount.query.filter(Discount.product_id.is_(None)).all()
        if not name:
            flash('نام محصول الزامی است', 'danger')
            return render_template('admin/product_form.html', product=product, form=request.form,
                                   global_discounts=global_discounts)
        if price is None or price < 0 or price > 99999999 or stock is INVALID or too_long:
            flash(INVALID_NUMBER, 'danger')
            return render_template('admin/product_form.html', product=product, form=request.form,
                                   global_discounts=global_discounts)
        product.code = optional_text(raw_code, 100)
        product.name = name
        product.description = optional_text(raw_description, 5000)
        product.price = price
        product.stock = stock
        product.category = optional_text(raw_category, 100)
        new_image = save_product_image(request.files.get('image'))
        if new_image:
            if product.image:
                delete_product_image(product.image)
            product.image = new_image
        db.session.commit()
        flash('محصول ویرایش شد', 'success')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html', product=product,
                           global_discounts=Discount.query.filter(Discount.product_id.is_(None)).all())


@bp.route('/admin/products/delete/<int:pid>', methods=['POST'])
@admin_required
def product_delete(pid):
    product = db.session.get(Product, pid)
    if product is None:
        abort(404)
    used = OrderItem.query.filter_by(product_id=product.id).count()
    if used:
        flash(f'این محصول در {used} سفارش استفاده شده و قابل حذف نیست. موجودی آن را صفر کنید.', 'danger')
        return redirect(url_for('admin.products'))
    image = product.image
    owned = Discount.query.filter_by(product_id=product.id).delete()
    db.session.delete(product)
    db.session.commit()
    if image:
        delete_product_image(image)
    if owned:
        flash(f'محصول و {owned} تخفیف آن حذف شد', 'success')
    else:
        flash('محصول حذف شد', 'success')
    return redirect(url_for('admin.products'))


@bp.route('/admin/products/<int:pid>/discounts', methods=['POST'])
@admin_required
def discount_add(pid):
    product = db.session.get(Product, pid)
    if product is None:
        abort(404)
    min_qty = parse_int(request.form.get('min_quantity'), minimum=1, maximum=100000)
    max_qty = parse_optional_int(request.form.get('max_quantity'), minimum=1, maximum=100000)
    percent = parse_int(request.form.get('percent'), minimum=1, maximum=90)
    if percent is INVALID:
        flash('درصد تخفیف باید بین ۱ تا ۹۰ باشد', 'danger')
        return redirect(url_for('admin.product_edit', pid=pid))
    if min_qty is INVALID:
        flash('حداقل تعداد باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.product_edit', pid=pid))
    if max_qty is INVALID:
        flash('حداکثر تعداد باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.product_edit', pid=pid))
    if max_qty is not None and max_qty < min_qty:
        flash('حداکثر تعداد نمی‌تواند کمتر از حداقل باشد', 'danger')
        return redirect(url_for('admin.product_edit', pid=pid))
    db.session.add(Discount(
        product_id=product.id,
        min_quantity=min_qty,
        max_quantity=max_qty,
        percent=percent,
    ))
    db.session.commit()
    flash('تخفیف برای این محصول ثبت شد', 'success')
    return redirect(url_for('admin.product_edit', pid=pid))


@bp.route('/admin/products/<int:pid>/discounts/<int:did>/delete', methods=['POST'])
@admin_required
def discount_delete(pid, did):
    discount = db.session.get(Discount, did)
    if discount is None or discount.product_id != pid:
        abort(404)
    db.session.delete(discount)
    db.session.commit()
    flash('تخفیف حذف شد', 'success')
    return redirect(url_for('admin.product_edit', pid=pid))


@bp.route('/admin/discounts')
@admin_required
def discounts():
    global_discounts = Discount.query.filter(Discount.product_id.is_(None)).all()
    return render_template('admin/discounts.html', global_discounts=global_discounts)


@bp.route('/admin/discounts/add', methods=['POST'])
@admin_required
def global_discount_add():
    min_qty = parse_int(request.form.get('min_quantity'), minimum=1, maximum=100000)
    max_qty = parse_optional_int(request.form.get('max_quantity'), minimum=1, maximum=100000)
    max_items = parse_optional_int(request.form.get('max_items'), minimum=1, maximum=100000)
    title = optional_text(request.form.get('title'), 200)
    percent = parse_int(request.form.get('percent'), minimum=1, maximum=90)
    if percent is INVALID:
        flash('درصد تخفیف باید بین ۱ تا ۹۰ باشد', 'danger')
        return redirect(url_for('admin.discounts'))
    if min_qty is INVALID:
        flash('حداقل تعداد باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.discounts'))
    if max_qty is INVALID:
        flash('حداکثر تعداد باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.discounts'))
    if max_items is INVALID:
        flash('حداکثر تعداد کالا باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.discounts'))
    if max_qty is not None and max_qty < min_qty:
        flash('حداکثر تعداد نمی‌تواند کمتر از حداقل باشد', 'danger')
        return redirect(url_for('admin.discounts'))
    existing = Discount.query.filter(Discount.product_id.is_(None)).all()
    if existing and request.form.get('replace') != 'yes':
        old = existing[0]
        label = old.title or f'تخفیف {old.percent}٪'
        flash(
            f'یک تخفیف سراسری فعال است ({label}). اگر تایید می‌کنید، '
            f'آن حذف و این تخفیف جایگزین می‌شود.', 'warning')
        return redirect(url_for('admin.discounts'))
    for old in existing:
        db.session.delete(old)
    db.session.add(Discount(
        product_id=None,
        title=title,
        min_quantity=min_qty,
        max_quantity=max_qty,
        max_items=max_items,
        percent=percent,
    ))
    db.session.commit()
    if existing:
        flash('تخفیف سراسری قبلی حذف و تخفیف جدید اعمال شد', 'success')
    else:
        flash('تخفیف سراسری ثبت شد و روی همه محصولات اعمال می‌شود', 'success')
    return redirect(url_for('admin.discounts'))


@bp.route('/admin/discounts/<int:did>/delete', methods=['POST'])
@admin_required
def global_discount_delete(did):
    discount = db.session.get(Discount, did)
    if discount is None or discount.product_id is not None:
        abort(404)
    db.session.delete(discount)
    db.session.commit()
    flash('تخفیف سراسری حذف شد', 'success')
    return redirect(url_for('admin.discounts'))


@bp.route('/admin/coupons')
@admin_required
def coupons():
    return render_template('admin/coupons.html',
                           coupons=Coupon.query.order_by(Coupon.id.desc()).all(),
                           now=datetime.now())


@bp.route('/admin/coupons/add', methods=['POST'])
@admin_required
def coupon_add():
    code = normalize_coupon(request.form.get('code'))
    if len(code) > 50:
        flash('کد تخفیف نباید بیشتر از ۵۰ حرف باشد', 'danger')
        return redirect(url_for('admin.coupons'))
    percent = parse_int(request.form.get('percent'), minimum=1, maximum=90)
    expires = parse_jalali_date(request.form.get('expires_at'))
    max_uses = parse_int(request.form.get('max_uses'), minimum=1, maximum=1000000)
    item_limit = parse_optional_int(request.form.get('item_limit'), minimum=1, maximum=100000)
    title = optional_text(request.form.get('title'), 200)
    if not code:
        flash('کد تخفیف الزامی است', 'danger')
        return redirect(url_for('admin.coupons'))
    if Coupon.query.filter_by(code=code).first():
        flash('این کد تخفیف قبلاً ثبت شده است', 'danger')
        return redirect(url_for('admin.coupons'))
    if percent is INVALID:
        flash('درصد تخفیف باید بین ۱ تا ۹۰ باشد', 'danger')
        return redirect(url_for('admin.coupons'))
    raw_expires = (request.form.get('expires_at') or '').strip()
    if raw_expires and expires is None:
        flash('تاریخ انقضا معتبر نیست — قالب سال/ماه/روز شمسی، مثل ۱۴۰۵/۰۷/۱۲', 'danger')
        return redirect(url_for('admin.coupons'))
    if expires is not None and expires.date() < datetime.now().date():
        flash('تاریخ انقضا نمی‌تواند در گذشته باشد', 'danger')
        return redirect(url_for('admin.coupons'))
    if expires is None:
        expires = datetime.now() + timedelta(days=365 * 100)
    if max_uses is INVALID:
        flash('سقف استفاده باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.coupons'))
    if item_limit is INVALID:
        flash('تعداد کالا باید عدد مثبت باشد', 'danger')
        return redirect(url_for('admin.coupons'))
    db.session.add(Coupon(code=code, title=title, percent=percent,
                          item_limit=item_limit, expires_at=expires,
                          max_uses=max_uses))
    db.session.commit()
    scope = f' روی {item_limit} کالای اول سبد' if item_limit else ''
    flash(f'کد تخفیف {code} با {percent}٪ ثبت شد{scope}', 'success')
    return redirect(url_for('admin.coupons'))


@bp.route('/admin/coupons/<int:cid>/delete', methods=['POST'])
@admin_required
def coupon_delete(cid):
    coupon = db.session.get(Coupon, cid)
    if coupon is None:
        abort(404)
    db.session.delete(coupon)
    db.session.commit()
    flash('کد تخفیف حذف شد', 'success')
    return redirect(url_for('admin.coupons'))


@bp.route('/admin/orders')
@admin_required
def orders():
    items = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=items)


@bp.route('/admin/orders/<int:oid>')
@admin_required
def order_detail(oid):
    order = db.session.get(Order, oid)
    if order is None:
        abort(404)
    items = [{
        'name': item.product.name if item.product else f'محصول #{item.product_id}',
        'quantity': item.quantity,
        'price': item.price,
    } for item in order.items]
    return render_template('admin/order_detail.html', order=order, items=items)


@bp.route('/admin/orders/<int:oid>/status', methods=['POST'])
@admin_required
def order_status(oid):
    order = db.session.get(Order, oid)
    if order is None:
        abort(404)
    status = request.form.get('status')
    if status not in VALID_STATUSES:
        flash('وضعیت نامعتبر است', 'danger')
        return redirect(url_for('admin.orders'))
    was_holding = order.status in STOCK_HELD_STATUSES
    now_holding = status in STOCK_HELD_STATUSES
    if was_holding and not now_holding:
        change_stock(order, 1)
    elif now_holding and not was_holding:
        if not order_stock_available(order):
            flash('موجودی کافی نیست؛ وضعیت سفارش تغییر نکرد', 'danger')
            return redirect(url_for('admin.orders'))
        change_stock(order, -1)
    order.status = status
    if status == 'cancelled':
        release_coupon(order)
    elif now_holding and not order.coupon_consumed:
        consume_coupon(order)
    db.session.commit()
    flash('وضعیت سفارش تغییر شد', 'success')
    return redirect(url_for('admin.orders'))


@bp.route('/admin/users')
@admin_required
def users():
    items = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=items)


@bp.route('/admin/users/<int:uid>/delete', methods=['POST'])
@admin_required
def user_delete(uid):
    user = db.session.get(User, uid)
    if user is None:
        abort(404)
    db.session.query(Order).filter(Order.user_id == user.id).update({Order.user_id: None})
    db.session.delete(user)
    db.session.commit()
    flash('کاربر حذف شد', 'success')
    return redirect(url_for('admin.users'))


@bp.route('/admin/about', methods=['GET', 'POST'])
@admin_required
def about():
    content = about_content()
    if request.method == 'POST':
        text = clean_text(request.form.get('content'), 20000)
        if text is None:
            flash('متن درباره ما بیش از حد طولانی است', 'danger')
            return redirect(url_for('admin.about'))
        save_about_content(text)
        flash('متن درباره ما ذخیره شد', 'success')
        return redirect(url_for('admin.about'))
    return render_template('admin/about.html', content=content)


@bp.route('/admin/footer', methods=['GET', 'POST'])
@admin_required
def footer():
    if request.method == 'POST':
        values = {
            field: optional_text(request.form.get(field), 200)
            for field in FOOTER_FIELDS
        }
        if any(len(request.form.get(field, '')) > 200
               for field in FOOTER_FIELDS):
            flash('متن وارد شده بیش از حد طولانی است', 'danger')
            return redirect(url_for('admin.footer'))
        save_footer_values(**values)
        flash('اطلاعات فوتر ذخیره شد', 'success')
        return redirect(url_for('admin.footer'))
    return render_template('admin/footer.html', **footer_values())
