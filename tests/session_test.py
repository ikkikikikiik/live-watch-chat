from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'common/scripts'))
from session import Memory, Rhythm, unpack, topic_prompt

mem=Memory()
for i in range(600):
    mem.remember(str(i), '起點在北門' if i==41 else f'測試片段{i}', None, [])
rows=mem.recall('起點在哪裡')
assert len(rows)<=14 and any('北門' in line for _,line in rows)
assert rows[0][0]=='0' and rows[-1][0]=='599'
assert not Memory().recall('起點')
assert unpack('{"event":"第一段","comments":[]}')==('第一段','[]',{})
assert unpack('[]')==('','[]',{})
assert '轉場' in topic_prompt('多聊轉場') and '轉場' not in topic_prompt('')
r=Rhythm('auto',2)
assert r.start(0,False)
r.observe(0,False,0)
assert not r.due(10) and r.frames==3
r.observe(40,False,.1)
assert r.due(10) and r.frames==2
r.mode='quiet'
assert not r.due(10)
assert r.start(10,True)
assert not r.start(11,True) and r.wait(11)==3589 and r.total==2
assert r.start(3600,True) and r.total==3
r.mode='lively'
assert r.due(20)
from session import validate_control
user={'id':5}
for bad in [None, [], {'id':4,'pace':'quiet'}, {'id':5,'pace':'stop'}, {'id':5,'topic':'字'*121},
            {'id':5,'pause_seconds':True}, {'id':5,'pause_seconds':3601}, {'id':5,'pace':'quiet','stop':True}]:
    assert not validate_control(bad,user)
assert not validate_control({'id':5,'pace':'quiet'},None)
assert validate_control({'id':5,'pace':'quiet','topic':''},user)=={'pace':'quiet','topic':''}
r.apply({'pause_seconds':90},4000)
assert not r.due(4089) and r.due(4090)
r.apply({'pause_seconds':0},4020)
assert r.due(4020)
print('Session tests PASS')
