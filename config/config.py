"""Configuration settings for different environments."""
import os
from datetime import timedelta


def database_url(default=None):
    """DATABASE_URL as SQLAlchemy wants it: Neon / Vercel give postgres://, SQLAlchemy needs postgresql://."""
    url = os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL') or default
    if url and url.startswith('postgres://'):
        url = 'postgresql://' + url[len('postgres://'):]
    return url


# Redis is optional: without REDIS_URL the cache and the rate limits live in memory
_REDIS = os.getenv('REDIS_URL') or os.getenv('KV_URL')


class Config:
    """Base configuration."""
    
    # Secret key for signing tokens
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Database
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # CORS
    CORS_HEADERS = 'Content-Type'
    
    # Mail configuration
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USE_SSL = os.getenv('MAIL_USE_SSL', 'false').lower() == 'true'
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', 'noreply@ums.com')
    
    # Security settings
    MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', 5))
    ACCOUNT_LOCKOUT_DURATION = int(os.getenv('ACCOUNT_LOCKOUT_DURATION', 30))  # minutes
    PASSWORD_RESET_TOKEN_EXPIRY = int(os.getenv('PASSWORD_RESET_TOKEN_EXPIRY', 24))  # hours
    EMAIL_VERIFICATION_TOKEN_EXPIRY = int(os.getenv('EMAIL_VERIFICATION_TOKEN_EXPIRY', 48))  # hours
    
    # Password policy (HIPAA compliance)
    PASSWORD_MIN_LENGTH = int(os.getenv('PASSWORD_MIN_LENGTH', 8))
    PASSWORD_EXPIRY_DAYS = int(os.getenv('PASSWORD_EXPIRY_DAYS', 90))  # HIPAA requires 90 days
    PASSWORD_HISTORY_COUNT = int(os.getenv('PASSWORD_HISTORY_COUNT', 5))  # Remember last 5 passwords
    PASSWORD_COMPLEXITY_REQUIRED = os.getenv('PASSWORD_COMPLEXITY_REQUIRED', 'true').lower() == 'true'
    
    # Redis and Caching
    REDIS_URL = _REDIS
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'RedisCache' if _REDIS else 'SimpleCache')
    CACHE_REDIS_URL = _REDIS
    CACHE_DEFAULT_TIMEOUT = int(os.getenv('CACHE_DEFAULT_TIMEOUT', 300))  # 5 minutes
    
    # Rate Limiting
    RATELIMIT_STORAGE_URI = _REDIS or 'memory://'
    RATELIMIT_STORAGE_URL = RATELIMIT_STORAGE_URI

    # Browsers allowed to call the API (comma separated); the ecosystem's own sites by default
    CORS_ORIGINS = [o.strip() for o in os.getenv('CORS_ORIGINS', 'https://crownflow.app,https://bench.linkstechnologies.io').split(',') if o.strip()]
    RATELIMIT_STRATEGY = 'fixed-window'
    RATELIMIT_HEADERS_ENABLED = True


class DevelopmentConfig(Config):
    """Development configuration."""
    
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = database_url('sqlite:///ums_dev.db')
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """Production configuration."""
    
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = database_url()
    # serverless: short-lived connections that are checked before use (Neon closes idle ones)
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True, 'pool_recycle': 280, 'pool_size': 1, 'max_overflow': 2}
    
    # Ensure secret keys are set in production
    @classmethod
    def init_app(cls, app):
        if not os.getenv('SECRET_KEY'):
            raise ValueError('SECRET_KEY must be set in production')
        if not database_url():
            raise ValueError('DATABASE_URL must be set in production')


class TestingConfig(Config):
    """Testing configuration."""
    
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///ums_test.db'
    WTF_CSRF_ENABLED = False


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
