from blueprints.account import bp as account_bp
from blueprints.admin import bp as admin_bp
from blueprints.shop import bp as shop_bp


def register_blueprints(app):
    app.register_blueprint(shop_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(admin_bp)
