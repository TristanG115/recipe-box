import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
os.environ['RECIPEBOX_DATA'] = tempfile.mkdtemp()
os.environ['RECIPEBOX_NOWINDOW'] = '1'
os.environ['RECIPEBOX_FEEDBACK_AT'] = 'http://127.0.0.1:9/feedback.json'
