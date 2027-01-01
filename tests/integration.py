"""Run after build.py. Uses installed Whisper packages, synthetic media and fake model responses."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request as http
import zipfile
from unittest.mock import Mock

root = Path(__file__).resolve().parents[2]
if len(sys.argv) == 1:
    for cli in ('codex', 'agy'):
        subprocess.run([sys.executable, __file__, cli], check=True)
    sys.exit()

cli = sys.argv[1]
archive = root / ('live-watch-chat-agy.zip' if cli == 'agy' else 'live-watch-chat.zip')
tmp = tempfile.TemporaryDirectory()
with zipfile.ZipFile(archive) as z:
    z.extractall(tmp.name)
sys.path.insert(0, str(Path(tmp.name)/'live-watch-chat/scripts'))
sys.argv = ['chat', '--browser', '--model', 'test', '--effort', 'low']
import chat
from discussion import parse, targets, VIEWERS, RANDOM_KEY, color_for

assert len(VIEWERS) == 9 and RANDOM_KEY == '隨機路人'
assert targets(None) == []
assert targets({'role':'viewer','name':'阿澤'}) == ['阿澤']
assert targets({'role':'user','name':'你'}) == []
strangers = json.dumps([dict(name=RANDOM_KEY,text='漂亮！')]*3)
first,second = parse(strangers, [], None)
assert first[0] != second[0] and first[0] not in VIEWERS
guest = dict(id=9,name=first[0],role='viewer',text=first[1])
replying = dict(id=10,targets=targets(guest))
answer = parse(strangers, [guest], replying)[0]
assert answer[0] == guest['name'] and answer[2] == replying
assert color_for(answer[0]) == color_for(first[0])
if cli == 'agy':
    assert chat.provider.DEFAULT_MODEL == 'gemini-helium-low'
assert parse('[]', [], None) == []
assert parse('[{"name":"小夏","text":"hi","reply":999}]', [], None)[0][2] is None
try:
    parse('[{"name":"你","text":"foo"}]', [], None)
    raise AssertionError('accepted spoofed speaker')
except ValueError:
    pass

def fixture(args):
    raw = subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i',*args,'pipe:1'])
    return base64.b64encode(raw).decode()

image = fixture(['color=blue:s=320x180','-frames:v','1','-f','mjpeg'])
audio = fixture(['anullsrc=r=48000:cl=mono','-t','2','-c:a','libopus','-f','webm'])
fake = Mock()
chat.provider.sp = fake
def respond(rows):
    raw = json.dumps(rows)
    if cli == 'agy':
        raw = json.dumps({'status':'SUCCESS', 'response':raw})
    fake.run.return_value = Mock(returncode=0, stdout=raw)

server = chat.ThreadingHTTPServer(('127.0.0.1',0),chat.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'+chat.route
def post(path, payload, expected=200):
    try:
        with http.urlopen(url+path,json.dumps(payload).encode(),timeout=5) as res:
            assert res.status == expected
    except http.HTTPError as exc:
        assert exc.code == expected, exc

def wait_for(count):
    for _ in range(400):
        with http.urlopen(url+'/feed') as response:
            rows = json.load(response)['messages']
        if len(rows) == count:
            return rows
        time.sleep(.05)
    raise AssertionError(rows)

worker = threading.Thread(target=chat.broadcast,args=(tmp.name,),daemon=True)
worker.start()
try:
    post('/pace',{},404)
    post('/topic',{},404)
    for bad in ('', 'YmFk'):
        post('/media',dict(images=[image],audio=bad),422)
    post('/message',dict(text='test',reply=999),409)
    post('/closing',{},204)
    assert chat.closing_at is None
    assert not fake.run.called
    respond(dict(event='介紹遞迴',control={'id':1,'pace':'quiet'},comments=[dict(name='阿澤',text='終止條件很關鍵'),dict(name='小夏',text='不然會一直呼叫',reply='prev')]))
    post('/media',dict(images=[image]*3,audio=audio),204)
    rows = wait_for(2)
    assert rows[1]['quote'] is None
    post('/closing',{},204)
    assert chat.closing_at is not None
    wait_for(2)
    assert chat.closing_at is None
    cmd = fake.run.call_args.args[0]
    assert Path(cmd[0]).stem == cli and 'test' in cmd and 'low' in cmd
    assert cmd.count('-i') == 3 if cli == 'codex' else '2.jpg' in cmd[2]
    if cli=='codex':
        assert cmd[cmd.index('--web-search')+1]=='disabled'
    else:
        assert '禁止執行指令、寫檔或搜尋' in cmd[2]
    respond([dict(name='阿澤',text='終止條件！')])
    post('/message',dict(text='再說明一下？',reply=1))
    rows = wait_for(4)
    prompt = fake.run.call_args.kwargs['input'] if cli=='codex' else fake.run.call_args.args[0][2]
    assert '目前時間' in prompt and '網頁搜尋' in prompt
    if cli=='codex':
        cmd=fake.run.call_args.args[0]
        assert cmd[cmd.index('--web-search')+1]=='live'
    assert '介紹遞迴' in prompt and '最新真人留言 id=3' in prompt
    assert rows[2]['quote']['name']=='阿澤'
    assert rows[3]['name']=='阿澤' and rows[3]['quote']['id']==3
    assert chat.rhythm.mode=='auto'
    post('/pause',{},204)
    post('/message',dict(text='再說說',reply=1))
    time.sleep(.7)
    assert fake.run.call_count==2
    respond([dict(name='阿澤',text='再聽一下')])
    post('/media',dict(images=[image],audio=audio),204)
    assert wait_for(6)[-1]['quote']['id']==5
    assert fake.run.call_count==3
    for message, action, mode, topic in [
        ('這邊很嚴肅 安靜一點',{'pace':'quiet'},'quiet',''),
        ('他剛剛叫大家安靜，笑死',None,'quiet',''),
        ('嗨起來！',{'pace':'lively'},'lively',''),
        ('我想專心看這段',{'pause_seconds':90},'lively',''),
        ('好啦繼續聊，想聽不同選擇的代價',{'pause_seconds':0,'topic':'不同選擇的代價'},'lively','不同選擇的代價'),
        ('恢復自動，話題隨意',{'pace':'auto','topic':''},'auto','')]:
        mid=chat.next_message_id
        count=fake.run.call_count
        respond(dict(control=dict(id=mid,**action) if action else None,comments=[dict(name='阿澤',text='收到')]))
        post('/message',dict(text=message))
        rows=wait_for(mid+1)
        assert rows[-2].get('applied')==action
        assert chat.rhythm.mode==mode and chat.topic==topic and fake.run.call_count==count+1
        if action and action.get('pause_seconds'):
            post('/media',dict(images=[image],audio=audio),204)
            time.sleep(.45)
            assert fake.run.call_count==count+1
    chat.rhythm.limit=fake.run.call_count
    post('/message',dict(text='等待額度'))
    post('/media',dict(images=[image],audio=audio),204)
    time.sleep(.6)
    with http.urlopen(url+'/feed') as response:
        feed=json.load(response)
        assert feed['stats']['queued']==1 and feed['stats']['calls']==chat.rhythm.limit
        assert '上限' in feed['status']
    assert fake.run.call_count==chat.rhythm.limit
    print(cli, 'PASS')
finally:
    post('',{},204)
    worker.join(3)
    server.shutdown()
    server.server_close()
    tmp.cleanup()
