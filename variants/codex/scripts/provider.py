import json
import shutil
import subprocess as sp

def generate(args, folder, frames, prompt, allow_search=False):
    cmd = [shutil.which('codex') or 'codex','exec','--ephemeral','--ignore-user-config','--skip-git-repo-check',
           '--no-subagents','--web-search','live' if allow_search else 'disabled','-s','read-only','-C',folder]
    if args.model:
        cmd.extend(['--model', args.model])
    if args.effort:
        cmd.extend(['--effort', args.effort])
    for frame in frames:
        cmd.extend(['-i', str(frame)])
    result = sp.run(cmd + ['-'], input=prompt, capture_output=True, encoding="utf-8", timeout=60 if allow_search else 45)
    if result.returncode or not result.stdout.strip():
        raise RuntimeError('Codex 未回覆，請確認模型、推理強度、登入或用量')
    return result.stdout

DEFAULT_EFFORT = None
def instructions(frames, allow_search=False):
    if allow_search:
        return '若真人提問涉及畫面未顯示的即時資訊或背景（如比賽場地、現場氣溫、藝人或選手資料、規則等），可用網頁搜尋快速查一次再用自然口語簡短回答，不要貼網址或劇透後續結果；一般閒聊不必搜尋。禁止執行指令或寫檔。'
    return '禁止使用工具、執行指令或搜尋。'


def check():
    if not shutil.which('codex'):
        raise RuntimeError('找不到 Codex CLI')
