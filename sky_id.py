import secrets
import string

def generate_sky_id():
    characters = string.ascii_uppercase + string.digits
    unique_code = ''.join(secrets.choice(characters) for _ in range(8))
    return "SKY-" + unique_code