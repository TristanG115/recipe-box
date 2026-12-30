"""Kitchen timers on Windows. The alarm is handed to Windows itself, so it rings on time even if Recipe Box is closed.
It uses the same scheduled alarms that Windows' own Clock app uses."""
import base64, json, os, re, subprocess, sys
from xml.sax.saxutils import escape
from store import ALARMS
ID = ALARMS or 'TristanG115.RecipeBox'
SETUP = r"""$ErrorActionPreference='Stop'
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
[void][Windows.UI.Notifications.ScheduledToastNotification,Windows.UI.Notifications,ContentType=WindowsRuntime]
[void][Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom.XmlDocument,ContentType=WindowsRuntime]
$q=ConvertFrom-Json ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:RECIPEBOX_ALARM)))
$n=[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($q.app)
foreach($t in @($n.GetScheduledToastNotifications())){if($t.Id -eq $q.id){$n.RemoveFromSchedule($t)}}
"""
# Windows quietly drops alarms from an app it has never shown anything for, and then its Setting is empty. One hidden hello, taken away again, introduces the app.
SET = r"""if("$($n.Setting)" -eq ''){$h=New-Object Windows.Data.Xml.Dom.XmlDocument;$h.LoadXml('<toast><visual><binding template="ToastGeneric"><text>Recipe Box</text></binding></visual><audio silent="true"/></toast>')
$z=New-Object Windows.UI.Notifications.ToastNotification($h);$z.SuppressPopup=$true;$z.Tag='hello';$n.Show($z);Start-Sleep -Milliseconds 800;try{[Windows.UI.Notifications.ToastNotificationManager]::History.Clear($q.app)}catch{}}
$x=New-Object Windows.Data.Xml.Dom.XmlDocument;$x.LoadXml($q.xml)
$t=New-Object Windows.UI.Notifications.ScheduledToastNotification($x,[DateTimeOffset]::FromUnixTimeMilliseconds([long]$q.at));$t.Id=$q.id;$n.AddToSchedule($t)
[Console]::Out.Write((ConvertTo-Json -Compress @{on=("$($n.Setting)" -in 'Enabled','');setting="$($n.Setting)";waiting=@($n.GetScheduledToastNotifications()|%{$_.Id})}))"""
COUNT = r"""[Console]::Out.Write((ConvertTo-Json -Compress @{waiting=@($n.GetScheduledToastNotifications()|%{$_.Id})}))"""

def register(icon=''):
    """Gives the alarm its name and picture. Only for the person who is signed in. A copy from the Store already has both."""
    if ALARMS: return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Classes\AppUserModelId' + '\\' + ID) as k:
        winreg.SetValueEx(k, 'DisplayName', 0, winreg.REG_SZ, 'Recipe Box')
        if icon and os.path.exists(icon): winreg.SetValueEx(k, 'IconUri', 0, winreg.REG_SZ, icon)
def allowed():
    """Windows does not say whether it will show anything for an app that is new to it, so look at the two switches in its settings."""
    import winreg
    for key, name in ((r'Software\Microsoft\Windows\CurrentVersion\PushNotifications', 'ToastEnabled'), (r'Software\Microsoft\Windows\CurrentVersion\Notifications\Settings' + '\\' + ID, 'Enabled')):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
                if winreg.QueryValueEx(k, name)[0] == 0: return False
        except OSError: pass
    return True
def run(script, q):
    exe = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    p = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-EncodedCommand', base64.b64encode((SETUP + script).encode('utf-16-le')).decode()], capture_output=True, timeout=25,
        env={**os.environ, 'RECIPEBOX_ALARM': base64.b64encode(json.dumps({'app': ID, **q}).encode()).decode()}, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if p.returncode: raise ValueError('Windows could not set the alarm. ' + ' '.join(re.findall(r'<S S="Error">(.*?)</S>', p.stderr.decode('utf-8', 'replace')))[:300])
    return json.loads(p.stdout.decode('utf-8', 'replace') or '{}')
def short(id): return re.sub(r'\W', '', str(id))[:15]              # Windows refuses 16
def xml(label):
    return f'<toast scenario="alarm" duration="long"><visual><binding template="ToastGeneric"><text>Time is up</text><text>{escape(str(label)[:120])}</text></binding></visual><audio src="ms-winsoundevent:Notification.Looping.Alarm" loop="true"/><actions><action activationType="system" arguments="snooze" hint-inputId="" content=""/><action activationType="system" arguments="dismiss" content="Stop"/></actions></toast>'
def put(id, label, at, icon=''):
    """Returns whether Windows will really show it. People can turn off notifications for an app, or for everything."""
    if sys.platform != 'win32': return {'on': False}
    try: register(icon); d = run(SET, {'id': short(id), 'xml': re.sub(r'[\x00-\x08\x0b-\x1f]', ' ', xml(label)), 'at': int(at)}); return {'on': bool(d.get('on')) and allowed() and short(id) in d.get('waiting', []), 'why': d.get('setting', '')}
    except (OSError, ValueError, subprocess.SubprocessError) as e: return {'on': False, 'why': str(e)[:400]}
def stop(id):
    if sys.platform != 'win32': return {}
    try: return run(COUNT, {'id': short(id)})
    except (OSError, ValueError, subprocess.SubprocessError): return {}
