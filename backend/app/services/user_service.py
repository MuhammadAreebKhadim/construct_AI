from typing import List, Optional
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.core.exceptions import NotFoundException, ConflictException, BadRequestException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserUpdate, UserUpdatePassword


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
    
    def get_user(self, user_id: int) -> User:
        """Get user by ID."""
        user = self.user_repo.get(user_id)
        if not user:
            raise NotFoundException(f"User with ID {user_id} not found")
        return user
    
    def get_all_users(self, skip: int = 0, limit: int = 100) -> tuple[List[User], int]:
        """Get all users with pagination."""
        users = self.user_repo.get_all(skip=skip, limit=limit, order_by="created_at", ascending=False)
        total = self.user_repo.count()
        return users, total
    
    def create_user(self, user_data: UserCreate) -> User:
        """Create a new user."""
        # Check if email already exists
        if self.user_repo.email_exists(user_data.email):
            raise ConflictException(f"User with email {user_data.email} already exists")
        
        # Create user
        user = User(
            email=user_data.email,
            full_name=user_data.full_name,
            role=user_data.role,
            password_hash=get_password_hash(user_data.password),
            is_active=True
        )
        
        return self.user_repo.create(user)
    
    def update_user(self, user_id: int, user_data: UserUpdate) -> User:
        """Update an existing user."""
        user = self.get_user(user_id)
        
        # Check email uniqueness if being updated
        if user_data.email and user_data.email != user.email:
            if self.user_repo.email_exists(user_data.email, exclude_id=user_id):
                raise ConflictException(f"User with email {user_data.email} already exists")
            user.email = user_data.email
        
        # Update other fields
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.role is not None:
            user.role = user_data.role
        if user_data.is_active is not None:
            user.is_active = user_data.is_active
        
        return self.user_repo.update(user)
    
    def update_password(self, user_id: int, password_data: UserUpdatePassword) -> User:
        """Update user password."""
        user = self.get_user(user_id)
        
        # Verify current password
        if not verify_password(password_data.current_password, user.password_hash):
            raise BadRequestException("Current password is incorrect")
        
        # Update password
        user.password_hash = get_password_hash(password_data.new_password)
        
        return self.user_repo.update(user)
    
    def delete_user(self, user_id: int) -> None:
        """Delete a user."""
        user = self.get_user(user_id)
        self.user_repo.delete(user)
