"""Test riêng cho Bonus B1 (StickyRouter)."""

from lab.canary import StickyRouter


def _find_session(router: StickyRouter, low: int, high: int, start: int = 0) -> str:
    i = start
    while True:
        sid = f"sess-{i}"
        if low <= router.bucket(sid) < high:
            return sid
        i += 1


def test_sticky_session_survives_percent_increase():
    router = StickyRouter(salt="test-b1")
    mid_sid = _find_session(router, 5, 25)
    low_sid = _find_session(router, 0, 5)

    router.set_percent(5)
    assert router.assign(mid_sid) == "stable"
    assert router.assign(low_sid) == "canary"

    # Tăng tỉ lệ 5% -> 25%: mid_sid đang mở vẫn phải giữ "stable"
    router.set_percent(25)
    assert router.assign(mid_sid) == "stable"

    # Giảm tỉ lệ 25% -> 0%: low_sid đang mở vẫn phải giữ "canary"
    router.set_percent(0)
    assert router.assign(low_sid) == "canary"


def test_abort_routes_new_to_stable_and_returns_sorted_canary_sessions():
    router = StickyRouter(salt="test-b1")
    router.set_percent(50)
    c1 = _find_session(router, 0, 50, start=0)
    c2 = _find_session(router, 0, 50, start=100)
    s1 = _find_session(router, 50, 100, start=0)

    assert router.assign(c1) == "canary"
    assert router.assign(c2) == "canary"
    assert router.assign(s1) == "stable"

    to_drain = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert to_drain == sorted([c1, c2])

    # Session đang mở vẫn giữ cohort cũ để drain có kiểm soát
    assert router.assign(c1) == "canary"
    # Session mới (kể cả bucket nhỏ) phải vào stable
    new_low = _find_session(router, 0, 5, start=500)
    assert router.assign(new_low) == "stable"


def test_end_session_releases_assignment():
    router = StickyRouter(salt="test-b1")
    sid = _find_session(router, 5, 25)
    router.set_percent(5)
    assert router.assign(sid) == "stable"

    router.end_session(sid)
    router.set_percent(25)
    assert router.assign(sid) == "canary"
