"""
SynthAI Pro - Security Module
JWT token handling and password hashing utilities
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import bcrypt
import jwt
from jwt.exceptions import PyJWTError

from app.config import settings


# JWT Configuration
JWT_SECRET = settings.jwt_secret
JWT_ALGORITHM = settings.jwt_algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.jwt_access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.jwt_refresh_token_expire_days

# Password hashing configuration
PASSWORD_HASH_ROUNDS = settings.password_hash_rounds


def hash_password(password: str) -> str:
    """Hash a password using bcrypt.
    
    Args:
        password: Plain text password
        
    Returns:
        str: Hashed password string
        
    Example:
        >>> hashed = hash_password("mysecretpassword")
        >>> verify_password("mysecretpassword", hashed)
        True
    """
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=PASSWORD_HASH_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Previously hashed password
        
    Returns:
        bool: True if password matches, False otherwise
    """
    password_bytes = plain_password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def create_access_token(
    data: dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token.
    
    Args:
        data: Payload data to encode in the token (must include 'sub' for subject)
        expires_delta: Optional custom expiration time, defaults to ACCESS_TOKEN_EXPIRE_MINUTES
        
    Returns:
        str: Encoded JWT token
        
    Example:
        >>> token = create_access_token(
        ...     data={"sub": "user123", "email": "user@example.com", "role": "user"}
        ... )
    """
    to_encode = data.copy()
    
    # Calculate expiration time
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Add standard claims
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),  # Issued at
        "type": "access",
    })
    
    # Encode token
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    data: dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token.
    
    Refresh tokens have longer expiration and should be used only for obtaining new access tokens.
    
    Args:
        data: Payload data to encode in the token (must include 'sub' for subject)
        expires_delta: Optional custom expiration time, defaults to REFRESH_TOKEN_EXPIRE_DAYS
        
    Returns:
        str: Encoded JWT refresh token
    """
    to_encode = data.copy()
    
    # Calculate expiration time
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    
    # Add standard claims
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    })
    
    # Encode token
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict[str, Any]]:
    """Decode and validate a JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Optional[dict]: Decoded token payload or None if invalid/expired
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except PyJWTError:
        return None


def decode_token_with_error(token: str) -> dict[str, Any]:
    """Decode a JWT token and raise specific errors.
    
    Args:
        token: JWT token string
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        jwt.ExpiredSignatureError: If token has expired
        jwt.InvalidTokenError: If token is invalid
    """
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


def verify_token_type(token: str, expected_type: str) -> bool:
    """Verify that a token is of the expected type.
    
    Args:
        token: JWT token string
        expected_type: Expected token type ('access' or 'refresh')
        
    Returns:
        bool: True if token type matches, False otherwise
    """
    payload = decode_token(token)
    if payload is None:
        return False
    return payload.get("type") == expected_type


def get_token_expiry(token: str) -> Optional[datetime]:
    """Get the expiration time of a token.
    
    Args:
        token: JWT token string
        
    Returns:
        Optional[datetime]: Expiration time or None if invalid
    """
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"verify_exp": False}  # Don't verify expiration to get the exp claim
        )
        exp_timestamp = payload.get("exp")
        if exp_timestamp:
            return datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
    except PyJWTError:
        pass
    return None


def is_token_expired(token: str) -> bool:
    """Check if a token is expired.
    
    Args:
        token: JWT token string
        
    Returns:
        bool: True if token is expired or invalid, False otherwise
    """
    try:
        jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return False
    except jwt.ExpiredSignatureError:
        return True
    except PyJWTError:
        return True


def create_token_pair(
    user_id: str,
    email: str,
    role: str = "user",
    extra_claims: Optional[dict[str, Any]] = None,
) -> dict[str, str]:
    """Create both access and refresh tokens.
    
    Args:
        user_id: User identifier (subject claim)
        email: User email
        role: User role (default: 'user')
        extra_claims: Additional claims to include in both tokens
        
    Returns:
        dict: Dictionary containing 'access_token' and 'refresh_token'
        
    Example:
        >>> tokens = create_token_pair(
        ...     user_id="user123",
        ...     email="user@example.com",
        ...     role="premium"
        ... )
        >>> print(tokens["access_token"])
        >>> print(tokens["refresh_token"])
    """
    base_claims = {
        "sub": user_id,
        "email": email,
        "role": role,
    }
    
    if extra_claims:
        base_claims.update(extra_claims)
    
    access_token = create_access_token(base_claims)
    refresh_token = create_refresh_token({"sub": user_id})  # Refresh token has minimal claims
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


# Aliases for compatibility with API modules
get_password_hash = hash_password


def generate_random_string(length: int = 32) -> str:
    """Generate a cryptographically secure random alphanumeric string.

    Args:
        length: Desired length of the output string

    Returns:
        str: Random alphanumeric string of the given length
    """
    import secrets
    import string
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token.
    
    Args:
        length: Length of the token in bytes (result will be hex, so 2x length)
        
    Returns:
        str: Hex-encoded secure random token
    """
    import secrets
    return secrets.token_hex(length)


def generate_password_reset_token(user_id: str) -> str:
    """Generate a password reset token.
    
    Args:
        user_id: User identifier
        
    Returns:
        str: JWT token for password reset (expires in 1 hour)
    """
    return create_access_token(
        data={"sub": user_id, "type": "password_reset"},
        expires_delta=timedelta(hours=1)
    )


def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify a password reset token and return user_id.
    
    Args:
        token: Password reset token
        
    Returns:
        Optional[str]: User ID if valid, None otherwise
    """
    payload = decode_token(token)
    if payload and payload.get("type") == "password_reset":
        return payload.get("sub")
    return None
