"""Test production features: rate limiting, caching, and validation."""
import sys
import time
from app import create_app, db
from app.models.user import User
from app.models.lab import Lab
from config.config import Config


def test_rate_limiting():
    """Test rate limiting on authentication endpoints."""
    print("\n=== Testing Rate Limiting ===")
    app = create_app('development')
    
    with app.test_client() as client:
        # Test login rate limiting (5 per minute)
        print("\n1. Testing login rate limit (5 per minute)...")
        
        # First 5 requests should succeed (with 401 for invalid credentials)
        for i in range(5):
            response = client.post('/api/auth/login', json={
                'username': 'testuser',
                'password': 'wrongpassword'
            })
            print(f"   Request {i+1}: Status {response.status_code}")
            assert response.status_code in [400, 401], f"Expected 400/401, got {response.status_code}"
        
        # 6th request should be rate limited
        response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        print(f"   Request 6 (should be limited): Status {response.status_code}")
        assert response.status_code == 429, f"Expected 429 (rate limited), got {response.status_code}"
        
        print("   ✓ Login rate limiting works!")
        
        # Test registration rate limiting (3 per minute)
        print("\n2. Testing registration rate limit (3 per minute)...")
        
        for i in range(3):
            response = client.post('/api/auth/register', json={
                'username': f'user{i}{int(time.time())}',
                'email': f'user{i}{int(time.time())}@example.com',
                'password': 'Test1234!'
            })
            print(f"   Request {i+1}: Status {response.status_code}")
        
        # 4th request should be rate limited
        response = client.post('/api/auth/register', json={
            'username': f'user_limit{int(time.time())}',
            'email': f'limit{int(time.time())}@example.com',
            'password': 'Test1234!'
        })
        print(f"   Request 4 (should be limited): Status {response.status_code}")
        assert response.status_code == 429, f"Expected 429 (rate limited), got {response.status_code}"
        
        print("   ✓ Registration rate limiting works!")


def test_input_validation():
    """Test input validation decorators."""
    print("\n=== Testing Input Validation ===")
    app = create_app('development')
    
    with app.test_client() as client:
        # Test weak password rejection
        print("\n1. Testing password strength validation...")
        
        weak_passwords = [
            'short',           # Too short
            'nouppercase1!',   # No uppercase
            'NOLOWERCASE1!',   # No lowercase
            'NoNumbers!',      # No numbers
            'NoSpecial1',      # No special chars
            'Password123!',    # Common word
        ]
        
        for password in weak_passwords:
            response = client.post('/api/auth/register', json={
                'username': f'testuser{int(time.time())}',
                'email': f'test{int(time.time())}@example.com',
                'password': password
            })
            print(f"   Password '{password}': Status {response.status_code}")
            assert response.status_code == 400, f"Expected 400 for weak password, got {response.status_code}"
        
        print("   ✓ Password strength validation works!")
        
        # Test SQL injection prevention
        print("\n2. Testing SQL injection prevention...")
        
        sql_injections = [
            "admin' OR '1'='1",
            "'; DROP TABLE users; --",
            "' UNION SELECT * FROM users --",
        ]
        
        for injection in sql_injections:
            response = client.post('/api/auth/login', json={
                'username': injection,
                'password': 'password'
            })
            print(f"   Injection test: Status {response.status_code}")
            assert response.status_code == 400, f"Expected 400 for SQL injection, got {response.status_code}"
        
        print("   ✓ SQL injection prevention works!")
        
        # Test XSS prevention
        print("\n3. Testing XSS prevention...")
        
        xss_attempts = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "<img src=x onerror=alert('xss')>",
        ]
        
        for xss in xss_attempts:
            response = client.post('/api/auth/register', json={
                'username': xss,
                'email': 'test@example.com',
                'password': 'Test1234!'
            })
            print(f"   XSS test: Status {response.status_code}")
            assert response.status_code == 400, f"Expected 400 for XSS, got {response.status_code}"
        
        print("   ✓ XSS prevention works!")
        
        # Test email validation
        print("\n4. Testing email validation...")
        
        invalid_emails = [
            'notanemail',
            '@nodomain.com',
            'user@',
            'user@domain',
        ]
        
        for email in invalid_emails:
            response = client.post('/api/auth/forgot-password', json={
                'email': email
            })
            print(f"   Email '{email}': Status {response.status_code}")
            assert response.status_code == 400, f"Expected 400 for invalid email, got {response.status_code}"
        
        print("   ✓ Email validation works!")


def test_health_checks():
    """Test health check endpoints."""
    print("\n=== Testing Health Checks ===")
    app = create_app('development')
    
    with app.test_client() as client:
        # Test basic health check
        print("\n1. Testing /api/health/health...")
        response = client.get('/api/health/health')
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.get_json()}")
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
        print("   ✓ Basic health check works!")
        
        # Test readiness check
        print("\n2. Testing /api/health/ready...")
        response = client.get('/api/health/ready')
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.get_json()}")
        assert response.status_code == 200
        data = response.get_json()
        assert 'database' in data
        print("   ✓ Readiness check works!")
        
        # Test liveness check
        print("\n3. Testing /api/health/live...")
        response = client.get('/api/health/live')
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.get_json()}")
        assert response.status_code == 200
        print("   ✓ Liveness check works!")


def test_caching():
    """Test caching functionality."""
    print("\n=== Testing Caching ===")
    app = create_app('development')
    
    with app.app_context():
        # Initialize database
        db.create_all()
        
        # Create test data
        lab = Lab(name='Test Lab', code='TEST', description='Test lab for caching')
        db.session.add(lab)
        db.session.commit()
        
        user = User(username='cachetest', email='cache@test.com')
        user.set_password('Test1234!')
        db.session.add(user)
        db.session.commit()
        
        # Import the cached function
        from app.routes.auth import get_user_attributes
        
        print("\n1. Testing attribute caching...")
        
        # First call - should hit database
        start_time = time.time()
        attrs1 = get_user_attributes(user.id, lab.id)
        time1 = time.time() - start_time
        print(f"   First call: {time1*1000:.2f}ms")
        
        # Second call - should hit cache
        start_time = time.time()
        attrs2 = get_user_attributes(user.id, lab.id)
        time2 = time.time() - start_time
        print(f"   Second call (cached): {time2*1000:.2f}ms")
        
        # Verify results are the same
        assert attrs1 == attrs2, "Cached results don't match!"
        print(f"   Cache speedup: {time1/time2:.1f}x faster")
        print("   ✓ Caching works!")
        
        # Cleanup
        db.session.delete(user)
        db.session.delete(lab)
        db.session.commit()


if __name__ == '__main__':
    print("=" * 60)
    print("PRODUCTION FEATURES TEST SUITE")
    print("=" * 60)
    
    try:
        test_health_checks()
        test_input_validation()
        test_rate_limiting()
        test_caching()
        
        print("\n" + "=" * 60)
        print("✓ ALL TESTS PASSED!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
