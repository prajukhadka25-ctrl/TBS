"""Password hashing with PBKDF2-HMAC-SHA256 (Python standard library only).

Stored format:  pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>
Every password gets its own random salt, so equal passwords give different hashes.
"""
import hashlib
import hmac
import secrets

from utils.config import AppConfig

ALGORITHM = "pbkdf2_sha256"


def hash_password(password):
    salt = secrets.token_hex(16)
    iterations = AppConfig.PBKDF2_ITERATIONS
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt), iterations)
    return f"{ALGORITHM}${iterations}${salt}${digest.hex()}"


def verify_password(password, stored_hash):
    """True only if the password matches. Malformed hashes simply return False."""
    try:
        algorithm, iterations, salt, expected = stored_hash.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt), int(iterations))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), expected)
