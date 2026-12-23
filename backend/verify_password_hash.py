from passlib.context import CryptContext
from app.database import SessionLocal
from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

db = SessionLocal()
admin = db.query(User).filter(User.email == 'admin@constructai.com').first()

print(f"Testing with passlib (what the app uses):")
print(f"Password hash: {admin.password_hash[:60]}")

# Test with admin123
result = pwd_context.verify("admin123", admin.password_hash)
print(f"'admin123': {result}")

# Generate correct hash
correct_hash = pwd_context.hash("admin123")
print(f"\nCorrect hash for 'admin123': {correct_hash}")

db.close()
