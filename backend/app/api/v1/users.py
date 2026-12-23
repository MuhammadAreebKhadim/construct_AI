from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse, UserUpdatePassword
from app.services.user_service import UserService
from app.api.deps import get_current_active_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=UserListResponse, dependencies=[Depends(require_admin)])
def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get all users (admin only).
    
    Args:
        skip: Number of records to skip for pagination
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        UserListResponse with users and total count
    """
    user_service = UserService(db)
    users, total = user_service.get_all_users(skip=skip, limit=limit)
    return UserListResponse(
        users=[UserResponse.model_validate(user) for user in users],
        total=total
    )


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get user by ID.
    
    Args:
        user_id: User ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        User data
    """
    user_service = UserService(db)
    user = user_service.get_user(user_id)
    return user


@router.post("", response_model=UserResponse, dependencies=[Depends(require_admin)])
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new user (admin only).
    
    Args:
        user_data: User creation data
        db: Database session
        
    Returns:
        Created user data
    """
    user_service = UserService(db)
    user = user_service.create_user(user_data)
    return user


@router.put("/{user_id}", response_model=UserResponse, dependencies=[Depends(require_admin)])
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db)
):
    """
    Update user (admin only).
    
    Args:
        user_id: User ID
        user_data: User update data
        db: Database session
        
    Returns:
        Updated user data
    """
    user_service = UserService(db)
    user = user_service.update_user(user_id, user_data)
    return user


@router.put("/{user_id}/password", response_model=UserResponse)
def update_password(
    user_id: int,
    password_data: UserUpdatePassword,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update user password.
    
    Args:
        user_id: User ID
        password_data: Password update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Updated user data
    """
    # Users can only update their own password unless they're admin
    from app.models.user import UserRole
    if current_user.id != user_id and current_user.role != UserRole.ADMIN:
        from app.core.exceptions import ForbiddenException
        raise ForbiddenException("Cannot update another user's password")
    
    user_service = UserService(db)
    user = user_service.update_password(user_id, password_data)
    return user


@router.delete("/{user_id}", dependencies=[Depends(require_admin)])
def delete_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete user (admin only).
    
    Args:
        user_id: User ID
        db: Database session
        
    Returns:
        Success message
    """
    user_service = UserService(db)
    user_service.delete_user(user_id)
    return {"message": f"User {user_id} deleted successfully"}
