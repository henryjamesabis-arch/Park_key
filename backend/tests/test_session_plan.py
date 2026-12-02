from app.session_plan import plan_session

DAY = 86400
BASE = dict(remember_days=3, normal_minutes=720)


def test_remember_is_exactly_three_days():
    p = plan_session(code_verified=True, remember_ticked=True, now_sec=1000, **BASE)
    assert p.access_seconds == 3 * DAY and p.new_trust is True


def test_without_remember_session_is_short_and_not_trusted():
    p = plan_session(code_verified=True, remember_ticked=False, now_sec=1000, **BASE)
    assert p.access_seconds == 720 * 60 and p.new_trust is False


def test_logging_in_again_does_not_extend_the_window():
    trust_exp = 1000 + 3 * DAY
    p = plan_session(code_verified=False, remember_ticked=True, now_sec=1000 + 2 * DAY, trust_exp_sec=trust_exp, **BASE)
    assert p.access_seconds == DAY and p.new_trust is False  # only the remaining day


def test_session_never_outlives_window():
    p = plan_session(code_verified=False, remember_ticked=False, now_sec=1000, trust_exp_sec=1000 + 60, **BASE)
    assert p.access_seconds == 60


def test_expired_device_needs_a_new_code():
    p = plan_session(code_verified=False, remember_ticked=True, now_sec=5000, trust_exp_sec=4000, **BASE)
    assert p.access_seconds <= 0
