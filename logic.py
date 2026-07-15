"""VoiceForge — AI 语音工作室
Fish Audio TTS 合成、音色卡管理、多角色配音。
"""

import os
import json
import time
import uuid
import re
import urllib.request
import urllib.error
from pathlib import Path

from remio_sdk import (
    create_aapp_logger, get_secret, get_state, update_state, router,
)
from env import get_secrets_path  # kept for future use

# ─── Config ───────────────────────────────────────────────────────────
AAPP_DIR = Path(os.environ.get('REMIO_AAPP_DIR', os.getcwd()))
DATA_DIR = Path(os.environ.get('REMIO_AAPP_DATA_DIR', AAPP_DIR.parent / 'data'))
LOG_DIR = Path(os.environ.get('REMIO_AAPP_LOG_DIR', AAPP_DIR.parent / 'log'))
VOICES_DIR = DATA_DIR / 'voices'
AUDIO_OUTPUT_DIR = Path.home() / 'Documents' / 'Remio-Output' / 'Projects' / 'voiceforge' / 'audio'

FISH_AUDIO_TTS_URL = 'https://api.fish.audio/v1/tts'
MODELS = ['s2.1-pro', 's2.1-pro-free', 's2-pro', 's1']
FORMATS = ['mp3', 'wav', 'opus', 'pcm']
ENGINES = ['fish-audio', 'chattts']
CHATTTS_DEFAULT_URL = 'http://127.0.0.1:19980'
CHATTTS_DEFAULT_SEED = 2222

# ─── Built-in Default Voices (public, curated) ───────────────────────
# These are auto-created on startup if not already present.
# User-trained voices (尚飞) are managed manually, not here.
DEFAULT_VOICES = [
    {
        'name': 'Sarah',
        'reference_id': '933563129e564b19a115bedd57b7406a',
        'description': '温柔女声，叙述型，英语口语老师/播客首选',
        'language': 'en',
        'model': 's2.1-pro-free',
        'tags': ['female', 'narration', 'soft', 'english'],
    },
    {
        'name': 'Slax',
        'reference_id': 'c5f56a6cc2ec4fa8920cb4c5889a3fb7',
        'description': '沉稳男声，教育/叙述，纪录片/tutorial风',
        'language': 'en',
        'model': 's2.1-pro-free',
        'tags': ['male', 'narration', 'educational', 'english'],
    },
    {
        'name': 'ELITE',
        'reference_id': 'd8a1340984ee4b63ad1ffae27a6a4339',
        'description': '自信男声，叙述/播客，专业有力',
        'language': 'en',
        'model': 's2.1-pro-free',
        'tags': ['male', 'narration', 'confident', 'english'],
    },
    {
        'name': 'Energetic Male',
        'reference_id': '802e3bc2b27e49c2995d23ef70e6ac89',
        'description': '活力男声，广告/社媒/短视频快节奏',
        'language': 'en',
        'model': 's2.1-pro-free',
        'tags': ['male', 'social-media', 'energetic', 'english'],
    },
    {
        'name': 'ALLE',
        'reference_id': '59e9dc1cb20c452584788a2690c80970',
        'description': '年轻友好，社媒/日常对话，表达力强',
        'language': 'en',
        'model': 's2.1-pro-free',
        'tags': ['neutral', 'social-media', 'friendly', 'english'],
    },
    # ── Chinese voices (s2.1-pro-free compatible) ───────────────────
    {
        'name': 'CN-Female-Calm v2',
        'reference_id': '1b1f99108ba145e898fbaa680858a0b0',
        'description': '温和女声，普通话播报/助理场景，沉稳亲切',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'calm', 'narration', 'mandarin'],
    },
    {
        'name': '女 001',
        'reference_id': '233beecddc5b4c01983960ae9923cae5',
        'description': '精干女声，温暖专业，适合商业/知识类内容',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'professional', 'warm', 'mandarin'],
    },
    {
        'name': '内敛 女',
        'reference_id': '6e10603c6e8743b1a0c857178941a69f',
        'description': '内敛女声，沉稳自信，发音清晰',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'calm', 'confident', 'mandarin'],
    },
    {
        'name': '成熟女性',
        'reference_id': 'd0e6f234d6b546129ab3d8fef0f233a5',
        'description': '成熟女声，低沉权威，适合纪录片/旁白',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'mature', 'authoritative', 'mandarin'],
    },
    {
        'name': '中年女 古风',
        'reference_id': '82bb5d25c4124231a1bd353e4634ad5b',
        'description': '古风女声，沉稳清亮，适合国风/历史/叙述',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'ancient', 'narration', 'mandarin'],
    },
    {
        'name': '少年 01',
        'reference_id': '8d3b5844fd014559a0ef3af5a05ebfed',
        'description': '活力少年声，明亮开朗，适合青春/校园内容',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['young', 'energetic', 'bright', 'mandarin'],
    },
    {
        'name': '太后',
        'reference_id': '5a5313462fd943c787051c8fe386376f',
        'description': '太后声线，威严戏剧，适合古风/角色扮演',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'dramatic', 'authoritative', 'mandarin'],
    },
    {
        'name': '女 中 硬',
        'reference_id': 'dd5e887c667e48ac8329acc15263cede',
        'description': '戏剧化女声，铿锵有力，适合演讲/ TED 风格',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'dramatic', 'powerful', 'mandarin'],
    },
    {
        'name': 'Chen Xin',
        'reference_id': 'f29ef62c644b41bba097b4ccec1c7e45',
        'description': '老年男声，温和叙述，适合纪录片/新闻播报',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['male', 'old', 'narration', 'mandarin'],
    },
    {
        'name': 'Fengyi Wenxue',
        'reference_id': '0dd2101d34ab4be2aa1229c183bbcd63',
        'description': '中年男声，讲故事风格，适合播客/有声书',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['male', 'middle-aged', 'storytelling', 'mandarin'],
    },
    {
        'name': 'Bo Saixi',
        'reference_id': '8a3a7706efee44c3bfbe2d5f4ef0ae5d',
        'description': '中年女声，权威沉稳，适合纪录片/叙述',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['female', 'middle-aged', 'authoritative', 'mandarin'],
    },
    {
        'name': 'Qian daoliu',
        'reference_id': '5b3b64e0081a461abd72c4f10588e947',
        'description': '老年男声，严肃叙事，适合历史/评书/纪录片',
        'language': 'zh',
        'model': 's2.1-pro-free',
        'tags': ['male', 'old', 'storytelling', 'mandarin'],
    },
]

LOGGER = create_aapp_logger('voiceforge', str(LOG_DIR), 'voiceforge-logic')


def _init_default_voices():
    """Auto-create default public voices on startup if missing."""
    _ensure_voices_dir()
    existing = {c['name'] for c in _list_voice_cards()}
    now = int(time.time())
    for v in DEFAULT_VOICES:
        if v['name'] not in existing:
            card = {
                'id': uuid.uuid4().hex[:12],
                'name': v['name'],
                'reference_id': v['reference_id'],
                'description': v['description'],
                'tags': v['tags'],
                'language': v['language'],
                'model': v['model'],
                'created_at': now,
                'updated_at': now,
            }
            _save_voice_card(card)
            LOGGER.info('voiceforge.defaults',
                        "auto-created default voice: %s" % v['name'], {})


# ─── Fish Audio API ───────────────────────────────────────────────────
def _load_outer_state():
    """Read parent dir state.json (deploy-stable)."""
    import os
    outer = os.path.join(os.path.dirname(AAPP_DIR), 'state.json')
    if os.path.isfile(outer):
        try:
            with open(outer, 'r', encoding='utf-8') as f:
                return json.loads(f.read())
        except (json.JSONDecodeError, OSError):
            pass
    return {}

def _get_api_key():
    """Read API key — inner → outer fallback, auto-sync."""
    state = get_state()
    key = state.get('fish_audio_api_key', '')
    if key:
        return key
    outer = _load_outer_state()
    key = outer.get('fish_audio_api_key', '')
    if key:
        # Auto-sync to inner state.json after deploy
        update_state({'fish_audio_api_key': key, 'default_model': outer.get('default_model', 's2.1-pro-free')})
    return key


def _get_default_model():
    """Read default model from state, fallback to free tier."""
    state = get_state()
    return state.get('default_model') or 's2.1-pro-free'


def _parse_fish_error(code, err_body):
    """Parse Fish Audio error code to user-friendly message."""
    try:
        data = json.loads(err_body)
        msg = data.get('message', '')
    except Exception:
        msg = err_body

    if code == 400:
        return '⚠️ 请求参数无效: %s。请检查 reference_id 是否正确。' % msg
    elif code == 401:
        return '⚠️ API Key 无效: %s。请检查设置中的 API Key。' % msg
    elif code == 402:
        return '⚠️ 免费额度已耗尽: %s。可切换到 s2.1-pro 模型（消耗平台余额），或等待额度恢复。' % msg
    elif code == 403:
        return '⚠️ 权限不足: %s。请检查 API Key 权限。' % msg
    elif code == 404:
        return '⚠️ 音色不存在: %s。请检查 reference_id。' % msg
    elif code == 429:
        return '⚠️ 请求过于频繁，已自动重试。如持续出现请稍后再试。'
    elif code >= 500:
        return '⚠️ Fish Audio 服务暂时不可用 (%d): %s。已自动重试，请稍后再试。' % (code, msg)
    else:
        return '⚠️ Fish Audio 错误 (%d): %s' % (code, msg)


def _call_fish_tts(text, api_key, reference_id='', model='s2.1-pro-free',
                   fmt='mp3', speed=1.0, latency='normal', emotion=''):
    """Call Fish Audio TTS API with retry. Returns audio bytes."""
    if emotion:
        text = '[%s] %s' % (emotion, text)

    payload = {
        'text': text,
        'format': fmt,
        'latency': latency,
        'chunk_length': 200,
        'normalize': True,
        'prosody': {'speed': float(speed), 'volume': 0},
    }
    if reference_id:
        payload['reference_id'] = reference_id

    body = json.dumps(payload).encode('utf-8')

    last_err = None
    for attempt in range(3):
        req = urllib.request.Request(
            FISH_AUDIO_TTS_URL,
            data=body,
            headers={
                'Authorization': 'Bearer ' + api_key,
                'Content-Type': 'application/json',
                'model': model,
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='replace')[:500]
            last_err = _parse_fish_error(e.code, err_body)
            if e.code in (429, 500, 502, 503, 504):
                wait = 2 ** attempt
                LOGGER.warn('voiceforge.tts.retry',
                            'attempt %d failed (%d), retrying in %ds' % (attempt + 1, e.code, wait), {})
                time.sleep(wait)
                continue
            else:
                raise RuntimeError(last_err)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            reason = getattr(e, 'reason', str(e))
            last_err = '网络错误: %s' % reason
            if attempt < 2:
                wait = 2 ** attempt
                LOGGER.warn('voiceforge.tts.retry',
                            'attempt %d network error, retrying in %ds' % (attempt + 1, wait), {})
                time.sleep(wait)
                continue
            raise RuntimeError(last_err)

    raise RuntimeError(last_err)


def _get_chattts_config():
    """Read ChatTTS config from state with defaults."""
    state = get_state()
    return {
        'url': state.get('chattts_url', CHATTTS_DEFAULT_URL).rstrip('/'),
        'seed': int(state.get('chattts_seed', CHATTTS_DEFAULT_SEED)),
        'temperature': float(state.get('chattts_temperature', 0.3)),
        'top_p': float(state.get('chattts_top_p', 0.7)),
        'top_k': int(state.get('chattts_top_k', 20)),
    }


def _call_chattts(text, config=None):
    """Call ChatTTS local API. Returns WAV bytes.

    ChatTTS handles its own text refinement (oral/laugh/break tags),
    so we send the full text without splitting.
    """
    if config is None:
        config = _get_chattts_config()

    payload = json.dumps({
        'text': text,
        'voice_seed': config['seed'],
        'temperature': config['temperature'],
        'top_p': config['top_p'],
        'top_k': config['top_k'],
        'refine_text': True,
    }).encode('utf-8')

    last_err = None
    for attempt in range(2):
        req = urllib.request.Request(
            config['url'] + '/tts',
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode('utf-8', errors='replace')[:500]
            last_err = 'ChatTTS API 错误 (%d): %s' % (e.code, err_body)
            if e.code in (500, 502, 503, 504) and attempt < 1:
                time.sleep(2)
                continue
            raise RuntimeError(last_err)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            reason = getattr(e, 'reason', str(e))
            last_err = 'ChatTTS 连接失败: %s。请确认 PC 上的 ChatTTS 服务已启动，且 SSH 隧道已建立。' % reason
            if attempt < 1:
                time.sleep(2)
                continue
            raise RuntimeError(last_err)

    raise RuntimeError(last_err)


# ─── Voice Cards (JSON file CRUD) ─────────────────────────────────────
def _ensure_voices_dir():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)


def _list_voice_cards():
    _ensure_voices_dir()
    cards = []
    for f in sorted(VOICES_DIR.glob('*.json')):
        try:
            cards.append(json.loads(f.read_text('utf-8')))
        except Exception:
            pass
    return cards


def _get_voice_card(voice_id):
    _ensure_voices_dir()
    p = VOICES_DIR / (voice_id + '.json')
    if p.exists():
        return json.loads(p.read_text('utf-8'))
    return None


def _find_voice_by_name(name):
    for card in _list_voice_cards():
        if card.get('name') == name:
            return card
    return None


def _save_voice_card(card):
    _ensure_voices_dir()
    p = VOICES_DIR / (card['id'] + '.json')
    p.write_text(json.dumps(card, ensure_ascii=False, indent=2), 'utf-8')
    return card


def _delete_voice_card_file(voice_id):
    p = VOICES_DIR / (voice_id + '.json')
    if p.exists():
        p.unlink()
        return True
    return False


# ─── Text Helpers ─────────────────────────────────────────────────────
def _safe_filename(text, max_len=30):
    """Sanitize text for use as filename."""
    # Keep only word chars (letters, digits, underscore), CJK, hyphens, spaces
    # Note: dots are excluded to prevent path traversal sequences like ../
    clean = re.sub(r'[^\w\u4e00-\u9fff -]', '', text)[:max_len].strip()
    return clean if clean else 'audio'

# ─── Text Preprocessing Pipeline (PRD v1.1) ────────────────────────
TERMS_FILE = DATA_DIR / 'terms.json'


def _clean_markdown(text):
    """Remove Markdown formatting, keep readable text for TTS."""
    removed = []
    # Code blocks (```...```)
    n = len(re.findall(r'```[\s\S]*?```', text))
    if n:
        removed.append('%d code blocks' % n)
    text = re.sub(r'```[\s\S]*?```', '', text)
    # Images ![alt](url)
    n = len(re.findall(r'!\[.*?\]\(.*?\)', text))
    if n:
        removed.append('%d images' % n)
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    # HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Links [text](url) -> text
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    # Headers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Bold/italic
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'\*([^*]+?)\*', r'\1', text)
    text = re.sub(r'_([^_]+?)_', r'\1', text)
    # Inline code
    text = re.sub(r'`([^`]+?)`', r'\1', text)
    # Blockquotes
    text = re.sub(r'^>\s*', '', text, flags=re.MULTILINE)
    # List markers
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
    # Horizontal rules
    text = re.sub(r'^\s*[-*_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Tables: replace pipes with space, remove separator rows
    text = re.sub(r'\|', ' ', text)
    text = re.sub(r'^\s*[-:| ]+$', '', text, flags=re.MULTILINE)
    # Cleanup whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip(), removed


def _load_terms():
    """Load terms from data/terms.json. Returns [] on any failure."""
    try:
        if TERMS_FILE.exists():
            data = json.loads(TERMS_FILE.read_text('utf-8'))
            return data.get('terms', [])
    except json.JSONDecodeError:
        LOGGER.warn('voiceforge.terms', 'terms.json parse error, skipping', {})
    except Exception as e:
        LOGGER.warn('voiceforge.terms', 'terms load error: %s' % e, {})
    return []


def _save_terms(terms):
    """Persist terms to data/terms.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TERMS_FILE.write_text(json.dumps({'terms': terms}, ensure_ascii=False, indent=2), 'utf-8')


def _apply_terms(text, terms):
    """Replace term -> replacement using Latin-letter boundary assertions.

    Uses (?<![a-zA-Z]) and (?![a-zA-Z]) instead of \b,
    because Python \w includes CJK chars and \b fails at
    Latin-CJK boundaries (e.g. 'remio的' has no \b between o and 的).
    """
    replaced = []
    # Sort by length descending to avoid partial-match conflicts
    for entry in sorted(terms, key=lambda t: len(t.get('term', '')), reverse=True):
        term = entry.get('term', '')
        replacement = entry.get('replacement', '')
        case_sensitive = entry.get('case_sensitive', False)
        if not term or not replacement or term == replacement:
            continue
        flags = 0 if case_sensitive else re.IGNORECASE
        pattern = r'(?<![a-zA-Z])' + re.escape(term) + r'(?![a-zA-Z])'
        new_text, count = re.subn(pattern, replacement, text, flags=flags)
        if count > 0:
            replaced.append({'term': term, 'replacement': replacement, 'count': count})
            text = new_text
    return text, replaced


def _split_by_sentences(text, max_chars):
    """Split text at sentence punctuation, respecting max_chars."""
    sentences = re.split(r'(?<=[。！？!?；;])\s*', text)
    chunks = []
    current = ''
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(current) + len(sent) + 1 <= max_chars:
            current = (current + ' ' + sent).strip() if current else sent
        else:
            if current:
                chunks.append(current)
            if len(sent) > max_chars:
                # Hard-split very long single sentence
                for i in range(0, len(sent), max_chars):
                    chunks.append(sent[i:i + max_chars])
                current = ''
            else:
                current = sent
    if current:
        chunks.append(current)
    return chunks


def _smart_split(text, max_chars=400):
    """Split text into TTS-friendly chunks.

    Strategy: paragraph-first → sentence-level → hard-split.
    Merges tiny chunks (<50 chars) into previous chunk.
    """
    if not text or not text.strip():
        return []
    text = text.strip()
    chunks = []
    paragraphs = re.split(r'\n\s*\n', text)
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(para) <= max_chars:
            chunks.append(para)
        else:
            chunks.extend(_split_by_sentences(para, max_chars))
    # Merge tiny chunks
    merged = []
    for chunk in chunks:
        if merged and len(chunk) < 50:
            merged[-1] = merged[-1] + ' ' + chunk
        else:
            merged.append(chunk)
    return [c for c in merged if c.strip()]


def _preprocess_text(text, enable_markdown=True, enable_terms=True,
                     enable_split=True, max_chars=400):
    """Full preprocessing pipeline. Returns (cleaned_text, chunks, stats)."""
    original_len = len(text)
    steps = []
    replaced_terms = []

    # Step 1: Markdown cleaning
    if enable_markdown:
        text, removed = _clean_markdown(text)
        if removed:
            steps.append('markdown: removed %s' % ', '.join(removed))

    # Step 2: Term replacement
    if enable_terms:
        terms = _load_terms()
        if terms:
            text, replaced_terms = _apply_terms(text, terms)
            if replaced_terms:
                steps.append('terms: %d replaced' % len(replaced_terms))
        else:
            steps.append('terms: dict empty or missing')

    cleaned_text = text

    # Step 3: Smart split
    chunks = _smart_split(text, max_chars) if enable_split else [text]
    if enable_split:
        steps.append('split: %d chunks (max %d chars)' % (len(chunks), max_chars))

    stats = {
        'original_length': original_len,
        'cleaned_length': len(cleaned_text),
        'chunk_count': len(chunks),
        'steps': steps,
        'replaced_terms': replaced_terms,
        'cleaned_text': cleaned_text,
        'chunks': chunks,
    }
    return cleaned_text, chunks, stats


def _generate_silence(fmt='mp3', duration_ms=300):
    """Generate silence audio bytes for inter-segment gap.

    MP3: minimal valid MPEG-1 Layer III 128kbps silent frames (~41 bytes/frame, 26ms each).
    PCM/WAV: raw zero bytes.
    """
    if fmt == 'mp3':
        # Each MPEG-1 Layer III frame @ 128kbps/44100Hz = 4176 bytes raw,
        # but silent MP3 frames are ~41 bytes compressed.
        # Use a known silent MP3 frame header + minimal payload.
        frame = bytes([
            0xFF, 0xFB, 0x90, 0x44,  # MPEG-1 Layer III, 128kbps, 44100Hz
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        ])
        frames_needed = max(1, duration_ms // 26)
        return frame * frames_needed
    elif fmt == 'pcm':
        # 16-bit mono 44100Hz: 88200 bytes/sec
        return b'\x00\x00' * (44100 * duration_ms // 1000)
    elif fmt == 'wav':
        # Minimal silent WAV
        pcm = b'\x00\x00' * (44100 * duration_ms // 1000)
        import struct
        data_len = len(pcm)
        return (b'RIFF' + struct.pack('<I', 36 + data_len) + b'WAVE'
                + b'fmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 44100, 88200, 2, 16)
                + b'data' + struct.pack('<I', data_len) + pcm)
    else:
        return b''


# ─── Text Splitting (legacy, for preprocess=false path) ─────────────
def _split_text(text, max_chars=1500):
    """Split long text at sentence/paragraph boundaries."""
    if not text or not text.strip():
        return []
    text = text.strip()
    if len(text) <= max_chars:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_chars:
            chunks.append(text.strip())
            break
        split_at = max_chars
        for sep in ['\n\n', '\n', '。', '！', '？', '.', '!', '?', '；', ';', '，', ',']:
            idx = text.rfind(sep, 0, max_chars)
            if idx > max_chars // 2:
                split_at = idx + len(sep)
                break
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()

    return [c for c in chunks if c]


# ─── Audio Output ─────────────────────────────────────────────────────
def _ensure_audio_dir():
    AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _synthesize(text, api_key, reference_id='', model='s2.1-pro-free',
                fmt='mp3', speed=1.0, prefix='tts', emotion='',
                preprocess=False, max_chars=400, silence_ms=300,
                engine='fish-audio'):
    """Synthesize text -> audio file. Returns (Path, warning_msg).

    engine='fish-audio': Fish Audio cloud TTS (multi-chunk + silence)
    engine='chattts': ChatTTS local TTS (single-segment, self-refines,
                      preprocess only does markdown clean + term replacement,
                      no splitting, output WAV 24kHz)
    """
    _ensure_audio_dir()

    # ChatTTS path: no splitting, send full text after clean+terms
    if engine == 'chattts':
        cleaned_text = text
        if preprocess:
            _, chunks, _ = _preprocess_text(text, max_chars=max_chars,
                                            enable_split=False)
            cleaned_text = chunks[0] if chunks else text
        chattts_cfg = _get_chattts_config()
        audio_data = _call_chattts(cleaned_text, chattts_cfg)
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        safe_text = _safe_filename(text)
        filename = '%s_%s_%s.wav' % (prefix, timestamp, safe_text)
        filepath = AUDIO_OUTPUT_DIR / filename
        filepath.write_bytes(audio_data)
        return filepath, ''

    # Fish Audio path (original logic)
    if preprocess:
        _, chunks, _ = _preprocess_text(text, max_chars=max_chars)
    else:
        chunks = _split_text(text)

    timestamp = time.strftime('%Y%m%d_%H%M%S')
    safe_text = _safe_filename(text)

    if len(chunks) == 1:
        audio_data = _call_fish_tts(chunks[0], api_key, reference_id, model, fmt, speed, emotion=emotion)
        filename = '%s_%s_%s.%s' % (prefix, timestamp, safe_text, fmt)
        filepath = AUDIO_OUTPUT_DIR / filename
        filepath.write_bytes(audio_data)
        return filepath, ''

    # Multi-chunk: synthesize each, concatenate bytes
    if fmt not in ('mp3', 'pcm'):
        LOGGER.warn('voiceforge.tts.concat',
                    'multi-chunk concat for format %s may produce invalid file' % fmt, {})

    segments = []
    for i, chunk in enumerate(chunks):
        LOGGER.info('voiceforge.tts.chunk', 'synthesizing chunk %d/%d' % (i + 1, len(chunks)), {})
        audio_data = _call_fish_tts(chunk, api_key, reference_id, model, fmt, speed, emotion=emotion)
        segments.append(audio_data)
        # Insert silence between segments (not after the last one)
        if preprocess and silence_ms > 0 and i < len(chunks) - 1:
            segments.append(_generate_silence(fmt, silence_ms))

    filename = '%s_%s_%s.%s' % (prefix, timestamp, safe_text, fmt)
    filepath = AUDIO_OUTPUT_DIR / filename
    with open(filepath, 'wb') as f:
        for seg in segments:
            f.write(seg)

    warn_msg = ''
    if fmt not in ('mp3', 'pcm'):
        warn_msg = ('⚠️ 长文本分块合成仅支持 MP3/PCM 拼接。'
                    '当前格式 %s 的多段拼接文件可能无法正常播放，建议改用 MP3。' % fmt)
    return filepath, warn_msg


# ─── Narration Script Parser ──────────────────────────────────────────
def _parse_narration_script(script):
    """Parse multi-role narration script.

    Format:
        @音色名: 台词        ← explicit voice assignment
        续行文本              ← continuation, uses previous voice
        # 注释               ← ignored
    """
    segments = []
    current_voice = None

    for line in script.split('\n'):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue

        match = re.match(r'^@(.+?)\s*[:：]\s*(.*)', stripped)
        if match:
            current_voice = match.group(1).strip()
            text = match.group(2).strip()
            if text:
                segments.append({'voice_name': current_voice, 'text': text})
        elif current_voice and stripped:
            segments.append({'voice_name': current_voice, 'text': stripped})

    return segments


# ─── UI Helpers ───────────────────────────────────────────────────────
def _voice_select_options(cards, include_default=True):
    options = []
    if include_default:
        options.append({'value': '', 'label': '🔊 Fish Audio 默认音色'})
    for card in cards:
        label = card['name']
        desc = card.get('description', '')
        if desc:
            label += ' — ' + desc[:20]
        options.append({'value': card['id'], 'label': label})
    return options


def _nav_row():
    return {
        'kind': 'row',
        'items': [
            {'kind': 'button', 'label': '🏠', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/'}},
            {'kind': 'button', 'label': '🎙️ TTS', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/tts_ui'}},
            {'kind': 'button', 'label': '🎭 音色库', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/voices_ui'}},
            {'kind': 'button', 'label': '🎬 配音', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/narrate_ui'}},
            {'kind': 'button', 'label': '📖 术语', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/terms_ui'}},
            {'kind': 'button', 'label': '⚙️', 'style': 'default',
             'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/settings_ui'}},
        ],
        'colCount': 6,
    }


def _no_key_card():
    return {
        'kind': 'card', 'title': '⚠️ 未配置 API Key',
        'content': '请先到设置页面配置 Fish Audio API Key。',
        'actionsPlacement': 'footer',
        'actions': [{'label': '去设置', 'style': 'primary',
                     'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/settings_ui'}}],
    }


# ─── Routes: UI ───────────────────────────────────────────────────────
@router.route('GET', '/')
def _ui_dashboard(params):
    cards = _list_voice_cards()
    api_key_set = bool(_get_api_key())
    key_icon = '✅' if api_key_set else '⚠️'

    components = [
        {'kind': 'text', 'text': '🎙️ VoiceForge', 'heading': 1, 'alignment': 'center'},
        {'kind': 'text', 'text': 'AI 语音工作室 — 文本到语音，一键合成', 'alignment': 'center'},
        {'kind': 'divider'},
        {'kind': 'row', 'items': [
            {'kind': 'card-ex', 'items': [
                {'kind': 'text', 'text': key_icon + ' API Key', 'heading': 4},
                {'kind': 'text', 'text': '已配置' if api_key_set else '未配置'},
            ]},
            {'kind': 'card-ex', 'items': [
                {'kind': 'text', 'text': '🎭 音色卡', 'heading': 4},
                {'kind': 'text', 'text': '%d 个' % len(cards)},
            ]},
        ], 'colCount': 2},
        {'kind': 'divider'},
        {'kind': 'text', 'text': '快速开始', 'heading': 3},
        {'kind': 'row', 'items': [
            {'kind': 'card', 'title': '🎙️ TTS 合成',
             'content': '输入文本，选择音色，一键生成语音',
             'actionsPlacement': 'footer',
             'actions': [{'label': '打开', 'style': 'primary',
                          'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/tts_ui'}}]},
            {'kind': 'card', 'title': '🎭 音色库',
             'content': '管理音色卡——创建、试听、删除',
             'actionsPlacement': 'footer',
             'actions': [{'label': '打开', 'style': 'primary',
                          'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/voices_ui'}}]},
        ], 'colCount': 2},
        {'kind': 'row', 'items': [
            {'kind': 'card', 'title': '🎬 多角色配音',
             'content': '脚本驱动的多角色对话配音',
             'actionsPlacement': 'footer',
             'actions': [{'label': '打开', 'style': 'primary',
                          'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/narrate_ui'}}]},
            {'kind': 'card', 'title': '⚙️ 设置',
             'content': '配置 Fish Audio API Key 和默认参数',
             'actionsPlacement': 'footer',
             'actions': [{'label': '打开', 'style': 'primary',
                          'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/settings_ui'}}]},
        ], 'colCount': 2},
    ]

    return {'components': components}


@router.route('GET', '/tts_ui')
def _ui_tts(params):
    cards = _list_voice_cards()
    voice_opts = _voice_select_options(cards)
    state = get_state()
    default_model = state.get('default_model', 's2.1-pro-free')

    components = [
        {'kind': 'text', 'text': '🎙️ TTS 语音合成', 'heading': 2},
        _nav_row(),
        {'kind': 'divider'},
    ]

    if not _get_api_key():
        components.append(_no_key_card())
        return {'components': components}

    chattts_cfg = _get_chattts_config()
    components.extend([
        {'kind': 'select', 'key': 'engine', 'label': 'TTS 引擎',
         'options': [
             {'value': 'fish-audio', 'label': '☁️ Fish Audio（云端，日常首选）'},
             {'value': 'chattts', 'label': '💻 ChatTTS（本地，真人感强，速度慢）'},
         ], 'value': 'fish-audio'},
        {'kind': 'textarea', 'key': 'text', 'label': '合成文本',
         'placeholder': '输入要合成的文本…', 'rows': 8},
        {'kind': 'row', 'items': [
            {'kind': 'select', 'key': 'voice_id', 'label': '音色',
             'options': voice_opts},
            {'kind': 'select', 'key': 'model', 'label': '模型',
             'options': MODELS, 'value': default_model},
        ], 'colCount': 2},
        {'kind': 'row', 'items': [
            {'kind': 'select', 'key': 'format', 'label': '格式',
             'options': FORMATS, 'value': 'mp3'},
            {'kind': 'input', 'key': 'speed', 'label': '语速 (0.5-2.0)',
             'value': '1.0', 'placeholder': '1.0'},
        ], 'colCount': 2},
        {'kind': 'select', 'key': 'emotion', 'label': '情感/风格',
             'options': [
                 {'value': '', 'label': '🎙️ 无（默认）'},
                 {'value': 'happy', 'label': '😊 开心 [happy]'},
                 {'value': 'sad', 'label': '😢 悲伤 [sad]'},
                 {'value': 'excited', 'label': '🤩 兴奋 [excited]'},
                 {'value': 'calm', 'label': '😌 平静 [calm]'},
                 {'value': 'whispering', 'label': '🤫 耳语 [whispering]'},
                 {'value': 'shouting', 'label': '📢 喊叫 [shouting]'},
                 {'value': 'angry', 'label': '😠 愤怒 [angry]'},
                 {'value': 'laughing', 'label': '😂 笑声 [laughing]'},
                 {'value': 'sighing', 'label': '😔 叹息 [sighing]'},
                 {'value': 'confident', 'label': '💪 自信 [confident]'},
                 {'value': 'nervous', 'label': '😰 紧张 [nervous]'},
                 {'value': 'nostalgic', 'label': '🌅 怀旧 [nostalgic]'},
             ], 'value': ''},
        {'kind': 'button', 'label': '🎵 合成语音', 'style': 'primary',
         'action': {'aapp_id': 'voiceforge', 'method': 'POST', 'path': '/tts',
                    'params': {'text': '', 'voice_id': '', 'model': default_model, 'format': 'mp3', 'speed': '1.0', 'emotion': '', 'engine': ''},
                    'promptTemplate': '合成语音：{text}'}},
    ])

    return {'components': components}


@router.route('GET', '/voices_ui')
def _ui_voices(params):
    cards = _list_voice_cards()

    components = [
        {'kind': 'text', 'text': '🎭 音色库', 'heading': 2},
        _nav_row(),
        {'kind': 'divider'},
    ]

    if cards:
        list_items = []
        for card in cards:
            desc = card.get('description', '') or ('ID: ' + card.get('reference_id', 'N/A'))
            actions = [
                {'label': '▶️ 试听', 'style': 'default',
                 'action': {'aapp_id': 'voiceforge', 'method': 'POST',
                            'path': f"/voices/{card['id']}/preview",
                            'params': {'id': card['id']},
                            'prompt': f"试听音色 {card['name']}"}},
                {'label': '🗑️', 'style': 'danger',
                 'action': {'aapp_id': 'voiceforge', 'method': 'DELETE',
                            'path': f"/voices/{card['id']}",
                            'params': {'id': card['id']},
                            'prompt': f"删除音色 {card['name']}"}},
            ]
            list_items.append({
                'title': '🎭 ' + card['name'],
                'description': desc,
                'badge': card.get('model', 's2.1-pro-free'),
                'actions': actions,
            })
        components.append({'kind': 'list', 'items': list_items})
    else:
        components.append({
            'kind': 'card', 'title': '暂无音色卡',
            'content': '在下方创建你的第一个音色卡。需要 Fish Audio 的 Voice Model ID（可在 fish.audio 平台获取）。',
        })

    components.append({'kind': 'divider'})
    components.extend([
        {'kind': 'text', 'text': '➕ 创建音色卡', 'heading': 3},
        {'kind': 'input', 'key': 'name', 'label': '音色名称',
         'placeholder': '如：温柔女声、沉稳男声'},
        {'kind': 'input', 'key': 'reference_id', 'label': 'Fish Audio Voice Model ID',
         'placeholder': '在 fish.audio 平台获取'},
        {'kind': 'textarea', 'key': 'description', 'label': '描述（可选）',
         'rows': 2, 'placeholder': '音色特点描述…'},
        {'kind': 'row', 'items': [
            {'kind': 'input', 'key': 'tags', 'label': '标签（逗号分隔）',
             'placeholder': '女声, 温柔, 中文'},
            {'kind': 'select', 'key': 'language', 'label': '语言',
             'options': ['zh', 'en', 'ja', 'ko', 'other'], 'value': 'zh'},
        ], 'colCount': 2},
        {'kind': 'select', 'key': 'model', 'label': '默认模型',
         'options': MODELS, 'value': 's2.1-pro-free'},
        {'kind': 'button', 'label': '💾 保存音色卡', 'style': 'primary',
         'action': {'aapp_id': 'voiceforge', 'method': 'POST', 'path': '/voices',
                    'params': {'name': '', 'reference_id': '', 'description': '', 'language': 'zh', 'model': 's2.1-pro-free', 'tags': ''},
                    'promptTemplate': '创建音色卡：{name}'}},
    ])

    return {'components': components}


@router.route('GET', '/narrate_ui')
def _ui_narrate(params):
    cards = _list_voice_cards()
    state = get_state()
    default_model = state.get('default_model', 's2.1-pro-free')

    components = [
        {'kind': 'text', 'text': '🎬 多角色配音', 'heading': 2},
        _nav_row(),
        {'kind': 'divider'},
    ]

    if not _get_api_key():
        components.append(_no_key_card())
        return {'components': components}

    if cards:
        voice_names = '、'.join(['@' + c['name'] for c in cards])
        components.append({
            'kind': 'card-ex', 'items': [
                {'kind': 'text', 'text': '📋 可用音色', 'heading': 4},
                {'kind': 'text', 'text': voice_names},
            ],
        })

    components.extend([
        {'kind': 'textarea', 'key': 'script', 'label': '配音脚本',
         'rows': 12,
         'placeholder': '格式：\n@音色名: 台词\n# 井号开头为注释\n\n示例：\n@温柔女声: 你好，欢迎来到这里。\n@沉稳男声: 谢谢，很高兴见到你。\n@温柔女声: 让我们开始吧。'},
        {'kind': 'row', 'items': [
            {'kind': 'select', 'key': 'model', 'label': '模型',
             'options': MODELS, 'value': default_model},
            {'kind': 'select', 'key': 'format', 'label': '格式',
             'options': FORMATS, 'value': 'mp3'},
        ], 'colCount': 2},
        {'kind': 'button', 'label': '🎬 合成配音', 'style': 'primary',
         'action': {'aapp_id': 'voiceforge', 'method': 'POST', 'path': '/narrate',
                    'params': {'script': '', 'model': default_model, 'format': 'mp3'},
                    'prompt': '合成多角色配音'}},
    ])

    return {'components': components}


@router.route('GET', '/settings_ui')
def _ui_settings(params):
    state = get_state()
    default_model = state.get('default_model', 's2.1-pro-free')
    api_key_set = bool(_get_api_key())
    chattts_url = state.get('chattts_url', CHATTTS_DEFAULT_URL)
    chattts_seed = state.get('chattts_seed', CHATTTS_DEFAULT_SEED)
    chattts_temp = state.get('chattts_temperature', 0.3)

    components = [
        {'kind': 'text', 'text': '⚙️ 设置', 'heading': 2},
        _nav_row(),
        {'kind': 'divider'},
        {'kind': 'text', 'text': '☁️ Fish Audio（云端引擎）', 'heading': 3},
    ]

    key_status = '✅ 已配置' if api_key_set else '⚠️ 未配置'
    components.append({
        'kind': 'card-ex', 'items': [
            {'kind': 'text', 'text': 'Fish Audio API Key: ' + key_status, 'heading': 4},
        ],
    })

    components.extend([
        {'kind': 'input', 'key': 'fish_audio_api_key', 'label': 'Fish Audio API Key',
         'placeholder': '粘贴你的 API Key…',
         'value': ''},
        {'kind': 'select', 'key': 'default_model', 'label': '默认模型',
         'options': MODELS, 'value': default_model},
        {'kind': 'divider'},
        {'kind': 'text', 'text': '💻 ChatTTS（本地引擎）', 'heading': 3},
        {'kind': 'card-ex', 'items': [
            {'kind': 'text', 'text': 'ChatTTS 运行在 PC 上，需 SSH 隧道映射到 Mac 本地端口', 'heading': 4},
        ]},
        {'kind': 'input', 'key': 'chattts_url', 'label': 'ChatTTS API 地址',
         'placeholder': 'http://127.0.0.1:19980',
         'value': chattts_url},
        {'kind': 'row', 'items': [
            {'kind': 'input', 'key': 'chattts_seed', 'label': '音色种子',
             'value': str(chattts_seed), 'placeholder': '2222'},
            {'kind': 'input', 'key': 'chattts_temperature', 'label': '温度 (0.1-1.0)',
             'value': str(chattts_temp), 'placeholder': '0.3'},
        ], 'colCount': 2},
        {'kind': 'row', 'items': [
            {'kind': 'input', 'key': 'chattts_top_p', 'label': 'top_p (0.1-1.0)',
             'value': str(state.get('chattts_top_p', 0.7)), 'placeholder': '0.7'},
            {'kind': 'input', 'key': 'chattts_top_k', 'label': 'top_k (1-50)',
             'value': str(state.get('chattts_top_k', 20)), 'placeholder': '20'},
        ], 'colCount': 2},
        {'kind': 'button', 'label': '💾 保存设置', 'style': 'primary',
         'action': {'aapp_id': 'voiceforge', 'method': 'POST', 'path': '/settings',
                    'params': {'fish_audio_api_key': '', 'default_model': default_model,
                               'chattts_url': '', 'chattts_seed': '', 'chattts_temperature': '',
                               'chattts_top_p': '', 'chattts_top_k': ''},
                    'prompt': '保存设置'}},
        {'kind': 'divider'},
        {'kind': 'card-ex', 'items': [
            {'kind': 'text', 'text': '📌 获取 API Key', 'heading': 4},
            {'kind': 'text', 'text': '1. 访问 [fish.audio](https://fish.audio)\n2. 注册/登录后在 Dashboard 获取 API Key\n3. S2.1 Pro 模型目前对开发者免费'},
        ]},
        {'kind': 'card-ex', 'items': [
            {'kind': 'text', 'text': '📌 ChatTTS 部署信息', 'heading': 4},
            {'kind': 'text', 'text': '1. PC 上运行 ChatTTS API (port 9980)\n2. Mac 建立 SSH 隧道: ssh -f -N -L 19980:127.0.0.1:9980 yege8@192.168.50.157\n3. 启动任务: schtasks /run /tn ChatTTS_API'},
        ]},
    ])

    return {'components': components}


# ─── Routes: Data ─────────────────────────────────────────────────────
@router.route('GET', '/_menu')
def _menu(params):
    return [
        {'label': '🎙️ TTS 合成', 'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/tts_ui'}},
        {'label': '🎭 音色库', 'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/voices_ui'}},
        {'label': '🎬 多角色配音', 'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/narrate_ui'}},
        {'label': '⚙️ 设置', 'action': {'aapp_id': 'voiceforge', 'method': 'GET', 'path': '/settings_ui'}},
    ]


@router.route('POST', '/tts')
def _post_tts(params):
    engine = (params.get('engine') or 'fish-audio').strip()
    if engine not in ENGINES:
        engine = 'fish-audio'

    # ChatTTS is local, doesn't need Fish Audio API key
    api_key = _get_api_key() if engine == 'fish-audio' else ''
    if engine == 'fish-audio' and not api_key:
        return {'error': '⚠️ 未配置 API Key，请先到设置页面配置。'}

    text = (params.get('text') or '').strip()
    if not text:
        return {'error': '⚠️ 请输入要合成的文本。'}

    voice_id = params.get('voice_id', '')
    model = params.get('model') or _get_default_model()
    fmt = params.get('format', 'mp3')
    try:
        speed = float(params.get('speed', '1.0') or '1.0')
    except ValueError:
        speed = 1.0
    speed = max(0.5, min(2.0, speed))  # clamp to valid range

    reference_id = ''
    if voice_id:
        card = _get_voice_card(voice_id)
        if card:
            reference_id = card.get('reference_id', '')

    emotion = (params.get('emotion') or '').strip()

    try:
        preprocess = str(params.get('preprocess', 'true')).lower() not in ('false', '0', 'no', '')
        try:
            max_chars = int(params.get('max_chars', 400))
        except (ValueError, TypeError):
            max_chars = 400

        filepath, warn_msg = _synthesize(text, api_key, reference_id, model, fmt, speed,
                                          prefix='tts', emotion=emotion,
                                          preprocess=preprocess, max_chars=max_chars,
                                          engine=engine)
        msg = '✅ 语音已生成\n📁 文件路径: `%s`\n📄 文件名: %s' % (filepath, filepath.name)
        if warn_msg:
            msg += '\n' + warn_msg
        return {
            'ok': True,
            'message': msg,
            'file_path': str(filepath),
        }
    except Exception as e:
        LOGGER.error('voiceforge.tts.error', str(e), {})
        return {'error': '❌ 合成失败: %s' % e}


@router.route('GET', '/voices')
def _get_voices(params):
    return {'voices': _list_voice_cards()}


@router.route('POST', '/voices')
def _post_voice(params):
    name = (params.get('name') or '').strip()
    reference_id = (params.get('reference_id') or '').strip()

    if not name:
        return {'error': '⚠️ 音色名称不能为空。'}
    if not reference_id:
        return {'error': '⚠️ Fish Audio Voice Model ID 不能为空。'}

    if _find_voice_by_name(name):
        return {'error': '⚠️ 音色名称「%s」已存在，请使用其他名称。' % name}

    tags_str = params.get('tags', '')
    tags = [t.strip() for t in tags_str.split(',') if t.strip()] if tags_str else []

    card = {
        'id': uuid.uuid4().hex[:12],
        'name': name,
        'reference_id': reference_id,
        'description': (params.get('description') or '').strip(),
        'tags': tags,
        'language': params.get('language', 'zh'),
        'model': params.get('model') or _get_default_model(),
        'created_at': int(time.time()),
        'updated_at': int(time.time()),
    }
    _save_voice_card(card)
    LOGGER.info('voiceforge.voice.created', 'voice card created: %s' % name, {})
    return {'ok': True, 'message': '✅ 音色卡「%s」已创建。' % name, 'voice': card}


@router.route('DELETE', '/voices/:id')
def _delete_voice(params):
    voice_id = params.get('id', '')
    card = _get_voice_card(voice_id)
    if not card:
        return {'error': '⚠️ 音色卡不存在。'}
    _delete_voice_card_file(voice_id)
    return {'ok': True, 'message': '✅ 音色卡「%s」已删除。' % card['name']}


@router.route('POST', '/voices/:id/preview')
def _preview_voice(params):
    api_key = _get_api_key()
    if not api_key:
        return {'error': '⚠️ 未配置 API Key，请先到设置页面配置。'}

    voice_id = params.get('id', '')
    card = _get_voice_card(voice_id)
    if not card:
        return {'error': '⚠️ 音色卡不存在。'}

    preview_text = '你好，这是%s的试听样本。Hello, this is a voice preview.' % card['name']

    try:
        filepath, warn_msg = _synthesize(
            preview_text, api_key,
            reference_id=card.get('reference_id', ''),
            model=card.get('model', 's2.1-pro-free'),
            fmt='mp3', speed=1.0,
            prefix='preview_%s' % card['name'],
        )
        msg = '✅ 试听音频已生成\n📁 %s' % filepath
        if warn_msg:
            msg += '\n' + warn_msg
        return {
            'ok': True,
            'message': msg,
            'file_path': str(filepath),
        }
    except Exception as e:
        return {'error': '❌ 试听失败: %s' % e}


@router.route('POST', '/narrate')
def _post_narrate(params):
    api_key = _get_api_key()
    if not api_key:
        return {'error': '⚠️ 未配置 API Key，请先到设置页面配置。'}

    script = params.get('script', '')
    if not script.strip():
        return {'error': '⚠️ 请输入配音脚本。'}

    model = params.get('model') or _get_default_model()
    fmt = params.get('format', 'mp3')

    segments = _parse_narration_script(script)
    if not segments:
        return {'error': '⚠️ 未解析到有效片段。请使用 @音色名: 台词 格式。'}

    # Validate first non-empty line starts with @voice directive
    first_line_is_voice = False
    for line in script.split('\n'):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        first_line_is_voice = bool(re.match(r'^@.+?\s*[:：]', stripped))
        break
    if not first_line_is_voice:
        return {'error': '⚠️ 脚本第一行非空内容必须以 @音色名: 开头。'}

    # Validate voice names
    cards = _list_voice_cards()
    card_map = {c['name']: c for c in cards}
    missing_voices = set()
    for seg in segments:
        if seg['voice_name'] not in card_map:
            missing_voices.add(seg['voice_name'])

    if missing_voices:
        available = '、'.join(['@' + c['name'] for c in cards]) or '（无）'
        return {'error': '⚠️ 找不到音色: %s\n可用音色: %s' % (', '.join(missing_voices), available)}

    # Synthesize each segment
    _ensure_audio_dir()
    all_audio = []
    for i, seg in enumerate(segments):
        card = card_map[seg['voice_name']]
        ref_id = card.get('reference_id', '')
        seg_model = card.get('model', model)
        try:
            LOGGER.info('voiceforge.narrate.seg', 'narrating segment %d/%d (%s)' % (i + 1, len(segments), seg['voice_name']), {})
            audio_data = _call_fish_tts(seg['text'], api_key, ref_id, seg_model, fmt)
            all_audio.append(audio_data)
        except Exception as e:
            return {'error': '❌ 第 %d 段合成失败: %s' % (i + 1, e)}

    # Concatenate
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    safe_text = _safe_filename(segments[0]['text'])
    filename = 'narrate_%s_%s.%s' % (timestamp, safe_text, fmt)
    filepath = AUDIO_OUTPUT_DIR / filename
    with open(filepath, 'wb') as f:
        for audio in all_audio:
            f.write(audio)

    return {
        'ok': True,
        'message': '✅ 配音已生成（%d 段）\n📁 文件路径: `%s`' % (len(segments), filepath),
        'file_path': str(filepath),
        'segments': len(segments),
    }


@router.route('POST', '/settings')
def _post_settings(params):
    # API key from params (no secret:true so value comes through normally)
    api_key = (params.get('fish_audio_api_key') or '').strip()
    if api_key:
        update_state({'fish_audio_api_key': api_key})

    updates = {}
    if params.get('default_model'):
        updates['default_model'] = params.get('default_model')
    # ChatTTS config
    if params.get('chattts_url'):
        updates['chattts_url'] = params.get('chattts_url').strip()
    if params.get('chattts_seed'):
        try:
            updates['chattts_seed'] = int(params.get('chattts_seed'))
        except (ValueError, TypeError):
            pass
    if params.get('chattts_temperature'):
        try:
            updates['chattts_temperature'] = float(params.get('chattts_temperature'))
        except (ValueError, TypeError):
            pass
    if params.get('chattts_top_p'):
        try:
            updates['chattts_top_p'] = float(params.get('chattts_top_p'))
        except (ValueError, TypeError):
            pass
    if params.get('chattts_top_k'):
        try:
            updates['chattts_top_k'] = int(params.get('chattts_top_k'))
        except (ValueError, TypeError):
            pass
    if updates:
        update_state(updates)
    msg = '✅ 设置已保存。'
    if api_key:
        msg += ' API Key 已更新。'
    return {'ok': True, 'message': msg}


# ─── Auto-init Defaults on Module Load ──────────────────────────────
_init_default_voices()


# ─── Entry ────────────────────────────────────────────────────────────
def handle(request):
    return router.handle(request)


# ─── M4 /from-note — 从 remio note 配音 ──────────────────────────────
@router.route('POST', '/from-note')
def _post_from_note(params):
    """Synthesize a remio note's text content to speech.

    Used by content-router / dedao-brain-plus to add voice to notes.
    Reads note markdown via remio SDK, extracts plain text, calls TTS.
    """
    import urllib.request as _urllib

    engine = (params.get('engine') or 'fish-audio').strip()
    if engine not in ENGINES:
        engine = 'fish-audio'

    # ChatTTS is local, doesn't need Fish Audio API key
    api_key = _get_api_key() if engine == 'fish-audio' else ''
    if engine == 'fish-audio' and not api_key:
        return {'error': '⚠️ 未配置 API Key'}

    note_id = (params.get('note_id') or '').strip()
    if not note_id:
        return {'error': '⚠️ 缺少 note_id'}

    # Read note content from remio API
    remio_api = os.environ.get('REMIO_API_URL', 'http://localhost:9123')
    token = os.environ.get('REMIO_AGENT_TOKEN', '')

    req = _urllib.Request(
        '%s/api/notes/%s/content' % (remio_api, note_id),
        headers={'Authorization': 'Bearer ' + token} if token else {},
    )
    try:
        with _urllib.urlopen(req, timeout=30) as resp:
            note_data = json.loads(resp.read())
            text = note_data.get('content', '') or note_data.get('text', '')
    except Exception as e:
        return {'error': '⚠️ 读取笔记失败: %s' % e}

    # Remove crude regex cleaning - preprocessing pipeline handles it
    if not text.strip():
        return {'error': '⚠️ 笔记内容为空'}

    voice_id = params.get('voice_id', '')
    model = params.get('model') or _get_default_model()
    emotion = (params.get('emotion') or '').strip()

    reference_id = ''
    if voice_id:
        card = _get_voice_card(voice_id)
        if card:
            reference_id = card.get('reference_id', '')

    try:
        filepath, warn_msg = _synthesize(text, api_key, reference_id, model,
                                          'mp3', 1.0, prefix='note_%s' % note_id[:8],
                                          emotion=emotion, preprocess=True,
                                          engine=engine)
        msg = '✅ 笔记已配音: `%s`' % filepath.name
        if warn_msg:
            msg += '\n' + warn_msg
        return {'ok': True, 'message': msg, 'file_path': str(filepath),
                'note_id': note_id, 'length': len(text)}
    except Exception as e:
        LOGGER.error('voiceforge.from_note.error', str(e), {})
        return {'error': '❌ 配音失败: %s' % e}


# ─── Routes: Preprocessing & Terms (PRD v1.1) ─────────────────────────
@router.route('POST', '/preprocess')
def _post_preprocess(params):
    """Preprocess text and return cleaned chunks + stats. Preview / debug endpoint."""
    text = (params.get('text') or '').strip()
    if not text:
        return {'error': '⚠️ 请输入要预处理的文本。'}

    enable_markdown = str(params.get('enable_markdown', 'true')).lower() not in ('false', '0', 'no', '')
    enable_terms = str(params.get('enable_terms', 'true')).lower() not in ('false', '0', 'no', '')
    enable_split = str(params.get('enable_split', 'true')).lower() not in ('false', '0', 'no', '')
    try:
        max_chars = int(params.get('max_chars', 400))
    except (ValueError, TypeError):
        max_chars = 400

    _, _, stats = _preprocess_text(text, enable_markdown, enable_terms, enable_split, max_chars)
    return {'ok': True, **stats}


@router.route('GET', '/terms')
def _get_terms(params):
    """List all terms in the dictionary."""
    terms = _load_terms()
    return {'ok': True, 'count': len(terms), 'terms': terms}


@router.route('POST', '/terms')
def _post_term(params):
    """Add a new term to the dictionary."""
    term = (params.get('term') or '').strip()
    replacement = (params.get('replacement') or '').strip()
    if not term or not replacement:
        return {'error': '⚠️ 词条和替换文本都不能为空。'}

    category = (params.get('category') or 'tech').strip()
    case_sensitive = str(params.get('case_sensitive', 'false')).lower() in ('true', '1', 'yes')

    terms = _load_terms()

    # Check for duplicate term
    for t in terms:
        if t.get('term', '').lower() == term.lower():
            return {'error': '⚠️ 词条「%s」已存在。' % term}

    entry = {
        'term': term,
        'replacement': replacement,
        'category': category,
        'case_sensitive': case_sensitive,
    }
    terms.append(entry)
    _save_terms(terms)

    return {'ok': True, 'message': '✅ 术语「%s → %s」已添加' % (term, replacement),
            'term': entry}


@router.route('DELETE', '/terms/:id')
def _delete_term(params):
    """Delete a term by index (passed as :id)."""
    term_id = params.get('id', '')
    terms = _load_terms()
    if not terms:
        return {'error': '⚠️ 术语词典为空。'}

    # :id is the term string for deletion
    original_len = len(terms)
    terms = [t for t in terms if t.get('term', '') != term_id]
    if len(terms) == original_len:
        return {'error': '⚠️ 未找到词条「%s」。' % term_id}

    _save_terms(terms)
    return {'ok': True, 'message': '✅ 词条「%s」已删除' % term_id}


@router.route('GET', '/terms_ui')
def _ui_terms(params):
    """Term dictionary management UI."""
    terms = _load_terms()

    components = [
        {'kind': 'text', 'text': '📖 术语发音词典', 'heading': 2},
        _nav_row(),
        {'kind': 'divider'},
        {'kind': 'text', 'text': '管理 TTS 术语映射——让品牌名/技术术语发对音。',
         'alignment': 'center'},
        {'kind': 'divider'},
        {'kind': 'text', 'text': '➕ 添加术语', 'heading': 4},
        {'kind': 'row', 'items': [
            {'kind': 'input', 'key': 'term', 'label': '术语',
             'placeholder': '如: ComfyUI'},
            {'kind': 'input', 'key': 'replacement', 'label': '替换为',
             'placeholder': '如: Comfy U I'},
        ], 'colCount': 2},
        {'kind': 'row', 'items': [
            {'kind': 'input', 'key': 'category', 'label': '分类',
             'placeholder': 'brand / tech / name', 'value': 'tech'},
            {'kind': 'select', 'key': 'case_sensitive', 'label': '大小写敏感',
             'options': ['false', 'true'], 'value': 'false'},
        ], 'colCount': 2},
        {'kind': 'button', 'label': '添加', 'style': 'primary',
         'action': {'aapp_id': 'voiceforge', 'method': 'POST', 'path': '/terms',
                    'params': {'term': '', 'replacement': '', 'category': '', 'case_sensitive': ''},
                    'prompt': '添加术语词条'}},
        {'kind': 'divider'},
    ]

    if not terms:
        components.append({'kind': 'text', 'text': '📭 词典为空。添加术语后将自动应用于所有 TTS 合成。',
                           'alignment': 'center'})
    else:
        components.append({'kind': 'text', 'text': '📋 已有 %d 个词条' % len(terms),
                           'heading': 4})
        for t in terms:
            components.append({
                'kind': 'card',
                'title': '%s → %s' % (t.get('term', ''), t.get('replacement', '')),
                'content': '分类: %s | 大小写敏感: %s' % (
                    t.get('category', 'tech'), t.get('case_sensitive', False)),
                'actionsPlacement': 'footer',
                'actions': [{'label': '删除', 'style': 'danger',
                             'action': {'aapp_id': 'voiceforge', 'method': 'DELETE',
                                        'path': f"/terms/{t.get('term', '')}",
                                        'params': {'id': t.get('term', '')},
                                        'prompt': f"删除术语 {t.get('term', '')}"}}],
            })

    return {'components': components}
