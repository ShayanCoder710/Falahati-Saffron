import secrets

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from extensions import db
from func import (
    INVALID, about_content, active_coupon, change_stock, clean_text,
    clear_coupon, consume_coupon, coupon_blocked, data_html, escape_html,
    find_coupon, get_cart, get_cart_details, get_user_orders, is_valid_phone,
    order_stock_available, parse_int, safe_redirect_target, search_products,
    set_coupon, unit_price_for,
)
from helpers import cancel_order, user_required
from models import Discount, Order, OrderItem, Product, User

bp = Blueprint('main', __name__)


@bp.route('/')
def home():
    keyword = (request.args.get('q') or '').strip()[:100]
    return render_template('home.html', products=search_products(keyword), q=keyword)


@bp.route('/api/products', methods=['GET'])
def products_api():
    keyword = (request.args.get('q') or '').strip()[:100]
    products = search_products(keyword)
    grid = render_template('_product_grid.html', products=products, q=keyword)
    return f'<div data-count="{len(products)}" data-html="{escape_html(grid)}"></div>'


@bp.route('/about')
def about():
    return render_template('about.html', content=about_content())


@bp.route('/product/<int:pid>')
def product_detail(pid):
    product = db.session.get(Product, pid)
    if product is None:
        abort(404)
    global_discounts = Discount.query.filter(Discount.product_id.is_(None)).all()
    return render_template('product_detail.html', product=product, global_discounts=global_discounts)


@bp.route('/cart', methods=['GET', 'POST'])
def cart():
    if request.method == 'POST':
        return add_to_cart()
    details, total = get_cart_details()
    orders = []
    if session.get('user_id'):
        orders = get_user_orders(session['user_id'])
    return render_template(
        'cart.html',
        items=details,
        total=total,
        my_orders=orders,
        my_orders_total=sum(float(o['total']) for o in orders if o['status'] != 'cancelled'),
        my_orders_active=len([o for o in orders if o['status'] != 'cancelled']),
    )


def add_to_cart():
    product_id = parse_int(request.form.get('product_id'))
    quantity = parse_int(request.form.get('quantity'), 1, minimum=1, maximum=100000)
    product = db.session.get(Product, product_id) if product_id is not INVALID else None
    if not product:
        flash('محصول یافت نشد', 'danger')
        return redirect(url_for('main.home'))
    if quantity is INVALID:
        flash('تعداد وارد شده معتبر نیست', 'danger')
        return redirect(url_for('main.cart'))
    items = get_cart()
    in_cart = next((i['quantity'] for i in items if str(i['product_id']) == str(product_id)), 0)
    stock = product.stock or 0
    if in_cart + quantity > stock:
        flash(f'موجودی این محصول تنها {stock} عدد است — می‌توانید حداکثر {max(stock - in_cart, 0)} عدد دیگر اضافه کنید', 'danger')
        return redirect(url_for('main.cart'))
    if in_cart:
        for item in items:
            if str(item['product_id']) == str(product_id):
                item['quantity'] += quantity
                break
    else:
        items.append({'product_id': product_id, 'quantity': quantity})
    session['cart'] = items
    session.modified = True
    flash('محصول به سبد اضافه شد', 'success')
    return redirect(url_for('main.cart'))


@bp.route('/cart/update/<int:pid>', methods=['POST'])
def cart_update(pid):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    items = get_cart()
    match = next((i for i in items if str(i['product_id']) == str(pid)), None)
    product = db.session.get(Product, pid)
    stock = (product.stock or 0) if product else 0
    requested = parse_int(request.form.get('quantity'), 1, minimum=0, maximum=100000)
    if requested is INVALID:
        requested = 1
    removed = False
    if match is None and requested > 0:
        if stock > 0:
            items.append({'product_id': pid, 'quantity': min(requested, stock)})
            session['cart'] = items
            session.modified = True
    elif match is not None:
        if stock <= 0:
            items.remove(match)
            session['cart'] = items
            session.modified = True
            removed = True
            if not is_ajax:
                flash('این محصول دیگر موجود نیست؛ از سبد حذف شد', 'danger')
        elif requested == 0:
            items.remove(match)
            removed = True
            session['cart'] = items
            session.modified = True
            if not items:
                clear_coupon()
            if not is_ajax:
                flash('محصول از سبد خرید حذف شد', 'info')
        else:
            quantity = min(requested, stock)
            if not is_ajax and requested > stock:
                flash(f'موجودی این محصول {stock} عدد است؛ تعداد به حداکثر اصلاح شد', 'danger')
            match['quantity'] = max(1, quantity)
            session['cart'] = items
            session.modified = True
    if is_ajax:
        details, total = get_cart_details()
        current = None if removed or not stock else max(1, min(requested, stock))
        coupon = active_coupon()
        if product and current:
            unit_price, percent = unit_price_for(product, current, coupon.percent if coupon else 0)
        else:
            unit_price, percent = 0, 0
        return data_html(
            ok=True, removed=removed, total=total, quantity=current,
            count=sum(i['quantity'] for i in details),
            unit_price=unit_price,
            percent=percent,
        )
    return redirect(url_for('main.cart'))


@bp.route('/cart/remove/<int:pid>', methods=['POST'])
def cart_remove(pid):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    session['cart'] = [i for i in get_cart() if str(i['product_id']) != str(pid)]
    session.modified = True
    if not session['cart']:
        clear_coupon()
    if is_ajax:
        details, total = get_cart_details()
        return data_html(ok=True, total=total, count=sum(i['quantity'] for i in details))
    return redirect(url_for('main.cart'))


@bp.route('/coupon/apply', methods=['POST'])
def coupon_apply():
    coupon, blocked = set_coupon(request.form.get('code'))
    if blocked:
        flash(blocked, 'danger')
    else:
        flash(f'کد تخفیف {coupon.percent}٪ اعمال شد', 'success')
    return redirect(safe_redirect_target(
        request.form.get('next'), url_for('main.cart')))


@bp.route('/coupon/remove', methods=['POST'])
def coupon_remove():
    clear_coupon()
    flash('کد تخفیف حذف شد', 'info')
    return redirect(safe_redirect_target(
        request.form.get('next'), url_for('main.cart')))


@bp.route('/checkout', methods=['GET', 'POST'])
@user_required
def checkout():
    if not get_cart():
        flash('سبد خرید خالی است', 'danger')
        return redirect(url_for('main.cart'))
    details, total = get_cart_details()
    if not details:
        clear_coupon()
        session.pop('cart', None)
        session.modified = True
        flash('سبد خرید شما خالی است', 'danger')
        return redirect(url_for('main.cart'))
    user = db.session.get(User, session['user_id'])
    if user is None:
        session.pop('user_id', None)
        return redirect(url_for('auth.user_login'))
    coupon = active_coupon()
    if request.method != 'POST':
        return render_template('checkout.html', items=details, total=total, user=user)
    name = clean_text(request.form.get('name'), 200)
    phone = clean_text(request.form.get('phone'), 20)
    address = clean_text(request.form.get('address'), 2000)
    if not all([name, phone, address]):
        flash('لطفا تمام فیلدها را پر کنید', 'danger')
    elif name is None or phone is None or address is None:
        flash('اطلاعات وارد شده بیش از حد طولانی است', 'danger')
    elif len(name) < 3 or len(address) < 5:
        flash('نام و آدرس را کامل وارد کنید', 'danger')
    elif not is_valid_phone(phone):
        flash('شماره تماس معتبر نیست (مثال: 09123456789)', 'danger')
    elif any((item['product'].stock or 0) < item['quantity'] for item in details):
        flash('موجودی برخی محصولات کافی نیست، تعداد را در سبد خرید کاهش دهید', 'danger')
        return redirect(url_for('main.cart'))
    else:
        order = Order(
            user_id=session['user_id'],
            customer_name=name,
            customer_phone=phone,
            customer_address=address,
            total_price=round(total, 2),
            status='pending',
            payment_ref=secrets.token_hex(16),
            coupon_code=coupon.code if coupon else None,
        )
        db.session.add(order)
        db.session.flush()
        for item in details:
            db.session.add(OrderItem(
                order_id=order.id,
                product_id=item['product'].id,
                quantity=item['quantity'],
                price=item['unit_price'],
            ))
        db.session.commit()
        session.pop('cart', None)
        return redirect(url_for('main.payment_gateway', oid=order.id))
    return render_template('checkout.html', items=details, total=total, user=user)


@bp.route('/payment/<int:oid>')
@user_required
def payment_gateway(oid):
    order = db.session.get(Order, oid)
    if order is None:
        abort(404)
    if order.user_id != session['user_id']:
        flash('شما مجوز پرداخت این سفارش را ندارید', 'danger')
        return redirect(url_for('auth.profile'))
    if order.status == 'cancelled':
        flash('این سفارش لغو شده است', 'danger')
        return redirect(url_for('main.order_success', oid=order.id))
    if order.status != 'pending':
        return redirect(url_for('main.order_success', oid=order.id))
    if not order_stock_available(order):
        return cancel_order(order, 'موجودی برخی اقلام کافی نیست و سفارش لغو شد؛ دوباره خریداری کنید')
    return render_template('payment.html', order=order)


@bp.route('/payment/verify', methods=['POST'])
@user_required
def payment_verify():
    reference = (request.form.get('payment_ref') or '').strip()
    if not reference:
        abort(404)
    order = Order.query.filter_by(payment_ref=reference).first()
    if order is None:
        abort(404)
    if order.user_id != session['user_id']:
        flash('شما مجوز پرداخت این سفارش را ندارید', 'danger')
        return redirect(url_for('auth.profile'))
    if order.status != 'pending':
        flash('این سفارش هنوز قابل پرداخت نیست', 'danger')
        return redirect(url_for('main.order_success', oid=order.id))
    if order.coupon_code and not order.coupon_consumed:
        spent = coupon_blocked(find_coupon(order.coupon_code))
        if spent:
            return cancel_order(order, f'{spent} — سفارش لغو شد')
    result = request.form.get('result')
    if result == 'fail':
        return cancel_order(order, 'پرداخت ناموفق بود و سفارش لغو شد')
    if result != 'success':
        flash('نتیجه پرداخت نامعتبر است', 'danger')
        return redirect(url_for('main.payment_gateway', oid=order.id))
    if not order_stock_available(order):
        return cancel_order(order, 'موجودی برخی اقلام کافی نیست و سفارش لغو شد')
    order.status = 'paid'
    consume_coupon(order)
    change_stock(order, -1)
    db.session.commit()
    clear_coupon()
    flash('پرداخت با موفقیت انجام شد', 'success')
    return redirect(url_for('main.order_success', oid=order.id))


@bp.route('/order/<int:oid>')
@user_required
def order_success(oid):
    order = db.session.get(Order, oid)
    if order is None:
        abort(404)
    if order.user_id != session['user_id']:
        flash('شما مجوز مشاهده این سفارش را ندارید', 'danger')
        return redirect(url_for('auth.profile'))
    items = [{
        'name': item.product.name if item.product else f'محصول #{item.product_id}',
        'quantity': item.quantity,
        'price': item.price,
    } for item in order.items]
    return render_template(
        'order_success.html',
        order=order,
        items=items,
        pending=order.status == 'pending',
        failed=order.status == 'cancelled',
    )


@bp.route('/order/<int:oid>/pay')
@user_required
def order_pay(oid):
    order = db.session.get(Order, oid)
    if order is None:
        abort(404)
    if order.user_id != session['user_id'] or order.status != 'pending':
        flash('این سفارش قابل پرداخت نیست', 'danger')
        return redirect(url_for('main.order_success', oid=order.id))
    return redirect(url_for('main.payment_gateway', oid=order.id))
