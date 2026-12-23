from datetime import timedelta
from typing import Optional
from sqlalchemy.orm import Session

from app.core.security import verify_password, create_access_token
from app.core.exceptions import UnauthorizedException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse
from app.schemas.user import UserResponse
from app.config import settings


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
    
    def authenticate_user(self, email: str, password: str) -> User:
        """
        Authenticate a user with email and password.
        
        Args:
            email: User's email address
            password: User's password
            
        Returns:
            Authenticated User object
            
        Raises:
            UnauthorizedException: If credentials are invalid
        """
        user = self.user_repo.get_by_email(email)
        
        if not user:
            raise UnauthorizedException("Incorrect email or password")
        
        if not user.is_active:
            raise UnauthorizedException("User account is inactive")
        
        if not verify_password(password, user.password_hash):
            raise UnauthorizedException("Incorrect email or password")
        
        return user
    
    def create_token(self, user: User) -> str:
        """
        Create JWT access token for user.
        
        Args:
            user: User object
            
        Returns:
            JWT access token string
        """
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value
        }
        
        return create_access_token(data=token_data, expires_delta=access_token_expires)
    
    def login(self, email: str, password: str) -> TokenResponse:
        """
        Login user and return token response.
        
        Args:
            email: User's email
            password: User's password
            
        Returns:
            TokenResponse with access token and user data
        """
        user = self.authenticate_user(email, password)
        access_token = self.create_token(user)
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse.model_validate(user)
        )
