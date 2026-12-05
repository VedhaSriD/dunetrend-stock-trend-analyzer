from analysis.patterns import PATTERN_REGISTRY, PatternDetector


def idx(hits):
    return [h.index for h in hits]


def test_at_least_eleven_pattern_families():
    assert len(PATTERN_REGISTRY) >= 11


def test_golden_and_death_cross(make):
    golden = PatternDetector(make([5, 4, 3, 2, 1, 2, 3, 4, 5]))
    assert idx(golden.golden_cross(fast=2, slow=3)) == [6]
    assert golden.death_cross(fast=2, slow=3) == []
    death = PatternDetector(make([1, 2, 3, 4, 5, 4, 3, 2, 1]))
    assert idx(death.death_cross(fast=2, slow=3)) == [6]
    assert death.golden_cross(fast=2, slow=3) == []


def test_big_moves(make):
    d = PatternDetector(make([100, 104, 104, 100]))
    assert idx(d.big_up_day(0.03)) == [1]
    assert idx(d.big_drop_day(0.03)) == [3]


def test_gaps(make):
    up = PatternDetector(make([100, 100, 100], opens=[100, 103, 100]))
    assert idx(up.gap_up(0.02)) == [1] and up.gap_down(0.02) == []
    down = PatternDetector(make([100, 100, 100], opens=[100, 97, 100]))
    assert idx(down.gap_down(0.02)) == [1] and down.gap_up(0.02) == []


def test_breakout_breakdown(make):
    assert idx(PatternDetector(make([1, 2, 3, 2, 5, 4])).breakout(window=3)) == [4]
    assert idx(PatternDetector(make([5, 4, 3, 4, 1])).breakdown(window=3)) == [4]


def test_volume_spike(make):
    d = PatternDetector(make([1, 1, 1, 1, 1], vols=[10, 10, 10, 50, 10]))
    assert idx(d.volume_spike(window=3, mult=2)) == [3]


def test_rsi_patterns(make):
    falling = PatternDetector(make([float(x) for x in range(40, 10, -1)]))
    rising = PatternDetector(make([float(x) for x in range(10, 40)]))
    assert falling.rsi_oversold() and not falling.rsi_overbought()
    assert rising.rsi_overbought() and not rising.rsi_oversold()
    assert min(idx(falling.rsi_oversold())) == 14  # first valid RSI value


def test_winning_streak_flags_first_completion_only(make):
    d = PatternDetector(make([1, 2, 3, 4, 5, 4]))
    assert idx(d.winning_streak(length=3)) == [3]


def test_v_reversal(make):
    d = PatternDetector(make([100, 98, 96, 94, 97, 97.5]))
    assert idx(d.v_reversal(down_days=3, up_threshold=0.02)) == [4]


def test_52w_touch(make):
    assert idx(PatternDetector(make([1, 2, 3, 2, 4])).high_52w_touch(window=3)) == [2, 4]
    assert idx(PatternDetector(make([5, 4, 3, 4, 2])).low_52w_touch(window=3)) == [2, 4]


def test_hit_fields(make):
    h = PatternDetector(make([100, 104, 104, 100])).big_up_day(0.03)[0]
    assert (h.pattern, h.index, h.price) == ("big_up_day", 1, 104)
    assert h.date == make([100, 104]).dates()[1]


def test_all_hits_summary_and_latest(make):
    d = PatternDetector(make([100 + (i % 7) * 3 - i * 0.2 for i in range(90)]))
    all_hits = d.all_hits()
    assert set(all_hits) == set(PATTERN_REGISTRY)
    summary = PatternDetector.summary(all_hits)
    assert set(summary) == {i.label for i in PATTERN_REGISTRY.values()}
    assert all(isinstance(v, int) for v in summary.values())
    latest = d.latest_hits(5)
    assert [h.index for h in latest] == sorted([h.index for h in latest], reverse=True)


def test_every_detector_source_is_a_comprehension():
    for name in PATTERN_REGISTRY:
        src = PatternDetector.get_source(name)
        assert src.startswith("def ") and " for " in src and "[" in src, name
