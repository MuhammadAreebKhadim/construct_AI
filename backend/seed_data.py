"""
Seed database with initial data for development and testing.
"""
import sys
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine
from app.models import User
from app.models.user import UserRole
from app.core.security import get_password_hash
from app.database import Base


def create_default_users(db: Session):
    """Create default users for each role."""
    
    # Check if users already exist
    existing_user = db.query(User).first()
    if existing_user:
        print("Users already exist. Skipping user creation.")
        return
    
    users_data = [
        {
            "email": "admin@constructai.com",
            "password": "Admin@123",
            "full_name": "Admin User",
            "role": UserRole.ADMIN,
        },
        {
            "email": "manager@constructai.com",
            "password": "Manager@123",
            "full_name": "Site Manager",
            "role": UserRole.SITE_MANAGER,
        },
        {
            "email": "officer@constructai.com",
            "password": "Officer@123",
            "full_name": "Safety Officer",
            "role": UserRole.SAFETY_OFFICER,
        },
    ]
    
    for user_data in users_data:
        user = User(
            email=user_data["email"],
            password_hash=get_password_hash(user_data["password"]),
            full_name=user_data["full_name"],
            role=user_data["role"],
            is_active=True
        )
        db.add(user)
        print(f"Created user: {user_data['email']} (Role: {user_data['role'].value})")
    
    db.commit()
    print("\n✅ Default users created successfully!")


def seed_database():
    """Main seeding function."""
    print("🌱 Seeding database...\n")
    
    # Create tables if they don't exist
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Create default users
        create_default_users(db)
        
        print("\n✅ Database seeding completed successfully!")
        print("\n📋 Default Credentials:")
        print("=" * 50)
        print("Admin:")
        print("  Email: admin@constructai.com")
        print("  Password: Admin@123")
        print("\nSite Manager:")
        print("  Email: manager@constructai.com")
        print("  Password: Manager@123")
        print("\nSafety Officer:")
        print("  Email: officer@constructai.com")
        print("  Password: Officer@123")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
