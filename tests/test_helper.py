"""The settings of the helper at home: whoever reads them while they are saved gets the old ones or the new ones, never half of them."""
import importlib.util, json, os, threading, time, pytest
from test_web import ROOT
s = importlib.util.spec_from_file_location('helper', os.path.join(ROOT, 'family-server', 'home', 'recipebox-helper.py')); H = importlib.util.module_from_spec(s); s.loader.exec_module(H)
OLD, NEW = {'host': 'https://old.example', 'key': 'old-key', 'family': 'The Olds'}, {'host': 'https://new.example', 'key': 'new-key', 'family': 'The News'}
root = pytest.mark.skipif(not hasattr(os, 'geteuid') or os.geteuid() != 0, reason='only an administrator can give a file away')

@pytest.fixture
def place(tmp_path): d = tmp_path / 'state'; H.keep(OLD, str(d)); return d

def test_someone_reading_never_sees_half_of_it(place):
    f = place / 'settings.json'; t = threading.Thread(target=H.keep, args=(NEW, str(place)))
    with f.open() as r: t.start(); time.sleep(.4); assert json.load(r) == OLD            # Windows cannot replace a file that is open, so there the save waits for this
    t.join(10); assert json.loads(f.read_text()) == NEW and os.listdir(place) == ['settings.json']

def test_a_save_that_fails_leaves_the_old_settings(place, monkeypatch):
    def full(*a): raise OSError(28, 'No space left on device')
    monkeypatch.setattr(H.os, 'fsync', full)
    with pytest.raises(OSError): H.keep(NEW, str(place))
    assert json.loads((place / 'settings.json').read_text()) == OLD and os.listdir(place) == ['settings.json']

@pytest.mark.skipif(os.name == 'nt', reason='Windows has no such permissions')
def test_only_the_owner_can_read_them(place):
    f = place / 'settings.json'; f.chmod(0o644); H.keep(NEW, str(place)); assert f.stat().st_mode & 0o777 == 0o600

@root
def test_set_up_again_the_service_can_still_read_them(place):
    """The service runs as its own user, who owns the folder. Setting it up again is done by root."""
    f = place / 'settings.json'
    for p in (place, f): os.chown(p, 61234, 61235)
    H.keep(NEW, str(place)); assert (f.stat().st_uid, f.stat().st_gid) == (61234, 61235)
