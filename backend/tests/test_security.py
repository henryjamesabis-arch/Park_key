import time

import jwt

from app import security as s
from app.config import settings


def test_password_hash_and_verify():
    h = s.hash_password("Passw0rd123")
    assert h != "Passw0rd123" and s.verify_password("Passw0rd123", h)
    assert not s.verify_password("wrong", h)
    assert not s.verify_password("x", "not-a-hash")


def test_password_rules():
    assert s.valid_password("abcdef12")
    assert not s.valid_password("short1")
    assert not s.valid_password("allletters")
    assert not s.valid_password("12345678")


def test_code_hash_is_stored_not_the_code():
    assert s.hash_code("a@b.com", "123456") != "123456"
    assert s.hash_code("a@b.com", "123456") == s.hash_code("a@b.com", "123456")
    assert s.hash_code("a@b.com", "123456") != s.hash_code("c@d.com", "123456")


def test_token_types_are_not_interchangeable():
    tok, _ = s.make_token(7, "access", 60)
    assert s.read_token(tok, "access") == 7
    assert s.read_token(tok, "trust") is None
    assert s.read_token(tok + "x", "access") is None


def test_expired_token_is_rejected():
    old = jwt.encode({"sub": "7", "typ": "access", "exp": int(time.time()) - 5}, settings.SECRET_KEY, algorithm="HS256")
    assert s.read_token(old, "access") is None


def test_trust_token_dies_when_password_changes():
    stamp = s.password_stamp("hash-one")
    tok, _ = s.make_token(7, "trust", 60, pv=stamp)
    assert s.read_token(tok, "trust", pv=stamp) == 7
    assert s.read_token(tok, "trust", pv=s.password_stamp("hash-two")) is None


def test_mask_email():
    assert s.mask_email("henry@gmail.com").endswith("@gmail.com")
    assert "henry" not in s.mask_email("henry@gmail.com")
