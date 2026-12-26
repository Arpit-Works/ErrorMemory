import pytest

from app.core.masking import mask


@pytest.mark.parametrize("sample", [
    "password=Fake&Another",
    "DB_PASSWORD='Fake value'",
    "DB_PASS=Fake",
    "ip:2001:db8::1",
    'password="Fake \\"quote\\""',
    'password="Fake unterminated',
    '{"access_token": "Fake", "refreshToken": "Fake"}',
    "api_key=Fake X-API-Key: Fake",
    "Authorization: Bearer Fake",
    "authorization: Basic Fake",
    "Bearer Fake",
    "eyJFake.eyJFake.Fake",
    "AWS_SECRET_ACCESS_KEY=Fake SECRET_KEY=Fake",
    "client_secret=Fake GITHUB_TOKEN=Fake",
    "postgresql://Fake:Fake@db.invalid/demo",
    "Cookie: sid=Fake; session=Fake",
    "--password Fake",
    "sk-Fake123 ghp_Fake123",
    "alice+Fake@example.invalid",
    "192.0.2.14",
    "[2001:db8::ab]:443",
    "::ffff:192.0.2.14",
    "::1",
])
def test_sensitive_values(sample):
    result = mask(sample)
    assert result != sample
    for private in ("Fake", "Another", "192.0.2.14", "2001:db8", "::1", "example.invalid"):
        assert private not in result


def test_aliases_and_newlines():
    sample = "a@demo.invalid 192.0.2.1\r\n\nb@demo.invalid 192.0.2.2\ra@demo.invalid 192.0.2.1\n"
    assert mask(sample) == "[EMAIL_1] [IP_1]\r\n\n[EMAIL_2] [IP_2]\r[EMAIL_1] [IP_1]\n"
    assert mask("b@demo.invalid") == "[EMAIL_1]"


def test_context_preserved():
    line = "10:01:02 ERROR db request_id=demo-123 password authentication failed"
    assert mask(line) == line
    assert mask("password=fake token=fake") == "password=[PASSWORD] token=[TOKEN]"


def test_private_key_block():
    sample = "-----BEGIN RSA PRIVATE KEY-----\nFake\n-----END RSA PRIVATE KEY-----\nnext"
    assert mask(sample) == "[PRIVATE_KEY]\n" * 3 + "next"
    assert mask("-----BEGIN PRIVATE KEY-----\nFake\n") == "[PRIVATE_KEY]\n" * 2

