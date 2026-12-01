"""Password rule for passwords set through the API or the CLI (spec D8)."""
from fhir_server.auth import policy


def test_password_rules():
    assert policy.check_password("ana", "short")
    assert policy.check_password("aaaaaaaaaa", "aaaaaaaaaa")
    assert policy.check_password("ana", "123456789")  # 9 characters
    assert policy.check_password("ana", "cukup-panjang-1") is None
    assert policy.check_password("ana", "1234567890") is None  # exactly 10
    assert policy.MIN_LENGTH == 10 and policy.MAX_FAILURES == 5
    assert policy.WINDOW.total_seconds() == 15 * 60
