from app.codes import generate_code, ALPHABET, CODE_LENGTH

def test_code_length():
    code = generate_code()
    assert len(code) == CODE_LENGTH

def test_valid_characters():
    code = generate_code()
    assert all(c in ALPHABET for c in code)

def test_code_randomness():
    codes = {generate_code() for _ in range(100)}
    assert len(codes) > 1

