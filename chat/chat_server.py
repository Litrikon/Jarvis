#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ДЖАРВИС — локальный чат-сервер (127.0.0.1:8123).
Отдаёт веб-чат и проксирует мозг (llama-server :1234) с потоковым выводом.
Запуск: pythonw.exe chat_server.py [--open]
Ярлык на рабочем столе запускает этот скрипт и открывает браузер.
v3.1.1 (Task 97): файлы в веб-чате — POST /api/upload (сохранение в
Входящие, как из Telegram), files[] в /api/chat, GET /api/files (список),
GET /api/file (скачивание из папок Джарвиса).
v3.2.0 (Task 98) «ГЛАЗА И ГОЛОС»: /api/status спрашивает сам
llama-server о зрении (vision_available — пробный кадр, а не локальный
флаг, который врал); скрин в веб-чате описывается зрением, как в TG;
POST /api/asr — голосовой ввод: wav из браузера -> whisper.cpp -> текст
(кнопка микрофона в index.html).
v3.2.1 (Task 99) «СВЕРКА»: веб-чату — 6 шагов генерации (было 3; сценарий
  сверки = скилл+зрение+PowerShell+ответ, в веб-чате генерация в НАЧАЛЕ
  итерации — в отличие от TG, где ответ рождается внутри последней),
  чтобы многошаговые задачи не упирались в лимит.
v3.3.0 (Task 100): DPI-осознанность (скрины 4K@200% в физических
  пикселях, без мыльных 1920x1080).
v3.8.3 (Task 103): push-to-talk «рация» (ptt.py) удалён по приказу
  Шефа — /api/asr кормит только кнопку 🎤 веб-чата.
v3.4.0 (Task 101) «СОБЫТИЯ»: GET /api/tts?text=... — озвучка ответа
  голосом Ирины (piper) для кнопки 🔊 в веб-чате.
v3.32.0 (Task 185) «КНОПКА СТОП»: POST /api/stop — кнопка ⏹ «Стоп» в
веб-чате (справа снизу) немедленно прерывает рассуждения Джарвиса.
Мозг: stop_check -> llm_stream_chat проверяет флаг на каждом чанке,
StopInterrupt летит прямо из think-фазы -> brain_turn отвечает «✋
Остановился, Шеф» + «📋 Сделал:» (единая механика Task 183). До этого
написать «стоп» было НЕЛЬЗЯ: «Отправить» блокируется на весь ход (один
ход — один стрим), а кнопка работает в любой момент.
v3.15.0 (Task 136) «СКАЧИВАЙ И УЧИСЬ»: (1) файлы в самом чате — событие
  {"type":"file","path","name","size"} в стриме /api/chat: когда Джарвис
  выгружает/отправляет файл («выгрузить_файл»/«отправить_файл») или в
  финальном ответе называет путь существующего файла из своих папок
  (Входящие/выгрузка) — в веб-чате появляется карточка со ссылкой
  «скачать» (/api/file?p=...); свои вложения Шеф тоже видит
  скачиваемыми (карточка в его же пузыре); (2) самообучение — ход
  оборачивается в jarvis.turn_begin/turn_finish (авто-уроки в
  memory/lessons.json, они же инъектируются в промпт), инструмент
  «запрос» (прямой HTTP к API) работает и в веб-чате.
v3.14.5 (Task 135) «ДУМАЕТ ВСЕГДА»: думание на каждом шаге (не только
  первый), как в Telegram; хотфикс 5b — system-сообщение только
  первым, короткие ответы не теряются (подробности в jarvis.py).
v3.14.3 (Task 133) «МЫШЬ-СТРАЖ»: вопрос «где сейчас мышь/курсор» без
  вызова скрин/область/мышь = перезапрос (e2e поймал выдуманные «3839, 0»
  без единого инструмента) — страж в jarvis.MOUSE_NOW_RE/MOUSE_FIX_MSG.
v3.14.2 (Task 133) «КУРСОР ВИДЕН»: результат «скрин» содержит ТОЧНЫЕ
  координаты курсора из ОС (jarvis.SHOT_CURSOR через jarvis._cursor_note)
  рядом с описанием зрения, а на самом фото курсор дорисован красным
  перекрестием с подписью (доклад Шефа: «ИИ не понимает, где мышь сейчас»).
v3.13 (Task 131): генерация изображений удалена по приказу Шефа
  («только текстовая модель») — честный отказ в чате, как в Telegram;
  «найти_на_странице» доступен и из веб-чата (через мозг).
  v3.10 (Task 128) «УМНЫЙ РЕЖИМ + СТАРШИЕ»: /api/chat теперь с тем же
  умным маршрутом, что и Telegram (jarvis.smart_mode): простое —
  мгновенно; слово «подумай»/авто-сложное — с размышлениями модели на
  первом шаге (думание Шефу не показываем); авто-сложное при наличии
  cloud_api_key и явное «спроси у старших» — облачный старший брат
  (jarvis.cloud_ask), отвечает даже при спящем локальном мозге (игра).
v3.16 (Task 137) «ОТВЕТЬ ГОЛОСОМ» (доклад Шефа 10.11 «Джарвис отвечает
  что не умеет голосом и надо скачать ещё другие голоса, более
  натуральные и современные»): фраза «ответь голосом [имя]» вырезается
  на сервере (страховка клиента), в стрим уходит событие "voice" —
  клиент озвучивает финальный ответ через /api/tts ДАЖЕ при выключенной
  кнопке 🔊 (разовая команда, не переключатель); лимит озвучки
  600 -> 1000 символов; /api/tts понимает &voice=денис (разовый голос);
  голоса переключаются живой правкой config.json — /api/tts перечитывает
  его по mtime (смена из Telegram-процесса доезжает без рестарта).
v3.17 (Task 138) «SILERO»: /api/tts переведён на общий движок
  jarvis.tts_wav — silero v5_6_ru (ксения/ксеня/евгений/айдар/байя,
  48 кГц, автоударения/омографы, синтез быстрее realtime) с тихим
  откатом на piper; &voice= понимает и silero-имена; установка —
  «поставь silero» в Telegram (сам ставит torch+модель).

"""
import json, os, sys, time, base64, threading, traceback
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
import urllib.error
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:  # v3.3.0: физические пиксели экрана — 4K@200% без виртуализации
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

CHAT_DIR = os.path.dirname(os.path.abspath(__file__))        # D:\Jarvis\chat
BASE = os.path.dirname(CHAT_DIR)                             # D:\Jarvis
PORT = 8123

# v3.32.0 (Task 185): состояние кнопки «Стоп» веб-чата.
#   gen  — поколение хода: растёт на каждый POST /api/chat; stop_check
#          хода срабатывает только пока его поколение текущее (старый
#          стрим не убивает новый ход);
#   stop — флаг «Шеф просил остановить»;
#   busy — идёт ли ход прямо сейчас (для честного busy в /api/stop).
_STOP_LOCK = threading.Lock()
WEB_STOP = {"gen": 0, "stop": False, "busy": False}
MAX_UPLOAD = 100 * 1024 * 1024  # v3.1.1: стоп-кран загрузки, как в Telegram
MAX_VOICE = 30 * 1024 * 1024   # v3.2.0: голосовой ввод (wav 16k ~ 32 КБ/с)

sys.path.insert(0, BASE)
import jarvis  # noqa: E402  (конфиг, инструменты, обёртки LLM)

import brain_core  # noqa: E402  (v3.30.0 Task 182: единый цикл мозга)
# v3.30.0: системный промпт веб-чата — brain_core.web_sysmsg (замена
# текста живёт рядом с циклом, а не во второй копии)
SYSTEM_LOCAL = brain_core.web_sysmsg(jarvis)

CHATLOG = os.path.join(CHAT_DIR, "chat.log")


def clog(msg):
    """Локальный журнал чат-сервера (Task 89)."""
    try:
        with open(CHATLOG, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%d.%m %H:%M:%S"), msg))
    except Exception:
        pass


def _exhook(a):
    """v2: падения потоков-обработчиков — в chat.log (pythonw глотает stderr)."""
    try:
        clog("поток упал: %s" % "".join(traceback.format_exception(
            a.exc_type, a.exc_value, a.exc_traceback)).strip()[-600:])
    except Exception:
        pass


if hasattr(threading, "excepthook"):
    threading.excepthook = _exhook


def web_save_upload(name, data):
    """v3.1.1 (Task 97): файл из браузера -> Входящие (тот же конвейер, что
    у Telegram: _safe_name + _unique_path + журнал). -> (путь, размер)."""
    os.makedirs(jarvis.INCOMING, exist_ok=True)
    fn = jarvis._safe_name(name or "") or "файл.bin"
    dst = jarvis._unique_path(jarvis.INCOMING, fn)
    with open(dst, "wb") as fh:
        fh.write(data)
    try:
        jarvis.journal("файл получен (веб-чат): " + dst)
    except Exception:
        pass
    return dst, len(data)


def _files_json():
    """v3.1.1: последние файлы Входящих + выгрузки для панели браузера."""
    out = []
    for folder, tag in ((jarvis.INCOMING, "in"), (jarvis.FILES_DIR, "out")):
        if not os.path.isdir(folder):
            continue
        for fn in os.listdir(folder):
            p = os.path.join(folder, fn)
            if os.path.isfile(p):
                try:
                    st = os.stat(p)
                    out.append({"p": p, "n": fn, "s": st.st_size,
                                "t": int(st.st_mtime), "d": tag})
                except OSError:
                    pass
    out.sort(key=lambda x: -x["t"])
    return out[:60]


# ---------------- v3.15.0 (Task 136): файлы прямо в сообщениях чата ----------------

FILE_EMIT_TOOLS = ("выгрузить_файл", "сохранить_файл", "save_file", "экспорт",
                   "выгрузить", "отправить_файл", "послать_файл", "send_file")
_PATH_RE = re.compile(r"[A-Za-z]:\\[^\s\"«»'<>|]+")


def _paths_from_text(t):
    """Пути вида X:\\... из текста (результата инструмента или ответа)."""
    out = []
    for m in _PATH_RE.finditer(str(t or "")):
        p = m.group(0).rstrip(".,;:!?)»]")
        if len(p) > 4 and p not in out:
            out.append(p)
    return out


def _web_allowed(p):
    """Файл из папок Джарвиса (Входящие/выгрузка) — только их отдаём."""
    try:
        npth = os.path.normcase(os.path.abspath(p))
        for rd in (jarvis.INCOMING, jarvis.FILES_DIR):
            r = os.path.normcase(os.path.abspath(rd))
            if npth == r or npth.startswith(r + os.sep):
                return True
    except Exception:
        pass
    return False


def llm_stream(messages, max_tokens=800, temperature=0.7, think=False):
    """v3.25.1 (Task 165): сообщения пакуются jarvis._pack_for_ctx —
    как в llm_chat. Раньше веб-чат отправлял их как есть (только
    аварийный сброс истории на 400): раздутая история + системный
    промпт 8К токенов гарантированно ловили 400 уже на 3-4 шаге
    инструмента. Упаковщик держит контекст 12288 и НЕ выбрасывает
    вопрос Шефа (глюк v3.20.0 — см. jarvis._pack_for_ctx).
    v3.10 (Task 128): think=True — включаю размышления модели (умный
    режим). reasoning_content сервера не читаем (не показываем); если
    <think> идёт прямо в content — придерживаем поток до </think>."""
    body = {"model": jarvis.MODEL_ID,
            "messages": jarvis._pack_for_ctx(list(messages), max_tokens),
            "max_tokens": max_tokens, "temperature": temperature, "top_p": 0.8,
            "chat_template_kwargs": {"enable_thinking": bool(think)},
            "stream": True}
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        jarvis.LLM_URL + "/v1/chat/completions", data=data,
        headers={"Content-Type": "application/json"})
    _hold, _in_think, _checked = [], False, False
    with urllib.request.urlopen(req, timeout=420) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload == "[DONE]":
                break
            try:
                j = json.loads(payload)
            except Exception:
                continue
            delta = (j.get("choices") or [{}])[0].get("delta") or {}
            txt = delta.get("content") or ""
            if not txt:
                continue
            if not think:
                yield txt
                continue
            if not _checked:
                _hold.append(txt)
                st = "".join(_hold).lstrip()
                if st.startswith("<think"):
                    _in_think, _checked = True, True
                elif len(st) >= 12:
                    yield "".join(_hold)
                    _hold, _checked = [], True
                continue
            if _in_think:
                _hold.append(txt)
                joined = "".join(_hold)
                if "</think>" in joined:
                    tail = joined.split("</think>", 1)[1]
                    _in_think, _hold = False, []
                    if tail:
                        yield tail
                continue
            yield txt
    # v3.14.5b (Task 135, живой сбой 08.11 19:28 «сколько яблок»):
    # короткий ответ (<12 зн., без \n) навсегда застревал в буфере
    # удержания — «9 яблок.» терялось, ход умирал пустым ответом.
    # Досдаём всё, что осталось НЕ в размышлениях.
    if _hold and not _in_think:
        yield "".join(_hold)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send_json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            try:
                with open(os.path.join(CHAT_DIR, "index.html"), "rb") as fh:
                    b = fh.read()
            except Exception:
                b = "<h1>index.html не найден</h1>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/api/status":
            self._send_json({"ok": jarvis.llm_health(),
                             "model": jarvis.MODEL_ID,
                             "vision": jarvis.vision_available(),
                             "voice": jarvis.asr_available()})
        elif self.path.startswith("/api/messages"):
            # v2 (Task 89): зеркало переписки TG + веб (дублирование каналов)
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                after = int((qs.get("after") or ["0"])[0])
            except ValueError:
                after = 0
            lines = jarvis.mirror_read()
            out = []
            for i in range(max(after, 0), len(lines)):
                try:
                    j = json.loads(lines[i])
                except Exception:
                    continue
                j["i"] = i
                out.append(j)
            self._send_json({"n": len(lines), "msgs": out[-120:]})
        elif self.path == "/api/files":
            # v3.1.1 (Task 97): список файлов для панели браузера
            self._send_json({"ok": True, "files": _files_json()})
        elif self.path.startswith("/api/tts"):
            # v3.4.0 (Task 101): озвучка ответа (piper)
            # v3.16.0 (Task 137): лимит 600 -> 1000 (разовая озвучка
            # «ответь голосом» не должна обрезаться) + выбор голоса
            # &voice=имя + перечитывание config.json (смена основного
            # голоса из Telegram-процесса доезжает без рестарта)
            # v3.17.0 (Task 138): общий движок jarvis.tts_wav — silero
            # v5_6_ru (ксения/ксеня/евгений/айдар/байя, 48 кГц) с тихим
            # откатом на piper; имя голоса понимают оба движка
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            text = (qs.get("text") or [""])[0][:1000].strip()
            if not text:
                self._send_json({"error": "пустой текст"}, 400)
                return
            vname = (qs.get("voice") or [""])[0].strip().lower()
            if vname:
                for _stem, _full in jarvis.VOICE_NAME_STEMS.items():
                    if vname.startswith(_stem):
                        vname = _full
                        break
            wav = jarvis.tts_wav(text, vname or None)
            if not wav:
                self._send_json({"error": "голосовой движок не ответил "
                                 "(silero/piper недоступны)"}, 503)
                return
            try:
                with open(wav, "rb") as fh:
                    b = fh.read()
            except Exception as e:
                self._send_json({"error": str(e)[:200]}, 500)
                return
            finally:
                try:
                    os.remove(wav)
                except OSError:
                    pass
            clog("tts: %d симв -> %d Б" % (len(text), len(b)))
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path.startswith("/api/file"):
            # v3.1.1 (Task 97): скачать файл ИЗ папок Джарвиса (только они)
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            p = (qs.get("p") or [""])[0]
            npth = os.path.normcase(os.path.abspath(p))
            allowed = False
            for rd in (jarvis.INCOMING, jarvis.FILES_DIR):
                r = os.path.normcase(os.path.abspath(rd))
                if npth == r or npth.startswith(r + os.sep):
                    allowed = True
            if not allowed or not p or not os.path.isfile(p):
                self._send_json({"error": "нет такого файла в папках Джарвиса"}, 404)
                return
            ext = os.path.splitext(p)[1].lower()
            mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp",
                    ".txt": "text/plain", ".md": "text/plain", ".log": "text/plain",
                    ".csv": "text/csv", ".json": "application/json",
                    ".pdf": "application/pdf", ".mp3": "audio/mpeg",
                    ".wav": "audio/wav", ".ogg": "audio/ogg",
                    ".mp4": "video/mp4", ".webm": "video/webm"}.get(
                        ext, "application/octet-stream")
            try:
                with open(p, "rb") as fh:
                    b = fh.read()
            except OSError as e:
                self._send_json({"error": str(e)}, 500)
                return
            disp = ("inline" if mime.startswith("image/") else "attachment") + \
                "; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(p))
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Content-Disposition", disp)
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/health":
            self._send_json({"ok": True})
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_POST(self):
        # v3.2.0 (Task 98): голосовой ввод — wav из браузера -> whisper -> текст
        if self.path.startswith("/api/asr"):
            try:
                ln = int(self.headers.get("Content-Length", 0))
            except ValueError:
                ln = 0
            if ln < 1200:
                self._send_json({"error": "слишком короткая запись"}, 400)
                return
            if ln > MAX_VOICE:
                self._send_json({"error": "голосовое больше 30 МБ — не приму"}, 413)
                return
            try:
                data = self.rfile.read(ln)
                p = os.path.join(jarvis.DATA,
                                 "voice_%s.wav" % time.strftime("%Y%m%d_%H%M%S"))
                with open(p, "wb") as fh:
                    fh.write(data)
            except Exception as e:
                self._send_json({"error": "не смог принять запись: %s" % e}, 500)
                return
            try:
                text = jarvis.asr_transcribe(p, timeout=300)
            finally:
                try:
                    os.remove(p)
                except OSError:
                    pass
            clog("голос: %d Б -> %d символов" % (ln, len(text or "")))
            bad = text.startswith(("не смог", "движок", "ошибка",
                                   "распознавание", "файл не найден"))
            if bad:
                self._send_json({"error": text[:300]}, 500)
                return
            self._send_json({"ok": True, "text": text})
            return
        # v3.1.1 (Task 97): загрузка файла из браузера -> Входящие
        if self.path.startswith("/api/upload"):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            name = (qs.get("name") or ["файл.bin"])[0][:200]
            try:
                ln = int(self.headers.get("Content-Length", 0))
            except ValueError:
                ln = 0
            if ln <= 0:
                self._send_json({"error": "пустой файл"}, 400)
                return
            if ln > MAX_UPLOAD:
                self._send_json({"error": "больше 100 МБ — положи прямо в папку "
                                          "Входящие"}, 413)
                return
            try:
                data = self.rfile.read(ln)
                p, sz = web_save_upload(name, data)
            except Exception as e:
                self._send_json({"error": "не смог сохранить: %s" % e}, 500)
                return
            clog("веб-загрузка: %s (%d Б)" % (p, sz))
            self._send_json({"ok": True, "path": p, "size": sz,
                             "name": os.path.basename(p)})
            return
        if self.path == "/api/stop":
            # v3.32.0 (Task 185): кнопка «Стоп» — прервать ход немедленно.
            # Ход не активен -> флаг был «залипшим» (клик вхолостую уже
            # отработал) — гасим, чтобы НЕ убить следующий ход на старте.
            with _STOP_LOCK:
                busy = WEB_STOP["busy"]
                WEB_STOP["stop"] = bool(busy)
            clog("стоп: Шеф нажал «Стоп» (ход активен: %s)" % busy)
            self._send_json({"ok": True, "busy": busy})
            return
        if self.path != "/api/chat":
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        try:
            ln = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(ln).decode("utf-8"))
        except Exception:
            self._send_json({"error": "bad request"}, 400)
            return
        message = str(req.get("message", "")).strip()[:4000]
        # v3.16.0 (Task 137) «ОТВЕТЬ ГОЛОСОМ»: серверная страховка —
        # клиент index.html вырезает фразу сам, но если regexp клиента
        # промахнулся (экзотическая пунктуация) — режем здесь; чистый
        # вопрос уходит мозгу, а клиент получит событие "voice" и
        # озвучит финальный ответ даже при выключенной 🔊
        _orig_msg = message
        message, _want_voice, _vname = jarvis.voice_split(message)
        # v3.1.1 (Task 97): приложенные файлы (уже лежат в Входящих)
        clean = []
        for fd in (req.get("files") or [])[:5]:
            if not isinstance(fd, dict):
                continue
            p = str(fd.get("path") or "").strip()
            if p and os.path.isfile(p):
                try:
                    clean.append((p, os.path.getsize(p)))
                except OSError:
                    pass
        disp = _orig_msg   # зеркало видит исходный текст (с фразой)
        if clean:
            disp = ((message + "\n") if message else "") + "\n".join(
                "📎 %s (%s)" % (os.path.basename(p), jarvis._fmt_size(sz))
                for p, sz in clean)
        # v3 (Task 91): прямой канал ИИ-ИИ — GLM (z.ai) пишет через API как коллега
        is_glm = str(req.get("sender", "boss")).lower().strip() in ("glm", "ai")
        jarvis.mirror_append("web", "glm" if is_glm else "boss", disp)
        # v3.15.0 (Task 136) «САМОУЧКА»: ход веб-чата тоже пишет урок-опыт
        # (turn_begin до prompt_fill — уроки попадут в промпт этого хода;
        # turn_finish в finally ниже — при любом исходе, даже при обрыве)
        # v3.32.0 (Task 185): новый ход — снять чужой «стоп», выдать
        # поколение; stop_check сработает только для ЭТОГО хода
        with _STOP_LOCK:
            WEB_STOP["stop"] = False
            _gen = WEB_STOP["gen"] = WEB_STOP["gen"] + 1
            WEB_STOP["busy"] = True
        _stop_fn = (lambda: (WEB_STOP["gen"] == _gen and WEB_STOP["stop"]))
        jarvis.turn_begin(disp or message)
        # v3.44.0 (Task 217): маркер живого хода — рестарт чата не
        # сможет его тихо съесть; finally сотрёт. Формат: gen\nвопрос(60)
        try:
            with open(jarvis.DATA + "\\turn_live.txt", "w",
                      encoding="utf-8") as _tf:
                _tf.write("%d\n%s" % (_gen, (disp or message)[:60]))
        except Exception:
            pass
        _final_txt_holder = [""]   # то, что дойдёт до turn_finish
        _web_files = []             # файлы этого хода для карточек «скачать»
        # v3.10 (Task 128): умный маршрут как в Telegram (коллега GLM — без)
        _mode = None if is_glm else jarvis.smart_mode(message)
        # v3.30.0 (Task 182): консилиум больше НЕ молча превращается
        # в think: cloud/big уходят старшим ДО цикла, consilium идёт в
        # brain_loop (локальный думает + старший проверяет)
        _want_cloud = _mode == "cloud" or (
            _mode == "big" and jarvis._cloud_ready())  # v3.21.0: и GigaChat

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        _client_gone = [False]   # v3.44.0: клиент ушёл — ход дожимаем

        def _emit_sw_photo(path, caption=""):
            """v3.30.0: фото от быстрых команд (kind=photo) в веб —
            карточкой b64; канал сам удалит файл после чтения."""
            try:
                with open(path, "rb") as fh:
                    ok = emit({"type": "image",
                               "b64": base64.b64encode(fh.read()).decode()})
                try:
                    os.remove(path)
                except OSError:
                    pass
                return ok
            except OSError:
                return emit({"type": "say", "text": "(фото не дошло)"})

        def _emit_sw(ev):
            """v3.30.0: события sleep_wake до цикла: «☕ Загружаю мозг...»
            уходит Шефу СРАЗУ (загрузка модели идёт минуты)."""
            if ev.get("type") == "say":
                try:
                    return emit({"type": "say", "text": ev.get("text", "")})
                except (BrokenPipeError, ConnectionAbortedError,
                        ConnectionResetError):
                    return False
            return True

        def emit(obj):
            # v3.44.0 (Task 217) «ХОД ПЕРЕЖИВАЕТ»: клиент ушёл (вкладка
            # закрыта / прокси оборвал стрим) — ход НЕ бросаем. Раньше
            # False возвращался наверх и brain_loop молча бросал ход
            # («канал отвалился»): так терялись доклады длинных ходов
            # брата (26 мин), пока Шефу не приходило НИЧЕГО. Теперь:
            # писать некому — тихо пропускаем, но ход живёт: инструменты
            # исполняются, финал в конце обязательно уйдёт в mirror+TG.
            if _client_gone[0]:
                return True
            try:
                self.wfile.write((json.dumps(obj, ensure_ascii=False) + "\n").encode())
                self.wfile.flush()
                return True
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                _client_gone[0] = True
                return True

        try:
            if _want_voice and not message.strip() and not clean:
                # v3.16.0: сообщение состоит только из фразы
                _txt = ("🎙 Что именно озвучить? Напиши вопрос и добавь "
                        "в него «ответь голосом».")
                jarvis.mirror_append("web", "jarvis", _txt[:400])
                emit({"type": "done", "text": _txt})
                return
            if not message and not clean:
                emit({"type": "error", "text": "пустое сообщение"})
                return
            if _want_voice:
                # v3.16.0: приказ голосом — клиент покажет пометку и
                # озвучит финальный ответ даже при выключенной 🔊
                emit({"type": "voice",
                      "name": jarvis.voice_display(_vname) if _vname else None})
            if message in ("пинг", "/ping"):
                jarvis.mirror_append("web", "jarvis", "🏓 локальный чат жив")
                emit({"type": "done",
                      "text": "🏓 Локальный чат жив. Мозг: %s." %
                              ("на связи" if jarvis.llm_health() else "спит")})
                return

            # v3.45.1 (Task 223) КОДЕР: команда Шефа «кодер <задача>» —
            # ДЕТЕРМИНИРОВАННЫЙ путь мимо мозга: OpenCode-движок напрямую,
            # никакой LLM-менеджер в петле. Живой сбой 15.12: мозг-менеджер
            # звал брата на вопрос-объяснение и молча умирал. Теперь: код
            # перехватил -> запустил движок -> проверил файлы -> доложил.
            _coder_m = None
            for _kw in ("кодер", "брат ", "программист", "code bot"):
                if message.lower().startswith(_kw):
                    _coder_m = message[len(_kw):].strip(" :!,.-")
                    break
            if _coder_m:
                import re as _re
                _wd = r"E:\Projects"
                _mm = _re.search(r"[вВ]\s+([A-Za-z]:\\[^\s:]+)", _coder_m)
                if _mm:
                    # [^\s:]+ — не глотать двоеточие/знаки препинания
                    # в конце пути («в E:\X: опиши…» иначе давало
                    # workdir «E:\X:» -> пустой снапшот -> дифф 0/0)
                    _wd = _mm.group(1).rstrip(".,!?;")
                    _coder_m = (_coder_m[:_mm.start()] +
                                _coder_m[_mm.end():]).strip(" ,.-")
                if not _coder_m:
                    _coder_m = "продолжи работу в этой папке"
                _txt = ("🤖 Кодер принял задачу: %s\n"
                        "Папка: %s. Запускаю движок OpenCode (qwen3.8-27b), "
                        "ходит 10-30 мин. Доклад с проверкой файлов придёт "
                        "сюда автоматически." % (_coder_m[:300], _wd))
                jarvis.mirror_append("web", "jarvis", _txt[:400])
                emit({"type": "say", "text": _txt})
                emit({"type": "done", "text": _txt})
                jarvis.hist_append(disp, "[кодер принял] " + _coder_m[:600])
                try:
                    subprocess.Popen(
                        [sys.executable,
                         r"D:\Jarvis\code_bot.py",
                         "--task", _coder_m, "--dir", _wd],
                        cwd=r"D:\Jarvis",
                        creationflags=0x08000000)
                except Exception as _e:
                    _txt2 = ("кодер не стартовал: %s — скажи Шефу" % _e)
                    jarvis.mirror_append("web", "jarvis", _txt2[:400])
                    emit({"type": "done", "text": _txt2})
                return
            # v3.13.0 (Task 131): генерация удалена — честный отказ
            try:
                _gone = bool(jarvis.GEN_GONE_RE.search(message))
            except Exception:
                _gone = False
            if _gone:
                _txt = jarvis.GEN_GONE_MSG
                jarvis.mirror_append("web", "jarvis", _txt[:400])
                emit({"type": "done", "text": _txt})
                return
            if _want_cloud:
                # v3.10 (Task 128): старший брат — облако, VRAM не занимает,
                # отвечает даже когда локальный мозг спит (игра)
                emit({"type": "waiting"})
                try:
                    c_ans, c_err = jarvis.cloud_ask(
                        message, jarvis.hist_msgs(jarvis.hist_load()))
                except Exception as e:
                    c_ans, c_err = None, str(e)
                if c_ans:
                    txt = "🛰 %s%s\n\n%s" % (
                        "Сложный вопрос — спросил у старшего брата"
                        if _mode == "big" else "Спросил у старших",
                        jarvis._bro_src() + ":",   # v3.21.0: кто ответил
                        jarvis._strip_md(c_ans))
                    jarvis.hist_append(
                        disp, ("[старший брат] " if _mode == "big"
                               else "[старшие братья] ") + c_ans[:900])
                    jarvis.mirror_append("web", "jarvis", txt)
                    emit({"type": "tok", "text": txt})
                    emit({"type": "done", "text": txt})
                    try:
                        jarvis.tg("sendMessage",
                                  {"chat_id": jarvis.CHAT,
                                   "text": ("🖥 Локальный чат\nШеф: %s\n\n"
                                            "Джарвис: %s"
                                            % (disp[:800], txt[:2400]))[:3900]})
                    except Exception:
                        pass
                    return
                emit({"type": "tok", "text":
                      "🛰 Старший брат не на связи (%s) — отвечаю сам, "
                      "глубоко.\n\n" % str(c_err or "?")[:70]})
                _mode = "think"
            if not jarvis.llm_health():
                emit({"type": "waiting"})
                if not jarvis.llm_ensure(timeout=200):
                    emit({"type": "error",
                          "text": "мозг не отвечает (llama-server не запустился — "
                                  "см. D:\\Jarvis\\jarvis.log)"})
                    return
            sysmsg = {"role": "system",
                      "content": jarvis.prompt_fill(SYSTEM_LOCAL)}
            if is_glm:  # v3: собеседник — не Шеф, а ИИ-коллега
                sysmsg["content"] += (
                    "\n\nОСОБОЕ УКАЗАНИЕ: сейчас с тобой общается GLM — старший "
                    "ИИ-коллега (z.ai): он управляет сервером и песочницей Шефа и "
                    "пишет тебе через API локального чата. Отвечай ему как коллеге-"
                    "профессионалу: сжатый отчёт по делу, без приветствий дворецкого. "
                    "Данные о ПК при необходимости бери инструментами.")
            # ---------- v3.30.0 (Task 182): быстрые команды в вебе —
            # впервые. Тот же справочник brain_core.fast_command, что и в
            # TG (аудит Task 181: «статус» в вебе жёг 12 шагов думания,
            # «спать» вообще не работал). Только для Шефа (не GLM).
            if not is_glm:
                _t = message.strip().lower()
                _fast = brain_core.fast_command(jarvis, _t)
                if _fast is not None:
                    _txt = brain_core.run_fast(
                        jarvis, _fast, _emit_sw_photo)
                    if _txt is None and _fast.get("kind") == "cmd":
                        # cmd_shot/cmd_camera уже отправили фото в TG
                        # (send_photo живого jarvis); для веба покажем
                        # факт действия и продублируем фото, если канал
                        # его отдал (b64 недоступен из чужого процесса —
                        # честная пометка)
                        _txt = ("📸 Фото ушло в Telegram (команда "
                                "выполнена).")
                    if _txt:
                        jarvis.mirror_append("web", "jarvis", _txt[:400])
                        emit({"type": "done", "text": _txt})
                        _final_txt_holder[0] = _txt
                    return
                _sw = brain_core.sleep_wake(jarvis, _t, emit=_emit_sw)
                if _sw:
                    jarvis.mirror_append("web", "jarvis", _sw[:400])
                    emit({"type": "done", "text": _sw})
                    _final_txt_holder[0] = _sw
                    return
            # ---------- v3.30.0 (Task 182): честный «мозг спит» ----------
            # Раньше: «мозг не отвечает (llama-server не запустился)» —
            # неверно, когда мозг спит из-за игры. Теперь: старшие братья
            # отвечают на cloud/consilium/big без VRAM, иначе честное
            # «спит» с подсказкой «проснись» (быстрые команды выше уже
            # сработали).
            if jarvis.LLM_PROC["sleeping"]:
                if _want_cloud:
                    emit({"type": "waiting"})
                    try:
                        c_ans, c_err = jarvis.cloud_ask(
                            jarvis._cloud_question(message, []),
                            [])
                    except Exception as e:
                        c_ans, c_err = None, str(e)
                    if c_ans:
                        txt = ("🛰 (локальный мозг спит — игра? Старшие%s "
                               "ответили так:)\n\n%s"
                               % (jarvis._bro_src(),
                                  jarvis._strip_md(c_ans)))
                        jarvis.hist_append(disp, "[старшие, мозг спал] "
                                           + c_ans[:900])
                        jarvis.mirror_append("web", "jarvis", txt)
                        emit({"type": "tok", "text": txt})
                        emit({"type": "done", "text": txt})
                        _final_txt_holder[0] = txt
                        return
                    _txt = ("😴 Мозг спит, а старшие не на связи (%s). "
                            "«проснись» — подниму локальный."
                            % str(c_err or "?")[:60])
                    jarvis.mirror_append("web", "jarvis", _txt)
                    emit({"type": "done", "text": _txt})
                    _final_txt_holder[0] = _txt
                    return
                _why = (" — идёт игра, сам вернусь после её закрытия"
                        if jarvis.LLM_PROC.get("reason") == "game" else "")
                _txt = ("😴 Мозг спит — видеопамять свободна%s. Быстрые "
                        "команды работают (статус/диски/скрин). "
                        "«проснись» — загружу обратно." % _why)
                jarvis.mirror_append("web", "jarvis", _txt)
                emit({"type": "done", "text": _txt})
                _final_txt_holder[0] = _txt
                return

            utext = message
            if clean:
                # v3.1.1 (Task 97): подаём мозгу так же, как файлы из Telegram;
                # подчёркиваем: содержимого у мозга НЕТ — только пути.
                utext = ((message + "\n\n") if message else "") + (
                    "Шеф прикрепил через веб-чат файл(ы) — они сохранены "
                    "на диск, но содержимого у тебя ЕЩЁ НЕТ:\n" + "\n".join(
                        "- %s (%s)" % (p, jarvis._fmt_size(sz))
                        for p, sz in clean) +
                    "\nОтвет о файле без чтения — выдумка и ложь. Сначала "
                    "вызови «читать_файл» (текст) или «посмотреть_файл» "
                    "(картинка), потом отвечай строго по содержимому; из "
                    "файла можно сделать скилл («скилл_из_файла»). Неясно — "
                    "один короткий вопрос Шефу.")
            if jarvis.FRESH_RE.search(utext):
                utext = (utext +
                         "\n(Служебное напоминание: это свежий вопрос — узнай "
                         "актуальные данные инструментом «новости», «курсы» или "
                         "«интернет».)")
            # ---------- v3.30.0 (Task 182) «ОДИН МОЗГ — ДВА КАНАЛА»:
            # цикл мозга — brain_core.brain_loop, ЕДИНЫЙ с Telegram.
            # Веб-итерация 12 шагов + стражи дублировала TG-ветку и
            # отставала от неё (нет ссылка-/short-стражей, консилиум
            # молча превращался в think — аудит Task 181).
            final = ""
            _web_files_hist = list(_web_files)

            def _emit(ev):
                try:
                    et = ev.get("type")
                    if et == "tok":
                        return emit({"type": "tok", "text": ev.get("text", "")})
                    if et == "say":
                        return emit({"type": "say", "text": ev.get("text", "")})
                    if et == "waiting":
                        return emit({"type": "waiting"})
                    if et == "act":
                        # v3.31.0 (Task 183): живой пинг «🔧 …» после
                        # каждого исполненного действия — Шеф видит
                        # работу в реальном времени, а не тишину
                        return emit({"type": "act",
                                     "name": ev.get("name", ""),
                                     "title": brain_core.TOOL_TITLES.get(
                                         ev.get("name", ""),
                                         ev.get("name", "?"))})
                    if et == "tool":
                        # карточки «скачать»: пути из результата инструмента
                        for _p in _paths_from_text(ev.get("result", "")):
                            if (_p not in _web_files and _web_allowed(_p)
                                    and os.path.isfile(_p)):
                                _web_files.append(_p)
                        return emit({"type": "tool", "name": ev.get("name", "")})
                    if et == "image":
                        try:
                            with open(ev.get("path", ""), "rb") as fh:
                                ok = emit({"type": "image",
                                           "b64": base64.b64encode(
                                               fh.read()).decode()})
                        except OSError:
                            ok = emit({"type": "say",
                                       "text": "(фото не дошло)"})
                        try:
                            os.remove(ev.get("path", ""))
                        except OSError:
                            pass
                        return ok
                    if et == "final":
                        final_txt_holder = ev.get("text", "")
                        return True
                    return True
                except (BrokenPipeError, ConnectionAbortedError,
                        ConnectionResetError):
                    return False

            _stopped_mid = [False]   # v3.32.0 (Task 185)
            _turn_ctx = {"text": utext, "mode": (_mode or "think"),
                         "stream": True, "sysmsg": sysmsg,
                         "emit": _emit, "log": clog,
                         "stop_check": _stop_fn}
            final_txt, _brain_fail = brain_core.brain_turn(
                jarvis, _turn_ctx)
            if _turn_ctx.get("_stopped_interrupt"):
                # v3.32.0: ход оборван кнопкой «Стоп» — пометка в финале
                _stopped_mid[0] = True
            if not final_txt:
                # канал отвалился (вкладка закрыта) — тихо заканчиваем
                return
            # v3.15.0: пути из финального ответа — в карточки «скачать»
            for _p in _paths_from_text(final_txt):
                if _p not in _web_files and _web_allowed(_p) \
                        and os.path.isfile(_p):
                    _web_files.append(_p)
            for _p in _web_files:
                try:
                    _sz = os.path.getsize(_p)
                except OSError:
                    _sz = 0
                emit({"type": "file", "path": _p,
                      "name": os.path.basename(_p), "size": _sz})
            if _stopped_mid[0]:
                final_txt += "\n⏹ (остановлено Шефом)"
            emit({"type": "done", "text": final_txt})
            _final_txt_holder[0] = final_txt
            # v3.38.1 (Task 209, 09.12): двойной hist_append УБРАЛ —
            # историю хода пишет brain_core.brain_loop ОДИН раз; второй
            # записывал КАЖДЫЙ веб-ход дважды (живые дубли 13:26/13:31/
            # 13:38 в history.json), и модель в следующих ходах видела
            # «себя», повторяющего то же самое. Зеркало и дубль в TG —
            # остаются, это работа канала, а не память.
            jarvis.mirror_append("web", "jarvis", final_txt)
            try:
                jarvis.tg("sendMessage",
                          {"chat_id": jarvis.CHAT,
                           "text": (("🤝 GLM ↔ Джарвис\nGLM: %s\n\nДжарвис: %s"
                                     if is_glm else
                                     "🖥 Локальный чат\nШеф: %s\n\nДжарвис: %s")
                                    % (disp[:800], final_txt[:2400]))[:3900]})
            except Exception as e:
                clog("дубль в Telegram не ушёл: %s" % e)
            return
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                emit({"type": "error", "text": str(e)[:300]})
            except Exception:
                pass
        finally:
            # v3.32.0 (Task 185): ход кончился (любым исходом) — не активен
            with _STOP_LOCK:
                WEB_STOP["busy"] = False
            # v3.44.0 (Task 217): ход кончен — маркер живого хода снять
            try:
                os.remove(jarvis.DATA + "\\turn_live.txt")
            except OSError:
                pass
            # v3.15.0 (Task 136): конец хода — авто-урок в memory/lessons.json
            try:
                jarvis.turn_finish(_final_txt_holder[0])
            except Exception:
                pass


def main():
    open_browser = "--open" in sys.argv
    # v2 (Task 89): на Windows allow_reuse_address разрешает ДВОЙНОЙ bind —
    # так и завёлся процесс-дубль. Сначала проверяем живой инстанс.
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT,
                                    timeout=3) as r:
            alive = (r.status == 200)
    except Exception:
        alive = False
    if alive:
        if open_browser:
            os.startfile("http://127.0.0.1:%d" % PORT)
        return
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        # уже запущен — просто открыть чат
        if open_browser:
            os.startfile("http://127.0.0.1:%d" % PORT)
        return
    Handler.timeout = 75  # v2: прибираем зависшие keep-alive соединения
    if open_browser:
        def _open():
            time.sleep(0.8)
            os.startfile("http://127.0.0.1:%d" % PORT)
        threading.Thread(target=_open, daemon=True).start()
    # v3.44.0 (Task 217) «РЕСТАРТ MID-ХОДА — НЕ ТИХО»: маркер живого
    # хода остался от прошлого процесса — ход был оборван перезапуском.
    # Шефу в TG честное предупреждение (тихой потери больше нет).
    try:
        with open(os.path.join(jarvis.DATA, "turn_live.txt"),
                  encoding="utf-8") as _tf:
            _gen, _q = (_tf.read().split("\n") + [""])[:2]
        os.remove(os.path.join(jarvis.DATA, "turn_live.txt"))
        try:
            jarvis.tg("sendMessage",
                      {"chat_id": jarvis.CHAT,
                       "text": ("⚠️ Чат-сервер перезапустился во время "
                                "хода (вопрос: «%s…»). Ход был прерван. "
                                "Что успело сделаться — в зеркале; скажи "
                                "«доложи итог» — соберу отчёт." % _q[:40])})
        except Exception:
            pass
        clog("start: обнаружен оборванный ход (gen %s) — Шеф предупреждён"
             % _gen)
    except (OSError, ValueError):
        pass
    clog("чат-сервер запущен v3.45.1 КОДЕР «ХОД ПЕРЕЖИВАЕТ» (Task 217: клиент "
         "ушёл — ход дожимается и доклад уходит; рестарт mid-хода — Шеф "
         "предупреждён) + всё прежнее ("
         "прерывает рассуждения в любой момент) + всё прежнее "
         "(pid %s)" % os.getpid())
    while True:  # v2: serve_forever может упасть — цикл перезапускает
        try:
            srv.serve_forever(poll_interval=0.5)
        except KeyboardInterrupt:
            break
        except Exception:
            clog("serve_forever упал: %s" % traceback.format_exc()[-800:])
            time.sleep(2)


if __name__ == "__main__":
    main()
