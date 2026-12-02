"""Flask application factory."""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_marshmallow import Marshmallow
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
from config.config import config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
ma = Marshmallow()
mail = Mail()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000 per day", "200 per hour"],
    storage_uri="memory://"
)
cache = Cache()


def create_app(config_name='development'):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    ma.init_app(app)
    mail.init_app(app)
    
    # Configure limiter with Redis if available, otherwise use memory
    try:
        limiter.init_app(app)
        limiter.storage_uri = app.config.get('RATELIMIT_STORAGE_URL', 'memory://')
    except Exception:
        # Fallback to memory storage if Redis is not available
        limiter.storage_uri = 'memory://'
        limiter.init_app(app)
    
    # Configure cache with Redis if available, otherwise use simple cache
    cache_config = {
        'CACHE_TYPE': app.config.get('CACHE_TYPE', 'simple'),
        'CACHE_DEFAULT_TIMEOUT': app.config.get('CACHE_DEFAULT_TIMEOUT', 300)
    }
    
    if cache_config['CACHE_TYPE'] in ('redis', 'RedisCache'):
        cache_config['CACHE_REDIS_URL'] = app.config.get('CACHE_REDIS_URL')
        try:
            app.config.update(cache_config)
            cache.init_app(app)
        except Exception:
            # Fallback to simple cache if Redis is not available
            app.config['CACHE_TYPE'] = 'SimpleCache'
            cache.init_app(app)
    else:
        app.config.update(cache_config)
        cache.init_app(app)
    
    # Browsers on the ecosystem's sites (CrownFlow, Bench) may call the API
    from flask_cors import CORS
    CORS(app, origins=app.config.get('CORS_ORIGINS') or [], supports_credentials=False,
         allow_headers=['Content-Type', 'Authorization'], methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'])

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.labs import labs_bp
    from app.routes.attributes import attributes_bp
    from app.routes.health import health_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(labs_bp, url_prefix='/api/labs')
    app.register_blueprint(attributes_bp, url_prefix='/api/attributes')
    app.register_blueprint(health_bp, url_prefix='/api/health')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Resource not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'error': 'Internal server error'}, 500
    
    return app
