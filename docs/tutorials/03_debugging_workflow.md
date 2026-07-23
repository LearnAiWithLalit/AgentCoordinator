# Tutorial 3: Debugging Workflow

Learn how to efficiently find and fix bugs using AI Assistant.

## What You'll Learn

- Using Code Agent to analyze bugs
- Searching codebase for issues
- Generating fixes
- Testing the fix
- Storing solutions in Memory

## Scenario: Bug Report

A user reports: "Login endpoint returns 500 error when password is wrong"

## Step 1: Describe the Bug

Start the assistant:

```bash
cd ai-assistant
source venv/bin/activate
python -m src.cli.agent_commands
```

```
> /code
> I have a bug: the login endpoint returns 500 error when the password is wrong. 
  It should return 401. Can you help me find and fix it?
```

Response:

```
Code Agent:

I'll help you debug this. Let me break down the investigation:

**Expected behavior**: 401 Unauthorized when password is wrong
**Actual behavior**: 500 Internal Server Error

This usually means an unhandled exception. Let's investigate:

1. First, show me the login endpoint code
2. Check error logs for the exception
3. Identify the root cause
4. Implement a fix

Can you share the login endpoint code, or should I search for it?

Cost: $0.0000 | Provider: ollama
```

## Step 2: Search for the Code

```
> Search the codebase for the login endpoint
```

Response:

```
Code Agent:

Searching for login endpoint...

Found in: app/routers/auth.py

```python
@router.post("/api/auth/login")
async def login(credentials: LoginSchema, db: Session = Depends(get_db)):
    # Get user by email
    user = db.query(User).filter(User.email == credentials.email).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not pwd_context.verify(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create access token
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}
```

Wait, this code looks correct - it should return 401 for wrong password.

The bug might be in `pwd_context.verify()`. Let me check if pwd_context is 
properly initialized...

Cost: $0.0001 | Provider: ollama
```

## Step 3: Find the Root Cause

```
> Check how pwd_context is initialized
```

Response:

```
Code Agent:

Found the issue! In app/routers/auth.py:

```python
from passlib.context import CryptContext

# BUG: This will throw an exception if password is None or invalid type
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
```

The problem: If `user.hashed_password` is None or malformed, 
`pwd_context.verify()` throws an exception instead of returning False!

**Root cause**: Unhandled exception in password verification

**Why 500 error**: Exception isn't caught, FastAPI returns 500

**Fix needed**: Wrap verify in try-except block

Shall I generate the fix?

Cost: $0.0001 | Provider: ollama
```

## Step 4: Generate the Fix

```
> Yes, generate the fix with proper error handling
```

Response:

```python
Code Agent:

Here's the fixed code:

File: app/routers/auth.py
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from passlib.exc import UnknownHashError
import logging

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Safely verify a password against a hash.
    
    Args:
        plain_password: Plain text password from user
        hashed_password: Hashed password from database
    
    Returns:
        True if password matches, False otherwise
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except (UnknownHashError, ValueError, TypeError) as e:
        # Log the error for debugging
        logger.warning(f"Password verification error: {e}")
        return False

@router.post(
    "/api/auth/login",
    summary="User login",
    response_model=schemas.TokenResponse
)
async def login(
    credentials: schemas.LoginSchema,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return access token.
    
    Returns 401 for invalid credentials.
    """
    # Get user by email
    user = db.query(models.User).filter(
        models.User.email == credentials.email
    ).first()
    
    if not user:
        # Don't reveal if email exists
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Verify password (now with error handling!)
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Create access token
    token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": token,
        "token_type": "bearer"
    }
```

**Changes made**:
1. ✅ Created safe `verify_password()` wrapper
2. ✅ Catches exceptions from password verification
3. ✅ Returns False instead of crashing
4. ✅ Logs errors for debugging
5. ✅ Always returns 401 for bad credentials

**Security improvement**: Same error message whether email exists or not
(prevents email enumeration)

Cost: $0.0003 | Provider: ollama
```

## Step 5: Generate Tests

```
> Create tests to verify this fix works correctly
```

Response:

```python
Code Agent:

File: tests/test_auth_fix.py
```python
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app

client = TestClient(app)

class TestLoginErrorHandling:
    """Test login endpoint handles errors correctly."""
    
    @pytest.fixture
    def mock_user(self):
        """Mock user with valid hash."""
        user = MagicMock()
        user.email = "user@example.com"
        user.hashed_password = "$2b$12$validhash..."
        return user
    
    def test_login_wrong_password_returns_401(self, mock_user):
        """Test that wrong password returns 401, not 500."""
        with patch('app.routers.auth.db.query') as mock_query:
            mock_query.return_value.filter.return_value.first.return_value = mock_user
            
            response = client.post(
                "/api/auth/login",
                json={
                    "email": "user@example.com",
                    "password": "WrongPassword123"
                }
            )
            
            # Should return 401, not 500!
            assert response.status_code == 401
            assert "Invalid credentials" in response.json()["detail"]
    
    def test_login_malformed_hash_returns_401(self):
        """Test that malformed password hash returns 401."""
        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_user.hashed_password = "not-a-valid-bcrypt-hash"
        
        with patch('app.routers.auth.db.query') as mock_query:
            mock_query.return_value.filter.return_value.first.return_value = mock_user
            
            response = client.post(
                "/api/auth/login",
                json={
                    "email": "user@example.com",
                    "password": "AnyPassword123"
                }
            )
            
            # Should gracefully return 401, not crash with 500
            assert response.status_code == 401
    
    def test_login_none_hash_returns_401(self):
        """Test that None password hash returns 401."""
        mock_user = MagicMock()
        mock_user.email = "user@example.com"
        mock_user.hashed_password = None
        
        with patch('app.routers.auth.db.query') as mock_query:
            mock_query.return_value.filter.return_value.first.return_value = mock_user
            
            response = client.post(
                "/api/auth/login",
                json={
                    "email": "user@example.com",
                    "password": "AnyPassword123"
                }
            )
            
            assert response.status_code == 401
    
    def test_login_valid_credentials_succeeds(self, mock_user):
        """Test that valid credentials still work."""
        # Hash for "CorrectPassword123"
        mock_user.hashed_password = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5NU7xp5rK3j7."
        
        with patch('app.routers.auth.db.query') as mock_query:
            mock_query.return_value.filter.return_value.first.return_value = mock_user
            
            with patch('app.routers.auth.create_access_token') as mock_token:
                mock_token.return_value = "fake-jwt-token"
                
                response = client.post(
                    "/api/auth/login",
                    json={
                        "email": "user@example.com",
                        "password": "CorrectPassword123"
                    }
                )
                
                assert response.status_code == 200
                assert "access_token" in response.json()
```

Run these tests to verify the fix:
```bash
pytest tests/test_auth_fix.py -v
```

Cost: $0.0004 | Provider: ollama
```

## Step 6: Remember the Solution

```
> /memory
> Remember: When using passlib for password verification, always wrap 
  pwd_context.verify() in try-except to catch UnknownHashError and ValueError. 
  This prevents 500 errors when hashes are malformed. Return False instead of 
  raising exceptions.
```

Response:

```
Memory Agent:

Memory stored successfully!

Memory ID: mem_passlib_error_handling
Category: bugs
Tags: [passlib, error-handling, authentication, security]

This solution will be recalled when working on similar authentication bugs.

Cost: $0.0001 | Provider: ollama
```

## Step 7: Verify the Fix

Apply the fix and test:

```bash
# Apply the fix to your code
# Then run tests
pytest tests/test_auth_fix.py -v
```

Expected output:
```
test_auth_fix.py::TestLoginErrorHandling::test_login_wrong_password_returns_401 PASSED
test_auth_fix.py::TestLoginErrorHandling::test_login_malformed_hash_returns_401 PASSED
test_auth_fix.py::TestLoginErrorHandling::test_login_none_hash_returns_401 PASSED
test_auth_fix.py::TestLoginErrorHandling::test_login_valid_credentials_succeeds PASSED

✅ All tests passed!
```

## Step 8: Document the Fix

```
> Create a brief summary of this bug fix for the changelog
```

Response:

```
Code Agent:

## Bug Fix: Login 500 Error

**Issue**: Login endpoint returned 500 error when password verification failed 
due to malformed password hash.

**Root Cause**: Unhandled exception in `pwd_context.verify()` when hash is 
malformed or None.

**Fix**: Wrapped password verification in try-except block to catch 
`UnknownHashError`, `ValueError`, and `TypeError`. Now returns False safely 
and logs the error for debugging.

**Impact**: 
- ✅ Now returns proper 401 for invalid credentials
- ✅ No more 500 errors on authentication
- ✅ Better security (consistent error messages)
- ✅ Better logging for debugging

**Files Changed**:
- `app/routers/auth.py`: Added `verify_password()` wrapper function
- `tests/test_auth_fix.py`: Added comprehensive tests

**Breaking Changes**: None

Cost: $0.0001 | Provider: ollama
```

## Step 9: Check Total Cost

```
> /cost
```

Response:

```
Debugging Session Cost:
━━━━━━━━━━━━━━━━━━━━━━
Total:        $0.0011

By Agent:
  Code:       $0.0010 (6 requests)
  Memory:     $0.0001 (1 request)

Tokens Used:  1,345

Status: Bug fixed for $0.001 🎉
```

## What You Did

✅ **Identified the problem** - 500 error instead of 401
✅ **Found root cause** - Unhandled exception in password verification
✅ **Generated a fix** - Safe error handling wrapper
✅ **Created tests** - Verify fix works and prevents regression
✅ **Stored solution** - Remember pattern for future
✅ **Documented** - Clear changelog entry

**Total Cost**: $0.001 (one-tenth of a penny!)

## Debugging Workflow

1. **Describe the bug** clearly
2. **Search for relevant code**
3. **Identify root cause**
4. **Generate the fix**
5. **Write tests** to prevent regression
6. **Store solution** in memory
7. **Document the fix**

## Common Bug Patterns

AI Assistant can help debug:

- **Unhandled exceptions** (like this one)
- **Logic errors** in conditions
- **Type errors** from missing validation
- **Race conditions** in async code
- **Memory leaks** in long-running processes
- **SQL injection** vulnerabilities
- **Authentication bypasses**
- **Performance bottlenecks**

## Tips for Effective Debugging

1. **Be specific**: Include error messages, stack traces
2. **Provide context**: Show related code
3. **Start broad**: Let AI search the codebase
4. **Test the fix**: Always verify with tests
5. **Document**: Store solution for future reference

## Next Steps

- **[Tutorial 4: Cost Optimization](04_cost_optimization.md)** - Minimize AI spending
- **[Tutorial 5: Custom Configuration](05_custom_configuration.md)** - Tailor to your needs
- **[Troubleshooting Guide](../TROUBLESHOOTING.md)** - Common issues

## Practice Exercises

Try debugging these on your own:

1. N+1 query problem in ORM
2. Race condition in concurrent requests
3. Memory leak in caching system
4. SQL injection vulnerability
5. Incorrect error handling in async code

---

**Excellent work!** You've mastered debugging with AI. Ready to optimize costs? Try [Tutorial 4](04_cost_optimization.md).
