# EnglishScholars Backend

Complete FastAPI backend with WorkOS authentication, AWS Lambda deployment, and S3 storage.

## 🚀 Features

- **Authentication**: WorkOS password authentication (no email verification for free tier)
  - User login with email/password
  - JWT token-based authorization
  - Strong password requirements
  - WorkOS webhook integration for user synchronization
- **User Management**: Comprehensive user profile system
  - Profile information (role-based access control)
  - Profile image upload via S3 presigned URLs
  - CloudFront CDN for image delivery
- **Database**: PostgreSQL with SQLAlchemy ORM and Alembic migrations
- **Storage**: AWS S3 + CloudFront for file storage and delivery
- **Deployment**: AWS Lambda ready with Mangum adapter
- **Development**: Local development with hot reload

## 📋 Prerequisites

- Python 3.11
- PostgreSQL 14+ (local installation)
- WorkOS account (free tier - 1M MAU)
- AWS account (S3 + CloudFront)
- AWS CLI (for S3 setup and deployment)

## 🛠️ Setup Instructions

### 1. Install Python Dependencies

```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Setup (Managed PostgreSQL)

**Option A: NeonDB (Recommended - Free Tier)**
1. Go to [neon.tech](https://neon.tech) and sign up
2. Create a new project
3. Copy the connection string (already includes `?sslmode=require`)
4. Replace `postgresql://` with `postgresql+asyncpg://` in your `.env`

**Option B: Other Managed PostgreSQL**
- Supabase: [supabase.com](https://supabase.com) - Free tier available
- Railway: [railway.app](https://railway.app) - Free tier available
- ElephantSQL: [elephantsql.com](https://elephantsql.com) - Free tier available

**Connection String Format:**
```
postgresql+asyncpg://username:password@host:port/database?sslmode=require
```

### 3. WorkOS Setup

1. **Create WorkOS Account**:
   - Go to [workos.com](https://workos.com)
   - Sign up for free account (1M MAU free)
   - Create a new project

2. **Configure User Management**:
   - Navigate to **User Management** section
   - Enable **Email + Password** authentication
   - **DISABLE Email Verification** ⚠️ (to stay on free tier)
   - Set **Redirect URI**: `http://localhost:3000/callback` (for frontend)

3. **Get API Credentials**:
   - Go to **API Keys** section
   - Copy your **API Key** (starts with `sk_`)
   - Copy your **Client ID**
   - Generate a **Webhook Secret**

### 4. AWS S3 + CloudFront Setup

1. **Create S3 Bucket**:
```powershell
# Configure AWS CLI
aws configure
# Enter: Access Key ID, Secret Access Key, Region (ap-south-1), Output format (json)

# Create bucket
aws s3 mb s3://englishscholars-images --region ap-south-1

# Apply CORS configuration (see s3-cors.json)
aws s3api put-bucket-cors --bucket englishscholars-images --cors-configuration file://s3-cors.json
```

2. **Create CloudFront Distribution**:
   - Go to AWS Console → CloudFront
   - Create Distribution
   - Origin: Select your S3 bucket
   - Origin Access: Origin Access Control (create new)
   - Viewer Protocol: Redirect HTTP to HTTPS
   - Copy CloudFront domain (e.g., `d1234abcd.cloudfront.net`)

### 5. Environment Configuration

Create a `.env` file based on `.env.example`:

```powershell
# Copy example file
Copy-Item .env.example .env

# Edit .env and fill in your values
```

**Required values:**
- `WORKOS_API_KEY` - From WorkOS dashboard
- `WORKOS_CLIENT_ID` - From WorkOS dashboard
- `WORKOS_WEBHOOK_SECRET` - From WorkOS dashboard
- `JWT_SECRET_KEY` - Generate with: `openssl rand -hex 32`
- `DATABASE_URL` - Your PostgreSQL connection string
- `S3_BUCKET_NAME` - Your S3 bucket name
- `CLOUDFRONT_DOMAIN` - Your CloudFront distribution domain

### 6. Database Migrations

Run Alembic migrations to create database tables:

```powershell
# Run migrations (creates users table)
alembic upgrade head

# Verify tables created
psql postgresql://saaz_user:saaz_password@localhost:5432/saaz_db -c "\dt"
```

### 7. Local Development

Run the development server:

```powershell
# Make sure virtual environment is activated
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Access the API documentation at: `http://localhost:8000/docs`

### 8. Create Test User in WorkOS

1. Go to WorkOS Dashboard → User Management → Users
2. Click "Create User"
3. Enter email: `test@example.com`
4. Set password: `Test123456!` (meets strong password requirements)
5. Save

### 9. Test Authentication

```powershell
# Test login endpoint
curl -X POST http://localhost:8000/auth/v1/login `
  -H "Content-Type: application/json" `
  -d '{\"email\":\"test@example.com\",\"password\":\"Test123456!\"}'

# Expected response:
# {
#   "data": {
#     "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
#     "expires_in": 3600
#   }
# }

# Test protected endpoint
curl -X GET http://localhost:8000/users/profile/me `
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN_HERE"
```

## 📁 Project Structure

```
EnglishScholars/
├── main.py                     # FastAPI application entry point
├── lambda_function.py          # AWS Lambda handler
├── config.py                   # Configuration management
├── database.py                 # Database connection setup
├── models.py                   # SQLAlchemy models (User)
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker configuration
├── template.yaml               # AWS SAM template
├── samconfig.toml              # SAM configuration
├── .env.example                # Environment variables template
├── s3-cors.json                # S3 CORS configuration
├── core/                       # Core application modules
│   ├── users/
│   │   ├── auth/               # Authentication logic
│   │   │   ├── router.py       # Auth endpoints
│   │   │   ├── schemas.py      # Auth request/response models
│   │   │   └── service.py      # WorkOS integration
│   │   └── profile/            # User profile management
│   │       ├── router.py       # Profile endpoints
│   │       ├── schemas.py      # Profile models
│   │       ├── service.py      # Profile business logic
│   │       └── helpers.py      # Profile utilities
│   ├── admin/
│   │   └── profile/            # Admin profile management
│   └── webhooks/
│       └── workos/             # WorkOS webhook handler
├── dependencies/               # FastAPI dependencies
│   ├── auth.py                 # JWT authentication dependency
│   └── rbac.py                 # Role-based access control
├── utils/                      # Utility modules
│   └── s3.py                   # S3 presigned URL generation
└── migrations/                 # Alembic database migrations
    ├── env.py
    ├── versions/
    │   └── 4864e4181227_init.py
    └── ...
```

## 🔐 Authentication Flow

### User Login (WorkOS Password Authentication)
```bash
POST /auth/v1/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

# Response:
{
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "token_type": "Bearer",
    "expires_in": 3600
  }
}
```

**Password Requirements:**
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number

### Protected Routes
Include the JWT token in the Authorization header:
```
Authorization: Bearer <your-jwt-token>
```

## 📝 API Endpoints

### Authentication (`/auth`)
- `POST /auth/v1/login` - Login with email/password (no email verification)

### User Profile (`/users/profile`)
- `GET /users/profile/me` - Get current user profile
- `PATCH /users/profile/me` - Update current user profile
- `POST /users/profile/me/image/upload` - Get presigned URL for image upload
- `DELETE /users/profile/me/image` - Delete profile image

### Admin Profile (`/admin/profile`)
- `GET /admin/profile/{user_id}` - Get user profile (admin only)
- `PATCH /admin/profile/{user_id}` - Update user profile (admin only)

### Webhooks (`/webhooks`)
- `POST /webhooks/workos` - WorkOS webhook handler (user sync)

## 🗃️ Database Models

### User Model
```python
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    workos_id = Column(String, unique=True, nullable=False, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    role = Column(String, default="user")  # user, admin
    full_name = Column(String, nullable=True)
    profile_image_url = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

**Note:** User authentication is handled by WorkOS. The local User model stores profile data and syncs with WorkOS via webhooks.

## 📦 AWS Lambda Deployment

### Prerequisites
- AWS CLI configured
- SAM CLI installed
- Docker Desktop running (for building Lambda layers)

### Deployment Steps

1. **Update samconfig.toml**:
   - Set your stack name
   - Set your S3 bucket for SAM artifacts
   - Set AWS region
   - Add environment variables

2. **Build and Deploy**:
```powershell
# Build the Lambda package
sam build

# Deploy to AWS
sam deploy --guided

# Or use existing configuration
sam deploy
```

3. **Environment Variables in Lambda**:
Make sure to set these in `template.yaml` or via AWS Console:
- `WORKOS_API_KEY`
- `WORKOS_CLIENT_ID`
- `WORKOS_WEBHOOK_SECRET`
- `JWT_SECRET_KEY`
- `DATABASE_URL` (use RDS or managed PostgreSQL)
- `S3_BUCKET_NAME`
- `CLOUDFRONT_DOMAIN`
- `AWS_REGION`

4. **Database for Production**:
   - Use AWS RDS for PostgreSQL
   - Or use managed PostgreSQL (Neon, Supabase, etc.)
   - Update `DATABASE_URL` in Lambda environment variables

### Local Lambda Testing

```powershell
# Test Lambda function locally
sam build
sam local start-api

# Access at http://localhost:3000
```

## 🔧 Configuration Details

### Environment Variables
- **Never commit .env**: Contains sensitive credentials (already in .gitignore)
- **Use .env.example**: Template for required environment variables
- **Generate secure keys**: Use `openssl rand -hex 32` for JWT secrets
- **Use IAM roles in production**: Don't hardcode AWS credentials

### Database Configuration
- Uses SQLAlchemy with async support (asyncpg driver)
- Configured for PostgreSQL
- Automatic connection pooling and recycling
- Alembic for database migrations

### WorkOS Configuration
- Password authentication without email verification (free tier)
- JWT tokens issued by your backend (not WorkOS)
- Webhook integration for user synchronization
- Strong password validation enforced

### S3 + CloudFront Setup
- S3 for object storage
- CloudFront for CDN delivery
- Presigned URLs for secure uploads (900 seconds expiry)
- CORS configured for web access

### Security Features
- JWT authentication with configurable expiry
- Role-based access control (RBAC)
- Strong password requirements (8+ chars, uppercase, lowercase, number)
- API rate limiting (configure in API Gateway)

## 🚀 Extending the Application

### Adding New Models
1. Add model to `models.py`
2. Create migration: `alembic revision --autogenerate -m "Add new model"`
3. Run migration: `alembic upgrade head`

### Adding New Routes
1. Create new router in `core/` directory
2. Include router in `main.py`
3. Add schemas in router's `schemas.py`
4. Implement business logic in `service.py`

### File Upload Pattern
```python
# 1. Client requests presigned URL
POST /users/profile/me/image/upload
Response: { "upload_url": "...", "image_url": "..." }

# 2. Client uploads directly to S3
PUT <upload_url> (binary data)

# 3. Client confirms by updating profile
PATCH /users/profile/me
{ "profile_image_url": "<image_url>" }
```

## 🔍 API Documentation

Once running, access the interactive API documentation:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

## 🐛 Troubleshooting

### Common Issues

**1. Database Connection Error**
```
Error: could not connect to server: Connection refused
```
**Solution:**
```powershell
# Check if PostgreSQL is running
docker ps

# Start database if using Docker
docker-compose up -d

# Or check Windows service if locally installed
Get-Service postgresql*
```

**2. WorkOS Authentication Fails**
```
Error: Authentication provider is not configured
```
**Solution:**
- Check `.env` file has correct `WORKOS_API_KEY` and `WORKOS_CLIENT_ID`
- Verify credentials in WorkOS dashboard
- Restart uvicorn server to reload environment variables

**3. Alembic Migration Fails**
```
Error: Target database is not up to date
```
**Solution:**
```powershell
# Check current migration status
alembic current

# Run pending migrations
alembic upgrade head

# Or reset and rerun (CAUTION: deletes data)
alembic downgrade base
alembic upgrade head
```

**4. S3 Upload Fails**
```
Error: Unable to generate presigned URL
```
**Solution:**
- Check AWS credentials: `aws configure list`
- Verify `S3_BUCKET_NAME` in `.env` is correct
- Ensure IAM user has S3 permissions: `s3:PutObject`, `s3:GetObject`
- Test bucket access: `aws s3 ls s3://your-bucket-name`

**5. Import Errors**
```
ModuleNotFoundError: No module named 'workos'
```
**Solution:**
```powershell
# Activate virtual environment
venv\Scripts\activate

# Reinstall requirements
pip install -r requirements.txt
```

### Environment Variables Checklist
- [ ] Created `.env` file from `.env.example`
- [ ] Set `WORKOS_API_KEY` from WorkOS dashboard
- [ ] Set `WORKOS_CLIENT_ID` from WorkOS dashboard
- [ ] Set `WORKOS_WEBHOOK_SECRET` from WorkOS dashboard
- [ ] Generated `JWT_SECRET_KEY` with `openssl rand -hex 32`
- [ ] Set `DATABASE_URL` (PostgreSQL connection string)
- [ ] Set `S3_BUCKET_NAME` (your S3 bucket)
- [ ] Set `CLOUDFRONT_DOMAIN` (CloudFront distribution)
- [ ] Configured AWS CLI with `aws configure`
- [ ] Disabled email verification in WorkOS dashboard

## 📄 Tech Stack

- **Framework**: FastAPI 0.115.0
- **Authentication**: WorkOS 4.7.0
- **Database**: PostgreSQL + SQLAlchemy 2.0.36 + Alembic 1.13.3
- **Storage**: AWS S3 + CloudFront (via boto3)
- **Deployment**: AWS Lambda (via Mangum 0.18.0)
- **Token Management**: PyJWT 2.9.0
- **Async Driver**: asyncpg 0.30.0

## 📝 Notes

- **No email verification** to stay within WorkOS free tier (1M MAU)
- **JWT tokens issued by backend** (not WorkOS) for flexibility
- **WorkOS webhooks** sync user data from WorkOS to local database
- **S3 presigned URLs** for secure client-side uploads
- **CloudFront CDN** for fast image delivery worldwide
- **Lambda-ready** with Mangum adapter for serverless deployment
- **No Redis** - stateless JWT authentication only

## 📄 License

This project is open source and available under the MIT License.
