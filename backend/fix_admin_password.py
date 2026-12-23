"""Fix admin password"""
from app.database import SessionLocal
from app.models.user import User
from app.core.security import get_password_hash

def fix_admin():
    """Reset admin password to Admin@123"""
    print("🔧 Fixing Admin Password...")
    
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@constructai.com").first()
        
        if not admin:
            print("❌ Admin user not found!")
            return
        
        new_password = "Admin@123"
        admin.password_hash = get_password_hash(new_password)
        db.commit()
        
        print(f"✅ Admin password reset successfully!")
        print(f"   Email: admin@constructai.com")
        print(f"   Password: {new_password}")
        
    finally:
        db.close()

if __name__ == "__main__":
    fix_admin()
