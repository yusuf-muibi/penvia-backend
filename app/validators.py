import re

EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
COMMON_PASSWORDS = {"password", "123456", "12345678", "qwerty", "abc123", "password1"}


def is_valid_email(email):
    return bool(email) and bool(EMAIL_RE.match(email))


def password_error(password, first_name=None, last_name=None, email=None):
    """Return a message describing why the password is weak, or None if it is fine."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must contain at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return "Password must contain at least one number."
    if password.lower() in COMMON_PASSWORDS:
        return "Password is too common. Please choose a stronger password."
    lowered = password.lower()
    if first_name and first_name.lower() in lowered:
        return "Password must not contain your first name."
    if last_name and last_name.lower() in lowered:
        return "Password must not contain your last name."
    if email and email.split("@")[0].lower() in lowered:
        return "Password must not contain part of your email."
    return None
