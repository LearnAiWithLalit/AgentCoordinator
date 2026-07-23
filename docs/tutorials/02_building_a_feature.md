# Tutorial 2: Building a Feature

Learn how to use AI Assistant to build a complete feature from planning to implementation.

## What You'll Build

A simple REST API endpoint for user registration with validation, database storage, and tests.

## What You'll Learn

- Planning with Code Agent
- Generating code step-by-step
- File operations
- Testing with Browser Agent
- Tracking costs
- Using Memory Agent to remember patterns

## Prerequisites

- Completed [Tutorial 1](01_first_session.md)
- Python project set up
- AI Assistant installed and configured

## Project Setup

Create a new project:

```bash
mkdir user-api
cd user-api
python -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlalchemy pydantic
```

## Step 1: Plan the Feature

Start the assistant and plan:

```bash
cd user-api
# Start from parent directory where ai-assistant is installed
cd ../ai-assistant
source venv/bin/activate
python -m src.cli.agent_commands
```

```
> /code
> I want to build a user registration API endpoint. Help me plan the architecture.
```

Response:

```
Code Agent:

Here's a clean architecture for user registration:

**Structure:**
```
user-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── models.py        # SQLAlchemy models
│   ├── schemas.py       # Pydantic schemas
│   ├── database.py      # Database connection
│   └── routers/
│       └── users.py     # User endpoints
├── tests/
│   └── test_users.py
└── requirements.txt
```

**Flow:**
1. Request → Pydantic validation
2. Check if email exists
3. Hash password
4. Save to database
5. Return user data (no password)

**Components needed:**
- Pydantic schema for request validation
- SQLAlchemy User model
- Password hashing (bcrypt)
- POST /api/users endpoint
- Email uniqueness check

Shall we start implementing?

Cost: $0.0000 | Provider: ollama
```

## Step 2: Remember the Pattern

Store this pattern in memory:

```
> /memory
> Remember: For user registration, we use this pattern: 
  Pydantic validation → check uniqueness → hash password → 
  save to DB → return safe data. Always use bcrypt for passwords.
```

Response:

```
Memory Agent:

Memory stored successfully!

Memory ID: mem_user_reg_001
Category: coding_patterns
Tags: [user-registration, security, api]

I'll remember this pattern for future reference.

Cost: $0.0001 | Provider: ollama
>
```

## Step 3: Generate Database Models

```
> /code
> Create the SQLAlchemy User model with id, email, hashed_password, 
  created_at fields
```

Response:

```python
Code Agent:

Here's the User model with proper configuration:

File: app/models.py
```python
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class User(Base):
    """User model for storing user account information."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}')>"
```

Key features:
- Unique email with index for fast lookups
- Separate hashed_password (never store plaintext!)
- Automatic timestamp
- Index on id and email for query performance

Shall I create the database connection setup next?

Cost: $0.0000 | Provider: ollama
```

Save this to a file:

```bash
# In another terminal
cat > ../user-api/app/models.py << 'EOF'
# [paste the generated code]
EOF
```

## Step 4: Generate Pydantic Schemas

```
> Create Pydantic schemas for UserCreate (input) and UserResponse (output)
```

Response:

```python
Code Agent:

File: app/schemas.py
```python
from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    """Schema for creating a new user."""
    
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(
        ..., 
        min_length=8, 
        max_length=100,
        description="User's password (min 8 characters)"
    )
    
    @validator('password')
    def password_strength(cls, v):
        """Validate password strength."""
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123"
            }
        }

class UserResponse(BaseModel):
    """Schema for user response (no password!)."""
    
    id: int
    email: str
    created_at: datetime
    
    class Config:
        orm_mode = True  # Allow SQLAlchemy models
        schema_extra = {
            "example": {
                "id": 1,
                "email": "user@example.com",
                "created_at": "2026-07-23T17:15:00"
            }
        }
```

Security features:
- Email validation via EmailStr
- Password minimum length
- Password strength validation
- UserResponse excludes password!

Cost: $0.0002 | Provider: ollama
```

## Step 5: Generate the API Endpoint

```
> Create the POST /api/users endpoint with proper error handling
```

Response:

```python
Code Agent:

File: app/routers/users.py
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/users", tags=["users"])

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)

@router.post(
    "",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with email and password"
)
async def create_user(
    user_data: schemas.UserCreate,
    db: Session = Depends(get_db)
):
    """
    Register a new user.
    
    - **email**: Must be valid email format
    - **password**: Min 8 chars with uppercase, lowercase, and digit
    
    Returns the created user (without password).
    """
    # Check if email already exists
    existing_user = db.query(models.User).filter(
        models.User.email == user_data.email
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user with hashed password
    hashed_pwd = hash_password(user_data.password)
    db_user = models.User(
        email=user_data.email,
        hashed_password=hashed_pwd
    )
    
    # Save to database
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user
```

Error handling:
- 400 if email already exists
- 422 if validation fails (automatic)
- Password hashed with bcrypt
- Returns 201 on success

Shall I create the database connection and main app?

Cost: $0.0003 | Provider: ollama
```

## Step 6: Check Cost So Far

```
> /cost
```

Response:

```
Cost Summary:
━━━━━━━━━━━━━━━━━
Today:    $0.0006 / $10.00 (0.006%)
Session:  $0.0006

By Agent:
  Code:   $0.0005 (4 requests)
  Memory: $0.0001 (1 request)

Status: ✅ Well within budget
```

Still almost free with Ollama!

## Step 7: Generate Tests

```
> Create pytest tests for the user registration endpoint
```

Response:

```python
Code Agent:

File: tests/test_users.py
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import get_db, Base

# Test database (in-memory SQLite)
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

class TestUserRegistration:
    """Test suite for user registration endpoint."""
    
    def test_create_user_success(self):
        """Test successful user creation."""
        response = client.post(
            "/api/users",
            json={
                "email": "newuser@example.com",
                "password": "SecurePass123"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["id"] is not None
        assert "password" not in data  # Password not in response!
        assert "created_at" in data
    
    def test_create_user_duplicate_email(self):
        """Test that duplicate email is rejected."""
        # Create first user
        client.post(
            "/api/users",
            json={"email": "test@example.com", "password": "Password123"}
        )
        
        # Try to create duplicate
        response = client.post(
            "/api/users",
            json={"email": "test@example.com", "password": "Different123"}
        )
        
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()
    
    def test_create_user_invalid_email(self):
        """Test that invalid email is rejected."""
        response = client.post(
            "/api/users",
            json={"email": "not-an-email", "password": "Password123"}
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_create_user_weak_password(self):
        """Test that weak password is rejected."""
        weak_passwords = [
            "short",           # Too short
            "alllowercase123", # No uppercase
            "ALLUPPERCASE123", # No lowercase
            "NoDigitsHere",    # No digits
        ]
        
        for pwd in weak_passwords:
            response = client.post(
                "/api/users",
                json={"email": "user@example.com", "password": pwd}
            )
            assert response.status_code == 422
```

Run tests with: pytest tests/ -v

Cost: $0.0004 | Provider: ollama
```

## Step 8: Run the Tests

```bash
# In user-api directory
pytest tests/ -v
```

## Step 9: Test with Browser Agent (Optional)

Start the API server and test with Browser Agent:

```bash
# Terminal 1: Start API
cd ../user-api
uvicorn app.main:app --reload
```

```
# Terminal 2: AI Assistant
> /browser
> Navigate to http://localhost:8000/docs and test the user registration endpoint
```

Response:

```
Browser Agent:

Testing user registration endpoint...

1. Navigated to http://localhost:8000/docs
   ✓ Swagger UI loaded

2. Found POST /api/users endpoint
   ✓ Endpoint visible

3. Testing with valid data:
   Email: test@example.com
   Password: TestPass123
   
   ✓ Request successful (201 Created)
   ✓ Response includes user ID and email
   ✓ Password not in response ✓

4. Testing duplicate email:
   ✓ Returns 400 Bad Request
   ✓ Error message: "Email already registered"

5. Screenshot captured: browser_test_20260723.png

All tests passed! ✅

Cost: $0.0008 | Provider: ollama
```

## Step 10: Final Cost Check

```
> /cost
```

Response:

```
Final Session Cost:
━━━━━━━━━━━━━━━━━━━
Total:        $0.0020

By Agent:
  Code:       $0.0015 (6 requests)
  Memory:     $0.0001 (1 request)
  Browser:    $0.0004 (1 request)

Tokens Used:  2,456

Status: Built complete feature for $0.002 🎉
```

## What You Built

✅ **SQLAlchemy User model** with proper indexing
✅ **Pydantic schemas** with validation
✅ **REST API endpoint** with error handling
✅ **Password hashing** with bcrypt
✅ **Comprehensive tests** with pytest
✅ **Browser testing** (optional)

**Total Cost**: $0.002 (less than a penny!)

## Key Takeaways

1. **Plan First**: Always plan architecture before coding
2. **Use Memory**: Store patterns for consistency
3. **Generate Incrementally**: Build piece by piece
4. **Test Everything**: Generate tests alongside code
5. **Track Costs**: Monitor spending as you go
6. **Use Right Agent**: Code for building, Browser for testing

## Next Steps

- **[Tutorial 3: Debugging Workflow](03_debugging_workflow.md)** - Fix bugs efficiently
- **[Tutorial 4: Cost Optimization](04_cost_optimization.md)** - Minimize spending
- **[User Guide](../USER_GUIDE.md)** - Explore all features

## Challenges

Try these on your own:

1. Add a login endpoint
2. Implement password reset
3. Add user profile updates
4. Create admin endpoints
5. Add rate limiting

---

**Great job!** You've built a complete feature with AI assistance. Ready to debug? Try [Tutorial 3](03_debugging_workflow.md).
