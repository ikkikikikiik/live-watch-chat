import json
import shutil
import subprocess as sp

def agy_authenticated():
    result = sp.run([shutil.which('agy') or 'agy', 'models'], capture_output=True, encoding="utf-8", errors="replace", timeout=10)
    combined = (result.stdout + '\n' + result.stderr).lower()
    if result.returncode != 0 or 'please sign in' in combined or 'authentication required' in combined:
        return False
    return True


def generate(args, folder, frames, prompt, allow_search=False):
    cmd = [
        shutil.which('agy') or 'agy',
        '--print', prompt,
        '--output-format', 'json',
        '--disable-slash-commands',
        '--print-timeout', '45s',
    ]
    if args.model:
        cmd.extend(['--model', args.model])
    if args.effort:
        cmd.extend(['--effort', args.effort])
    result = sp.run(cmd, cwd=folder, capture_output=True, encoding="utf-8", errors="replace", timeout=55)
    raw = result.stdout.strip()
    if not raw:
        err = result.stderr.strip() or 'Antigravity 未回覆，請確認 agy 登入或用量'
        raise RuntimeError(err)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or raw)
        response_text = raw
    else:
        if isinstance(payload, list) or (isinstance(payload, dict) and 'comments' in payload):
            return raw
        if not isinstance(payload, dict):
            raise RuntimeError('無效的 agy 回覆')
        if payload.get('status') != 'SUCCESS':
            err = payload.get('error') or result.stderr.strip() or 'Antigravity 生成失敗'
            raise RuntimeError(err)
        response_text = payload.get('response') or ''
        if isinstance(response_text, (list, dict)):
            return json.dumps(response_text, ensure_ascii=False)
    if not response_text.strip():
        raise RuntimeError('Antigravity 未回覆，請確認 agy 登入或用量')
    return response_text

DEFAULT_MODEL = 'gemini-helium-low'
DEFAULT_EFFORT = 'low'
def instructions(frames, allow_search=False):
    base = '只讀取目前工作目錄中這些節目截圖：' + '、'.join(f.name for f in frames) + '。'
    if allow_search:
        return base + '若真人提問涉及畫面未顯示的即時資訊或背景（如比賽場地、現場氣溫、藝人或選手資料、規則等），可用網頁搜尋快速查一次再用自然口語簡短回答，不要貼網址或劇透後續結果；一般閒聊不必搜尋。禁止執行指令或寫檔。'
    return base + '禁止執行指令、寫檔或搜尋。'


def check():
    if not agy_authenticated():
        raise RuntimeError('請先在終端機執行 agy 完成登入。')
