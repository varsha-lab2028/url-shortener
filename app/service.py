import sqlite3 
from urllib.parse import urlsplit, urlunsplit
from app import db 
from app.codes import generate_code 

MAX_ATTEMPTS = 5

#normalizing the urls
def normalize_url(raw:str) -> str:
    raw = raw.strip()

    if any(c.isspace() or ord(c) < 32 for c in raw):
        raise ValueError("Invalid characters in the URL")
    if "\\" in raw:
        raise ValueError("Invalid brackets in the URL")

    parts = urlsplit(raw)

    if parts.scheme.lower() not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS are allowed")
    if not parts.hostname:
        raise ValueError("Missing hostname")
    if parts.username is not None or parts.password is not None:
        raise ValueError("Embedded credentials are not allowed")

    #validate the port number 
    port = parts.port

    return urlunsplit((
        parts.scheme.lower(), 
        parts.netloc.lower(),
        parts.path, 
        parts.query, 
        parts.fragment
    ))

#custom exception
class CodeGenerationError(Exception):
    pass

#shortening function
def shorten_url(url: str) -> tuple[str, bool]:
    normalized = normalize_url(url)

    #checking if the url passed already has an existing code or not
    existing_code = db.get_by_url(normalized)  
    if existing_code is not None:
        return existing_code["code"], False

    for i in range(MAX_ATTEMPTS):
        code = generate_code()

        #seeing if insertion into the database is possible
        try:
            db.insert_url(code, normalized)
            return code, True
        #if insertion doesnt occur
        except sqlite3.IntegrityError:

            #check for race condition
            existing_code = db.get_by_url(normalized)
            if existing_code is not None:
                return existing_code["code"], False

            #checking for a short code collision
            if db.get_by_code(code) is not None:
                continue

            #unexpected integrity error
            raise

    raise CodeGenerationError("Unable to generate a unique short code")