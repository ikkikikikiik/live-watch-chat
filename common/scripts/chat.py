import argparse
import base64
import io
import provider
from discussion import color_for, context, parse, quote, targets
import webbrowser
import collections
from session import Memory, Rhythm, MODES, topic_prompt, unpack
import json
from pathlib import Path
import re
import secrets
import subprocess as sp
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

parser = argparse.ArgumentParser()
parser.add_argument('--browser', action='store_true', help='Capture via browser sharing')
parser.add_argument('--window', help='Hyprland player address')
parser.add_argument('--title', help='Exact current player title')
parser.add_argument('--stream', type=int, help='PulseAudio sink input index')
parser.add_argument('--program', default='正在播放的影片')
parser.add_argument('--minutes', type=int, default=120)
parser.add_argument('--model', {{MODEL_DEFAULT}}help='{{LABEL}} model for viewer comments and replies')
parser.add_argument('--effort', default=provider.DEFAULT_EFFORT, help='{{LABEL}} reasoning effort for the selected model')
parser.add_argument('--focus', '--topic', dest='topic', default='', help='Optional discussion focus (up to 120 characters)')
parser.add_argument('--language', default='auto', help='Whisper language code, e.g. ja, en, zh or auto')
parser.add_argument('--pace', choices=MODES, default='auto')
parser.add_argument('--max-calls-per-hour', type=int, default=0, help='Rolling 60-minute cap, 0 for unlimited')
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
if not args.browser and (not args.window or not args.title or args.stream is None):
    parser.error('Use --browser or supply --window, --title and --stream')
if args.max_calls_per_hour < 0:
    parser.error('max-calls-per-hour must be non-negative')
if args.minutes <= 0:
    parser.error('minutes must be positive')

root = Path.home() / '.local/share/live-watch-chat'
sys.path.insert(0, str(root / f'packages-{sys.implementation.cache_tag}'))
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.tokenizer import _LANGUAGE_CODES
if args.language != 'auto' and args.language not in _LANGUAGE_CODES:
    parser.error('請使用 Whisper 支援的語言代碼，例如 ja、en、zh 或 auto')
import av

USER_NAME = '你'
USER_COLOR = '#7dd3fc'
MAX_USER_MESSAGE_LEN = 300
CHAT_TITLE = '實況聊天室 ｜ {{LABEL}}'
CLOSE_GRACE_SECONDS = 3.0

page = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
if args.browser:
    share = Path(__file__).with_name('share.html').read_text(encoding='utf-8')
    page = page.replace('</header>', '</header>' + share)
state_lock = threading.Lock()
wake_cond = threading.Condition(state_lock)
messages = collections.deque(maxlen=150)
rhythm = Rhythm(args.pace, args.max_calls_per_hour)
memory = Memory()
topic = args.topic.strip()
if topic == 'auto':
    topic = ''
if len(topic) > 120:
    parser.error('討論方向最多 120 字')
detected = '—'
pending_media = collections.deque(maxlen=1)
pending_user = collections.deque()
generation = 0
last_media = 0.0
ever_media = False
closing_at = None


def pause_media(reason):
    global generation, last_media, status, detected
    with wake_cond:
        generation += 1
        last_media = 0.0
        pending_media.clear()
        detected = '—'
        rhythm.last_auto = None
        rhythm.activity = '等待影音'
        rhythm.frames = 3
        status = reason


def enqueue_media(images, samples, source=None):
    global last_media, ever_media
    with wake_cond:
        if source is not None and source != generation:
            return
        last_media = time.monotonic()
        ever_media = True
        if pending_media:
            rhythm.skipped += 1
        pending_media.append((generation, last_media, time.strftime('%H:%M:%S'), images, samples))
        wake_cond.notify_all()


def current(epoch):
    return epoch == generation and time.monotonic() - last_media < 20 and not stop.is_set()


next_message_id = 1
status = '請選擇節目分頁' if args.browser else '正在同步影音'
route = '/' + secrets.token_hex(16)
stop = threading.Event()


def _add_message_locked(role, text, name=USER_NAME, reply=None):
    global next_message_id
    color = USER_COLOR if role == 'user' else color_for(name)
    item = {
        'id': next_message_id,
        'stamp': time.strftime('%H:%M:%S'),
        'role': role,
        'name': name,
        'color': color,
        'text': text,
        'quote': quote(reply) if reply else None,
    }
    next_message_id += 1
    messages.append(item)
    return item


def add_comments_locked(lines):
    previous = None
    for name, text, reply in lines:
        if reply == 'prev':
            reply = previous
        previous = _add_message_locked('viewer', text, name, reply)


def set_status(text, only_if_idle=False):
    global status
    with state_lock:
        if only_if_idle and status in ('觀眾回覆中…', '聊天室接話中'):
            return
        status = text


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global closing_at
        if self.path == route:
            with state_lock:
                closing_at = None
            body = page.encode()
            mime = 'text/html'
        elif self.path == route + '/feed':
            with state_lock:
                closing_at = None
                wait = rhythm.wait(time.monotonic())
                payload = {'status': status, 'messages': list(messages),
                           'stats': dict(topic=topic, paused=rhythm.remaining(time.monotonic()), language=detected, pace=rhythm.mode, frames=rhythm.frames, activity=rhythm.activity,
                                         model=args.model or '{{LABEL}} 預設', delay=rhythm.delay,
                                         calls=rhythm.total, hour=len(rhythm.calls), limit=rhythm.limit,
                                         skipped=rhythm.skipped, events=len(memory.events), queued=len(pending_user))}
                if wait and last_media:
                    payload['status'] = f'已達每小時上限，約 {int(wait)+1} 秒後可再呼叫'
            body = json.dumps(payload, ensure_ascii=False).encode()
            mime = 'application/json'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def receive_media(self):
        source = generation
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 8_000_000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            images = [base64.b64decode(x, validate=True) for x in data['images']]
            if not 1 <= len(images) <= 3 or not all(x.startswith(b'\xff\xd8') for x in images):
                raise ValueError
            audio = base64.b64decode(data.get('audio', ''), validate=True)
        except (ValueError, KeyError, TypeError):
            pause_media('影音資料格式錯誤，請重新分享')
            return self.send_error(400)
        try:
            samples = decode_share(audio)
            if not samples.size:
                raise ValueError
        except (ValueError, OSError, IndexError, av.error.FFmpegError, EOFError):
            pause_media('未收到有效音訊，請重新分享節目分頁')
            return self.send_error(422)
        enqueue_media(images, samples, source)
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        global closing_at
        if self.path == route + '/closing':
            with state_lock:
                if not args.browser or ever_media:
                    closing_at = time.monotonic()
            self.send_response(204)
            self.end_headers()
            return
        if args.browser and self.path == route + '/pause':
            pause_media('影音中斷，請重新分享並勾選分頁音訊')
            self.send_response(204)
            self.end_headers()
            return
        if args.browser and self.path == route + '/media':
            return self.receive_media()
        if self.path == route:
            self.send_response(204)
            self.end_headers()
            stop.set()
            with wake_cond:
                wake_cond.notify_all()
            return
        if self.path == route + '/message':
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                return self.send_error(400)
            if length <= 0 or length > 4096:
                return self.send_error(400)
            try:
                data = json.loads(self.rfile.read(length).decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self.send_error(400)
            raw_text = data.get('text') if isinstance(data, dict) else None
            if not isinstance(raw_text, str):
                return self.send_error(400)
            text = re.sub(r'\s+', ' ', raw_text).strip()[:MAX_USER_MESSAGE_LEN]
            if not text:
                return self.send_error(400)
            with wake_cond:
                if len(pending_user) >= 10:
                    return self.send_error(429)
                ref = data.get('reply')
                reply = None
                if ref is not None:
                    if type(ref) is not int:
                        return self.send_error(400)
                    reply = next((m for m in messages if m['id'] == ref), None)
                    if not reply:
                        return self.send_error(409)
                names = targets(reply)
                item = _add_message_locked('user', text, reply=reply)
                item['targets'] = names
                pending_user.append(item)
                snapshot = list(messages)
                wake_cond.notify_all()
            body = json.dumps({'messages': snapshot}, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        return self.send_error(404)

    def log_message(self, *args):
        pass


def query(*args):
    return json.loads(sp.check_output(args, timeout=3))


def player_region():
    clients = query('hyprctl', 'clients', '-j')
    player = next((c for c in clients if c['address'] == args.window), None)
    if not player:
        stop.set()
        with wake_cond:
            wake_cond.notify_all()
        return None
    if player['title'] != args.title or player['hidden'] or not player['mapped']:
        return None
    monitor = next((m for m in query('hyprctl', 'monitors', '-j')
                    if m['id'] == player['monitor']), None)
    workspace = player['workspace']['id']
    if not monitor or monitor['activeWorkspace']['id'] != workspace or monitor['specialWorkspace'].get('name'):
        return None
    x, y = player['at']
    width, height = player['size']
    for client in clients:
        if client == player or client['hidden'] or not client['mapped']:
            continue
        if client['workspace']['id'] != workspace and not client.get('pinned'):
            continue
        left, top = client['at']
        w, h = client['size']
        if left < x + width and top < y + height and left + w > x and top + h > y:
            return None
    return f'{x},{y} {width}x{height}'


def browser_stream():
    streams = query('pactl', '-f', 'json', 'list', 'sink-inputs')
    return next((s for s in streams if s['index'] == args.stream
                 and not s.get('corked') and s['properties'].get('application.name') == 'Brave'), None)


def report(folder, frames, transcript, previous, user):
    with state_lock:
        unanswered = {m['id'] for m in pending_user}
        if user:
            unanswered.add(user['id'])
        recent = [m for m in list(messages)[-18:] if m['id'] not in unanswered]
    query = transcript
    if user:
        query += user['text'] + (user.get('quote') or {}).get('text', '')
    memories = memory.recall(query)
    allow_search = bool(user)
    now_line = f'目前時間：{time.strftime("%Y-%m-%d %H:%M")}\n' if allow_search else ''
    prompt = f"""{provider.instructions(frames, allow_search=allow_search)}
{now_line}一群台灣網友正在實況聊天室一起看「{args.program}」。用道地台灣口語聊天（例如主播、球評、超重、超嗨），避免中國大陸用語（如解說、挺沉、熱到不行、破門等書面腔）與翻譯腔。不論原片語言和產地，依內容自然調整語氣。
{topic_prompt(topic)}
像真人看實況一樣直覺反應，禁止看圖報位腔——少說「畫面拉近」「鏡頭拍到」「左下角」「右上角」「記分板跳成」，也別一直「剛才…」「剛剛…」起手。只討論目前播出的內容，不劇透、不硬猜看不清的細節，不要把背景配色或模糊元素當事實。
遇到得分、翻盤、爆點或精彩瞬間，優先短句直覺反應（例如「進了！！」「漂亮」「太快了吧」「笑死」），不要每個人都冷靜寫兩段式作文。平淡時聊有感的點，避免逐格描述、逐句翻譯、輪流長篇科普或套路式一問一答；沒有好聊的就留白。
不編造個人經歷、事實或大眾反應，不引用歌詞，不複述敏感資訊，不重複舊留言。上一段語音只用來接續跨段內容，辨識可能出錯。
{rhythm.guidance()} 目前暫停自動發言剩餘 {rhythm.remaining(time.monotonic())} 秒。
{context(recent, user, memories)}
上一段語音辨識：{previous}
這一段語音辨識：{transcript}"""

    if stop.is_set():
        return '', [], {}
    event, raw, control = unpack(provider.generate(args, folder, frames, prompt, allow_search=allow_search), user)
    comments = [] if control and raw == '[]' else parse(raw, recent, user)
    return event, comments, control


def capture():
    while not stop.is_set():
        try:
            region = player_region()
            if not region:
                pause_media('等待指定播放器顯示')
                stop.wait(3)
                continue
            stream = browser_stream()
            if not stream:
                pause_media('等待指定 Brave 音軌')
                stop.wait(3)
                continue
            set_status('正在接收節目影音', only_if_idle=True)
            count = rhythm.frames
            frames = []
            audio = bytearray()
            cmd = ['timeout', '16', 'parec', '--raw', '--device=@DEFAULT_MONITOR@',
                   '--monitor-stream=' + str(stream['index']), '--rate=16000', '--channels=1', '--format=s16le']
            with sp.Popen(cmd, stdout=sp.PIPE) as reader:
                try:
                    for i in range(count):
                        chunk = reader.stdout.read(96000)
                        if len(chunk) != 96000 or player_region() != region or stop.is_set():
                            break
                        audio.extend(chunk)
                        jpeg = sp.check_output(['grim', '-g', region, '-s', '0.72', '-t', 'jpeg', '-'], timeout=3)
                        frames.append(jpeg)
                finally:
                    reader.terminate()
            if len(frames) < count or player_region() != region or not browser_stream():
                pause_media('重新同步影音')
                stop.wait(2)
                continue
            enqueue_media(frames, np.frombuffer(audio, np.int16).astype(np.float32) / 32768)
        except (OSError, sp.SubprocessError, ValueError) as exc:
            pause_media(f'影音擷取中斷，正在重試 {exc}')
            stop.wait(3)
    stop.set()
    with wake_cond:
        wake_cond.notify_all()


def decode_share(audio):
    resampler = av.AudioResampler(format='flt', layout='mono', rate=16000)
    chunks = []
    with av.open(io.BytesIO(audio)) as container:
        for frame in container.decode(audio=0):
            frame.pts = None
            chunks.extend(out.to_ndarray().ravel() for out in resampler.resample(frame))
        chunks.extend(out.to_ndarray().ravel() for out in resampler.resample(None))
    return np.concatenate(chunks) if chunks else np.empty(0, dtype=np.float32)


def thumbnail(jpeg):
    with av.open(io.BytesIO(jpeg), format='mjpeg') as stream:
        frame = next(stream.decode(video=0), None)
        if frame is None:
            raise ValueError('無法讀取節目畫面')
        return frame.reformat(width=32, height=18, format='gray').to_ndarray().astype(np.int16)


def broadcast(folder):
    global status, detected, topic
    model = WhisperModel(str(root / 'base'), device='cpu', compute_type='int8',
                         cpu_threads=4, local_files_only=True)
    if not args.browser:
        threading.Thread(target=capture, daemon=True).start()
    epoch = -1
    captured = 0
    transcript = ''
    last_image = None
    failures = 0
    while not stop.is_set():
        user = None
        with wake_cond:
            while not stop.is_set():
                now = time.monotonic()
                cached = current(epoch) and now - captured < 18
                if not rhythm.wait(now) and (pending_media or (pending_user and cached)):
                    break
                wake_cond.wait(timeout=0.5)
            if stop.is_set():
                break
            # Reuse a fresh transcription for a human reply instead of waiting for Whisper.
            media = None
            if pending_media and not (pending_user and cached and now - captured < 10):
                media = pending_media.pop()
        try:
            if media:
                source, received, stamp, images, samples = media
                if not current(source) or time.monotonic() - received > 18:
                    rhythm.skipped += 1
                    continue
                contiguous = epoch == source and received - captured < 16
                previous = transcript if contiguous else ''
                epoch = -1
                frames = []
                motion = False
                if not contiguous:
                    last_image = None
                for i, data in enumerate(images):
                    small = thumbnail(data)
                    if last_image is not None and np.abs(small - last_image).mean() > 13:
                        motion = True
                    last_image = small
                    frame = Path(folder, f'{i}.jpg')
                    frame.write_bytes(data)
                    frames.append(frame)
                set_status('正在辨識節目語音')
                volume = float(samples.std())
                transcript = ''
                detected = '—'
                if volume > .0001:
                    language = None if args.language == 'auto' else args.language
                    segments, info = model.transcribe(samples, language=language, beam_size=3)
                    transcript = ''.join(s.text for s in segments if s.no_speech_prob < .8)
                    if transcript:
                        detected = info.language
                print(stamp, '音量', round(volume, 4), '辨識字數', len(transcript), flush=True)
                if not current(source):
                    continue
                epoch, captured = source, received
                rhythm.observe(len(transcript), motion, volume)
            with wake_cond:
                now = time.monotonic()
                if not current(epoch) or now - captured >= 18:
                    rhythm.skipped += 1
                    continue
                if not pending_user and (not rhythm.due(now) or (pending_media and now - captured > 10)):
                    status = '等待新話題'
                    rhythm.skipped += 1
                    continue
                if not rhythm.start(now, bool(pending_user)):
                    continue
                if pending_user:
                    user = pending_user.popleft()
                status = '觀眾回覆中…' if user else '聊天室接話中'
            event, comments, control = report(folder, frames, transcript, previous, user)
            failures = 0
            with wake_cond:
                if not current(epoch):
                    if user:
                        pending_user.appendleft(user)
                    continue
                now = time.monotonic()
                if control:
                    rhythm.apply(control, now)
                    topic = control.get('topic', topic)
                    user['applied'] = control
                rhythm.delay = round(now - captured, 1)
                if not user and rhythm.delay > 30:
                    rhythm.skipped += 1
                    comments = []
                elif not user and rhythm.mode == 'quiet':
                    comments = comments[:1]
                memory.remember(stamp, event, user, comments)
                add_comments_locked(comments)
                status = '正在接收節目影音'
        except (OSError, sp.SubprocessError, RuntimeError, ValueError, av.error.FFmpegError) as exc:
            if user:
                with wake_cond:
                    pending_user.appendleft(user)
            failures += 1
            msg = f'{exc}，稍後重試'
            set_status(msg)
            print(msg, flush=True)
            if failures >= 5:
                return
            stop.wait(min(60, 5 * failures))


def main():
    if args.browser or args.check:
        try:
            provider.check()
        except (OSError, sp.SubprocessError, RuntimeError) as exc:
            sys.exit(str(exc))

    if args.check:
        if args.browser:
            print('{{LABEL}} CLI OK, Whisper ready, awaiting browser audio check')
            sys.exit(0)
        region = player_region()
        has_audio = bool(browser_stream())
        print('Region:', region, 'Audio:', has_audio)
        sys.exit(0 if region and has_audio else 1)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}{route}'
    if args.browser:
        print('聊天室', url, flush=True)
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    else:
        sp.Popen(['brave', '--app=' + url])
    chat_window = None
    last_window_check = 0.0
    deadline = time.monotonic() + args.minutes * 60
    with tempfile.TemporaryDirectory(prefix='live-watch-chat-') as folder:
        worker = threading.Thread(target=broadcast, args=(folder,), daemon=True)
        worker.start()
        try:
            while worker.is_alive() and not stop.wait(0.5):
                now = time.monotonic()
                if now >= deadline:
                    break
                with state_lock:
                    closed_grace = closing_at is not None and now - closing_at >= CLOSE_GRACE_SECONDS
                if closed_grace:
                    print('聊天室視窗已關閉，自動停止轉播', flush=True)
                    break
                if not args.browser and now - last_window_check >= 2.0:
                    last_window_check = now
                    try:
                        clients = query('hyprctl', 'clients', '-j')
                    except (OSError, sp.SubprocessError, ValueError):
                        clients = None
                    if clients is not None:
                        if chat_window is None:
                            found = next((c['address'] for c in clients
                                          if c.get('title') == CHAT_TITLE and c.get('address') != args.window), None)
                            if found:
                                chat_window = found
                        elif not any(c.get('address') == chat_window for c in clients):
                            print('聊天室視窗已關閉，自動停止轉播', flush=True)
                            break
                if args.browser and last_media and now - last_media >= 20:
                    pause_media('等待節目影音，請確認分享狀態')
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            with wake_cond:
                wake_cond.notify_all()
            server.shutdown()
            server.server_close()
            worker.join(timeout=60)


if __name__ == '__main__':
    main()
