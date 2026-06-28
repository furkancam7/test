from bubble_shooter.control.cooldown import Cooldown


def test_initial_can_fire():
    assert Cooldown(0.5).can_fire()


def test_blocks_after_trigger():
    cd = Cooldown(0.5)
    cd.trigger()
    assert not cd.can_fire()


def test_unlocks_after_period():
    cd = Cooldown(0.5)
    cd.trigger()
    cd.update(0.6)
    assert cd.can_fire()


def test_partial_updates_keep_locked():
    cd = Cooldown(0.5)
    cd.trigger()
    cd.update(0.3)
    assert not cd.can_fire()
    cd.update(0.3)
    assert cd.can_fire()


def test_remaining_property():
    cd = Cooldown(0.5)
    cd.trigger()
    assert abs(cd.remaining - 0.5) < 1e-6
    cd.update(0.2)
    assert abs(cd.remaining - 0.3) < 1e-6