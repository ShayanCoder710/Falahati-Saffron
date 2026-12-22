import os

from datetime import timedelta

from flask import Flask, flash, redirect, render_template, session, url_for

from blueprints import register_blueprints
from config import SECRET_KEY, SQLALCHEMY_DATABASE_URI
from constants import STATUS_ICONS, STATUS_LABELS
from extensions import csrf, db
from func import active_coupon, fa_date, fa_digits, fa_num, footer_values


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
    app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'images')
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=90)
    app.config['SESSION_REFRESH_EACH_REQUEST'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

    db.init_app(app)
    csrf.init_app(app)

    with app.app_context():
        db.create_all()

    @app.context_processor
    def inject_footer():
        return {'footer': footer_values()}

    @app.context_processor
    def inject_globals():
        cart = session.get('cart') or []
        return {
            'status_labels': STATUS_LABELS,
            'status_icons': STATUS_ICONS,
            'active_coupon': active_coupon(),
            'cart_count': sum(int(i.get('quantity') or 0) for i in cart
                              if str(i.get('quantity') or '').lstrip('-').isdigit()),
        }

    app.template_filter('fa_num')(fa_num)
    app.template_filter('fa_digits')(fa_digits)
    app.template_filter('fa_date')(fa_date)

    register_blueprints(app)

    @app.errorhandler(404)
    def not_found(error):
        return render_template('404.html'), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template('403.html'), 403

    @app.errorhandler(413)
    def too_large(error):
        flash('حجم فایل ارسالی بیش از حد مجاز است', 'danger')
        return redirect(url_for('admin.products'))

    return app


if __name__ == '__main__':
    create_app().run(
        debug=os.environ.get('FLASK_DEBUG') == '1',
        host=os.environ.get('HOST', '127.0.0.1'),
        port=int(os.environ.get('PORT', '5000')),
    )
