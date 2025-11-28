"""Health check and monitoring endpoints."""
from flask import Blueprint, jsonify
from app import db, cache
from sqlalchemy import text
import time

health_bp = Blueprint('health', __name__)


@health_bp.route('/health', methods=['GET'])
def health_check():
    """Basic health check endpoint.
    
    Returns:
        200: Service is healthy
        503: Service is unhealthy
    """
    try:
        # Check database connection
        db.session.execute(text('SELECT 1'))
        
        return jsonify({
            'status': 'healthy',
            'service': 'LHUMS',
            'version': '1.0',
            'timestamp': time.time()
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'service': 'LHUMS',
            'error': str(e),
            'timestamp': time.time()
        }), 503


@health_bp.route('/ready', methods=['GET'])
def readiness_check():
    """Readiness check for Kubernetes/container orchestration.
    
    Checks if the service is ready to accept traffic.
    
    Returns:
        200: Service is ready
        503: Service is not ready
    """
    checks = {
        'database': False,
        'cache': False
    }
    
    # Check database
    try:
        db.session.execute(text('SELECT 1'))
        checks['database'] = True
    except Exception as e:
        checks['database_error'] = str(e)
    
    # Check cache
    try:
        cache.set('health_check', 'ok', timeout=10)
        if cache.get('health_check') == 'ok':
            checks['cache'] = True
        cache.delete('health_check')
    except Exception as e:
        checks['cache_error'] = str(e)
    
    # Service is ready if all checks pass
    all_ready = checks['database'] and checks['cache']
    
    return jsonify({
        'ready': all_ready,
        'checks': checks,
        'timestamp': time.time()
    }), 200 if all_ready else 503


@health_bp.route('/live', methods=['GET'])
def liveness_check():
    """Liveness check for Kubernetes/container orchestration.
    
    Simple check that the process is alive.
    
    Returns:
        200: Process is alive
    """
    return jsonify({
        'alive': True,
        'service': 'LHUMS',
        'timestamp': time.time()
    }), 200
