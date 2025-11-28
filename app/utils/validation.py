"""Input validation utilities for enhanced security."""
import re
from functools import wraps
from flask import request, jsonify
from marshmallow import ValidationError


def validate_email(email):
    """Validate email format.
    
    Args:
        email: Email string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not email:
        return False
    
    # Basic email pattern - RFC 5322 simplified
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(pattern, email):
        return False
    
    # Additional checks
    if len(email) > 254:  # RFC 5321
        return False
    
    local, domain = email.rsplit('@', 1)
    if len(local) > 64:  # RFC 5321
        return False
    
    return True


def validate_phone(phone):
    """Validate phone number format.
    
    Args:
        phone: Phone number string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not phone:
        return False
    
    # Remove common formatting characters
    clean_phone = re.sub(r'[\s\-\(\)\+\.]', '', phone)
    
    # Check if it contains only digits
    if not clean_phone.isdigit():
        return False
    
    # Must be between 10 and 15 digits
    if len(clean_phone) < 10 or len(clean_phone) > 15:
        return False
    
    return True


def validate_username(username):
    """Validate username format.
    
    Args:
        username: Username string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not username:
        return False
    
    # 3-32 characters, alphanumeric plus underscore and hyphen
    pattern = r'^[a-zA-Z0-9_-]{3,32}$'
    
    return bool(re.match(pattern, username))


def sanitize_string(text, max_length=1000):
    """Sanitize string input to prevent XSS and injection attacks.
    
    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length
        
    Returns:
        str: Sanitized text
    """
    if not text:
        return ""
    
    # Convert to string if not already
    text = str(text)
    
    # Truncate to max length
    text = text[:max_length]
    
    # Remove any null bytes
    text = text.replace('\x00', '')
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def check_sql_injection(text):
    """Check for potential SQL injection patterns.
    
    Args:
        text: Input text to check
        
    Returns:
        bool: True if suspicious patterns found, False otherwise
    """
    if not text:
        return False
    
    text_lower = str(text).lower()
    
    # Common SQL injection patterns
    sql_patterns = [
        r"(\bor\b|\band\b)\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+['\"]?",  # OR 1=1, AND 1=1
        r";\s*(drop|delete|update|insert|create|alter|truncate)\b",   # ; DROP TABLE
        r"union\s+select",                                             # UNION SELECT
        r"--\s*$",                                                     # SQL comments
        r"/\*.*\*/",                                                   # Multi-line comments
        r"xp_cmdshell",                                                # SQL Server command execution
        r"sp_executesql",                                              # Dynamic SQL execution
        r"exec\s*\(",                                                  # EXEC command
    ]
    
    for pattern in sql_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True
    
    return False


def check_xss(text):
    """Check for potential XSS attack patterns.
    
    Args:
        text: Input text to check
        
    Returns:
        bool: True if suspicious patterns found, False otherwise
    """
    if not text:
        return False
    
    text_lower = str(text).lower()
    
    # Common XSS patterns
    xss_patterns = [
        r'<script[^>]*>.*?</script>',           # <script> tags
        r'javascript:',                         # javascript: protocol
        r'on\w+\s*=',                          # Event handlers (onclick, onerror, etc.)
        r'<iframe[^>]*>',                      # <iframe> tags
        r'<embed[^>]*>',                       # <embed> tags
        r'<object[^>]*>',                      # <object> tags
        r'<img[^>]*src\s*=\s*[\'"]?javascript:', # img with javascript
        r'<img[^>]*onerror',                   # img with onerror
        r'eval\s*\(',                          # eval function
        r'expression\s*\(',                    # CSS expression
    ]
    
    for pattern in xss_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return True
    
    return False


def validate_json_input(required_fields=None, optional_fields=None):
    """Decorator to validate JSON input.
    
    Args:
        required_fields: List of required field names
        optional_fields: List of optional field names
        
    Returns:
        Decorated function
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 400
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body must contain JSON data'}), 400
            
            # Check required fields
            if required_fields:
                missing = [field for field in required_fields if field not in data]
                if missing:
                    return jsonify({
                        'error': 'Missing required fields',
                        'missing_fields': missing
                    }), 400
            
            # Check for unexpected fields if optional_fields is specified
            if optional_fields is not None:
                allowed_fields = set(required_fields or []) | set(optional_fields)
                unexpected = [field for field in data.keys() if field not in allowed_fields]
                if unexpected:
                    return jsonify({
                        'error': 'Unexpected fields in request',
                        'unexpected_fields': unexpected
                    }), 400
            
            # Security checks on all string values
            errors = []
            for key, value in data.items():
                if isinstance(value, str):
                    # Check for SQL injection
                    if check_sql_injection(value):
                        errors.append(f"Field '{key}' contains suspicious SQL patterns")
                    
                    # Check for XSS
                    if check_xss(value):
                        errors.append(f"Field '{key}' contains suspicious script patterns")
            
            if errors:
                return jsonify({
                    'error': 'Input validation failed',
                    'details': errors
                }), 400
            
            return f(*args, **kwargs)
        
        return wrapper
    return decorator


def validate_id_parameter(parameter_name='id'):
    """Decorator to validate integer ID parameters.
    
    Args:
        parameter_name: Name of the parameter to validate
        
    Returns:
        Decorated function
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            # Check URL parameters
            param_value = kwargs.get(parameter_name)
            
            if param_value is not None:
                try:
                    param_value = int(param_value)
                    if param_value <= 0:
                        return jsonify({
                            'error': f'{parameter_name} must be a positive integer'
                        }), 400
                    kwargs[parameter_name] = param_value
                except (ValueError, TypeError):
                    return jsonify({
                        'error': f'{parameter_name} must be a valid integer'
                    }), 400
            
            return f(*args, **kwargs)
        
        return wrapper
    return decorator


def sanitize_search_query(query):
    """Sanitize search query for safe database operations.
    
    Args:
        query: Search query string
        
    Returns:
        str: Sanitized query
    """
    if not query:
        return ""
    
    # Convert to string
    query = str(query)
    
    # Remove dangerous characters
    query = re.sub(r'[;\'\"\\]', '', query)
    
    # Limit length
    query = query[:200]
    
    # Strip whitespace
    query = query.strip()
    
    return query


def validate_password_strength(password):
    """Validate password meets security requirements.
    
    Args:
        password: Password string to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"
    
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    
    # Check for at least one uppercase letter
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    # Check for at least one lowercase letter
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    # Check for at least one digit
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number"
    
    # Check for at least one special character
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"
    
    # Check for common patterns
    common_patterns = [
        r'(.)\1{2,}',  # Repeated characters (aaa, 111)
        r'(012|123|234|345|456|567|678|789|890)',  # Sequential numbers
        r'(abc|bcd|cde|def|efg|fgh|ghi|hij|ijk|jkl|klm|lmn|mno|nop|opq|pqr|qrs|rst|stu|tuv|uvw|vwx|wxy|xyz)',  # Sequential letters
        r'(password|qwerty|admin|login|welcome)',  # Common words
    ]
    
    password_lower = password.lower()
    for pattern in common_patterns:
        if re.search(pattern, password_lower):
            return False, "Password contains common patterns and is too weak"
    
    return True, ""
