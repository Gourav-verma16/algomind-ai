class ValidationError(ValueError):
    """Bad user input. The message is safe to show to the user."""


def require_int(value, name, minimum, maximum):
    # bool is a subclass of int, so it has to be rejected explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{name} must be a whole number.")
    if not minimum <= value <= maximum:
        raise ValidationError(
            f"{name} must be between {minimum} and {maximum}."
        )
    return value


def require_choice(value, name, choices):
    if not isinstance(value, str) or value not in choices:
        raise ValidationError(f"{name} must be one of: {', '.join(choices)}.")
    return value
