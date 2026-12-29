"""Timers that Windows itself rings. The first test runs everywhere, the others only on Windows."""
import sys, time, pytest, alarm as A
def test_words_are_safe():
    import xml.dom.minidom as D
    d = D.parseString(A.xml('Mac & "Cheese" <b>, step 2')); assert d.getElementsByTagName('text')[1].firstChild.data == 'Mac & "Cheese" <b>, step 2' and d.documentElement.getAttribute('scenario') == 'alarm' and len(A.short('a' * 28)) == 15
    if sys.platform != 'win32': assert A.put('x' * 28, 'Pie', time.time() * 1000 + 60000) == {'on': False}
@pytest.mark.skipif(sys.platform != 'win32', reason='needs Windows')
def test_windows_takes_it():
    A.register(); at = time.time() * 1000 + 3600_000; d = A.run(A.SET, {'id': 'pie1', 'xml': A.xml('Pie & "tea"'), 'at': int(at)}); print(d); assert d['waiting'] == ['pie1']
    d = A.run(A.SET, {'id': 'pie1', 'xml': A.xml('Pie'), 'at': int(at) + 60000}); assert d['waiting'] == ['pie1']          # changing one does not make two
    A.run(A.SET, {'id': 'soup', 'xml': A.xml('Soup'), 'at': int(at)}); assert A.stop('pie1')['waiting'] == ['soup'] and A.stop('soup')['waiting'] == []
@pytest.mark.skipif(sys.platform != 'win32', reason='needs Windows')
def test_windows_rings_with_nothing_open(monkeypatch):
    monkeypatch.setattr(A, 'ID', 'RecipeBox.Test%d' % time.time())       # an app that Windows has never heard of, as on someone's first timer
    r = A.put('ring' * 7, 'Tea', time.time() * 1000 + 9000); print(r); assert r['on'], r
    time.sleep(14); d = A.run(r"""[Console]::Out.Write((ConvertTo-Json -Compress @{waiting=@($n.GetScheduledToastNotifications()|%{$_.Id});shown=@([Windows.UI.Notifications.ToastNotificationManager]::History.GetHistory($q.app)).Count}))""", {'id': 'other'}); assert d['waiting'] == [] and d['shown'] >= 1, d
@pytest.mark.skipif(sys.platform != 'win32', reason='needs Windows')
def test_turned_off_in_windows():
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Notifications\Settings' + '\\' + A.ID) as k:
        winreg.SetValueEx(k, 'Enabled', 0, winreg.REG_DWORD, 0); assert not A.allowed() and not A.put('off1', 'Tea', time.time() * 1000 + 60000)['on']; A.stop('off1'); winreg.DeleteValue(k, 'Enabled'); assert A.allowed()
