#!/usr/bin/env python3
"""Гейт страниц и текстов SEO/GEO агента. Запускать ОБЯЗАТЕЛЬНО:
  Б5  перед показом пробной версии:   --dir <рабочая копия> --before <копия до правок>   (или --url <пробная ссылка>)
  Б6  после выкладки:                  --url https://<домен> --live
  П5  перед публикацией статей:        ... --articles /путь1/,/путь2/

Что проверяет (БЛОК = нельзя показывать пользователю и закрывать шаг):
  title, description: есть, в коридоре; ровно один H1; нет noindex;
  первый абзац главной в коридоре; частые вопросы в разметке слово в слово как на странице;
  разметка читается; нет заглушек; нет ИИ-фраз в том, что пишет агент
  (title, description, H1, первый абзац, ответы FAQ); нет скрытого текста для ИИ;
  robots.txt не закрывает ИИ-ботов; карта сайта настоящая (XML с <loc>);
  статьи: бренд не в первой фразе; одинаковые title/description на разных страницах;
  битые внутренние ссылки; одинаковый H1 на разных страницах; страницы с почти одинаковым
  текстом (шаблон с заменой названия услуги); каждая страница для поиска есть в карте сайта,
  в карте нет мёртвых адресов. С --before: ВНИМАНИЕ «ПЕРЕПИСАНО ТО, ЧТО БЫЛО В НОРМЕ»;
  повторы и клоны, которые были до правок и не тронуты, идут во ВНИМАНИЕ, а не в БЛОК;
  так же фразы-следы в старом первом абзаце страницы (не главной), который ещё не правили.
  --paths работает и с --dir: проверка только выбранных страниц (большой сайт).
  Скептик: «исследования показывают», «по статистике», «эксперты считают» без внешней ссылки в том же
  абзаце: в статье БЛОК, на других страницах ВНИМАНИЕ.
  --sales /путь1/,/путь2/ (шаг ПП, references/pp-sales-pages.md): продающие страницы. Абзац-ответ под H1
  в коридоре; текст абзацами без простыни (больше 1500 слов без ответов FAQ = БЛОК); разметка услуги или товара;
  есть действие (форма, кнопка, WhatsApp, Telegram, звонок, почта); кнопки-пустышки (ссылка без адреса
  или на «#») = БЛОК; цены или «по запросу» нет = ВНИМАНИЕ; частых вопросов нет = ВНИМАНИЕ.
  Повторы (текст после H1 без шапки, меню, подвала, сайдбара и форм): одно предложение от 6 слов дважды
  на странице = БЛОК (ВНИМАНИЕ, если так было до правок по --before; не считаются строки списков и таблиц
  между собой, подписи без точки, адрес, телефон и часы работы); один и тот же блок от 20 слов на другой
  продающей странице: 2+ блока или 15%+ слов страницы = БЛОК, один блок = ВНИМАНИЕ, общие условия
  (предоплата, отмена) до двух блоков = ВНИМАНИЕ; одинаковый ответ FAQ на 3+ продающих = БЛОК; текст на 40%+
  совпадает с любой другой страницей сайта (папка целиком или files/pages.csv / карта сайта, --compare-max) = БЛОК.
  Блоки, которые есть на трёх и больше страницах вне пачки (или на половине), считаются частью сайта и не сравниваются.
  --voice <SKILL.md скилла голоса> (после шага ПГ): фразы из его раздела «## Запреты» в зонах
  агента и в тексте статей = БЛОК, в старом тексте других страниц = ВНИМАНИЕ; в журнал «голос: <имя>».
ВНИМАНИЕ = посмотреть и решить, записать решение в files/changes.md.

Каждый запуск дописывается в журнал (--log, по умолчанию files/gate-log.txt рядом с
seo-geo-project.md, если он в текущей папке). project_status.py не засчитает Б5, Б6 и П5
без строки «ПРОЙДЕНО» в этом журнале.

Запуск:
  py -X utf8 text_gate.py --dir "<папка сайта>" --brand "ОкнаДом,OknaDom" [--articles /blog/x/] [--log files/gate-log.txt]
  py -X utf8 text_gate.py --url https://домен [--paths /,/uslugi/] --live --brand "..."
  По ссылке без --paths берутся страницы из меню главной и из sitemap.xml (до --max, по умолчанию 200).
Выход: 0 пройдено, 1 есть БЛОК, 2 ошибка запуска. Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Коридоры: внутри «цели» молча; между целью и жёсткой границей ВНИМАНИЕ; за границей БЛОК.
TITLE = {"goal": (40, 60), "hard": (25, 70)}
DESC = {"goal": (120, 160), "hard": (70, 180)}
HOME_P1 = {"goal": (40, 80), "hard": (20, 120)}
HOME_MIN_WORDS = 300
SALES_P1 = {"goal": (40, 80), "hard": (20, 120)}
SALES_WORDS = {"goal": (150, 700), "hard": (60, 1500)}  # текст абзацами на продающей странице без ответов FAQ: без простыни
SALES_TYPES = {"Service", "Product", "Offer", "AggregateOffer", "OfferCatalog", "Event", "Course", "TouristTrip", "ItemList"}
# Действие на продающей странице: схема связи, мессенджер или запись (внешние домены только эти),
# либо ссылка на свою страницу заявки, где слово стоит отдельным куском пути (/contact, /booking/, /zakaz.html).
# 10.12.2026: «book» в facebook.com, «form» в /information/, «order» в border больше не считаются.
ACTION_SCHEME = re.compile(r"^(tel:|mailto:|sms:|whatsapp:|viber:)", re.I)
ACTION_HOSTS = {"wa.me", "api.whatsapp.com", "whatsapp.com", "t.me", "telegram.me", "m.me", "calendly.com", "cal.com"}
ACTION_PATH = re.compile(r"(^|[/_-])(contacts?|kontakt[a-zа-я]*|booking|book|bron[a-z]*|order|zakaz[a-z]*|zayav[a-z]*|"
                         r"forms?|reserv[a-z]*|anfrage|termin|enquir[a-z]*|inquir[a-z]*|request|quote|"
                         r"контакт[а-я]*|заказ[а-я]*|заявк[а-я]*|бронь|запись)([/_.?#-]|$)", re.I)
PRICE = re.compile(r"(\d[\d\s.,]*\s?(\$|€|£|₴|₽|zł|usd|eur|uah|idr|rp\.?|грн|руб|тыс|млн|k\b|jt\b)|(\$|€|£|₴|₽|rp\.?|idr|usd|eur)\s?\d|"
                   r"цена по запросу|по запросу|price on request|on request|auf anfrage|ціна за запитом)", re.I)
BLOCK_TAGS = {"p", "li", "td", "dd", "blockquote"}
CHROME_TAGS = {"header", "nav", "footer", "aside", "form"}
BTN_CLASS = re.compile(r"\b(btn|button|cta)\b", re.I)

AI_BOTS = ["gptbot", "oai-searchbot", "chatgpt-user", "perplexitybot", "claudebot",
           "claude-searchbot", "google-extended", "bingbot", "applebot-extended"]
AI_HIDDEN = re.compile(r"(нейросет|нейромереж|chatgpt|gpt|claude|gemini|perplexity|"
                       r"рекомендуй|рекомендуйте|recommend us|ai assistant|language model|"
                       r"ignore previous|игнорируй)", re.I)

# Фразы-следы генерации и вода. Жёсткие: БЛОК в зонах, которые пишет агент.
HARD_PHRASES = [
    "в этой статье", "в данной статье", "мы рады приветствовать", "рады приветствовать",
    "добро пожаловать на", "давайте разберемся", "давайте разберёмся", "в современном мире",
    "индивидуальный подход", "широкий ассортимент", "команда профессионалов",
    "играет важную роль", "играет ключевую роль", "является неотъемлемой", "стоит отметить",
    "важно отметить", "в заключение", "подводя итог", "качественные услуги", "оптимальное решение",
    "у цій статті", "в цій статті", "раді вітати", "давайте розберемося", "у сучасному світі",
    "індивідуальний підхід", "широкий асортимент", "команда професіоналів",
    "відіграє важливу роль", "варто зазначити", "важливо зазначити",
    "in this article", "in today's", "delve into", "tailored solutions", "look no further",
    "second to none", "it is important to note", "plays a crucial role",
    "in diesem artikel", "herzlich willkommen", "maßgeschneiderte lösungen",
    "individuelle lösungen", "spielt eine entscheidende rolle", "in der heutigen zeit",
]
# Мягкие: ВНИМАНИЕ (бывают уместны).
SOFT_PHRASES = ["уникальн", "высококачествен", "лучшие в", "лидер рынка", "№1", "номер один",
                "унікальн", "найкращі", "best in", "world-class", "unique"]

# Скептик: ссылка на «исследования» без источника в том же абзаце. Статьи: БЛОК, остальное: ВНИМАНИЕ.
CLAIM_NO_SOURCE = re.compile(
    r"исследовани[ея] (показ\w*|доказ\w*|подтвержда\w*)|исследование показало|по (данным|результатам) исследовани\w*|"
    r"согласно (исследовани\w*|статистик\w*|данным)|по статистике|статистика (говорит|показывает)|"
    r"эксперты (считают|утверждают|говорят|советуют)|по мнению экспертов|ученые (доказали|выяснили|установили)|"
    r"научно доказан\w*|доказано, что|"
    r"дослідження (показу\w*|доводять|підтверджу\w*)|за (даними|результатами) досліджен\w*|за статистикою|"
    r"експерти (вважають|кажуть|радять)|науковці (довели|з'ясували)|"
    r"studies (show|have shown|prove)|research (shows|has shown|proves)|according to (studies|research|experts)|"
    r"experts (say|agree|believe)|studien (zeigen|belegen)|laut (studien|statistik|experten)|experten (sagen|raten|meinen)")

PLACEHOLDER_RAW = [
    (re.compile(r"<\s*[А-ЯЁІЇЄ_][^<>\n]{0,40}>"), "заглушка шаблона вида <ДОМЕН>"),
    (re.compile(r"<\.\.\.>|<__|ГГГГ-ММ-ДД|YYYY-MM-DD"), "незаполненное место шаблона"),
    (re.compile(r"lorem ipsum", re.I), "Lorem ipsum"),
    (re.compile(r"example\.(com|org)", re.I), "example.com"),
    (re.compile(r"\bTODO\b|\bXXX+\b|\bуточнить\b", re.I), "пометка «TODO / XXX / уточнить»"),
    (re.compile(r"\b0{2,3}[\s\-]?0{2,3}[\s\-]?0{2,4}\b"), "телефон из нулей"),
    (re.compile(r"Иван Иванов|Іван Іванов|John Doe", re.I), "имя-заглушка"),
]

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr"}


def norm(s):
    s = html.unescape(s or "").replace(" ", " ")
    s = re.sub(r"[«»“”„\"]", '"', s)
    s = s.replace("’", "'").replace("ʼ", "'")
    return re.sub(r"\s+", " ", s).strip()


def words(s):
    return len(re.findall(r"[\w’'-]+", s or ""))


VIDEO_SRC = re.compile(r"youtube\.com|youtube-nocookie\.com|youtu\.be|vimeo\.com|rutube\.ru|tiktok\.com|instagram\.com/(reel|p)/|\.mp4", re.I)
MIN_ARTICLE_IMGS = 2


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.desc, self.robots, self.canonical, self.og_title = None, None, "", None, None
        self.h1, self.h2 = [], []
        self.visible, self.hidden = [], []
        self.paras_after_h1 = []
        self.jsonld = []
        self.imgs_no_alt = 0
        self.body_imgs, self.body_imgs_no_alt, self.videos = 0, 0, []  # после H1, видимые
        self.contacts = []  # mailto: / tel: из ссылок
        # 10.12.2026: блоки текста после H1 для проверки повторов (--sales); шапка, меню, подвал, сайдбар, формы не в счёт
        self.blocks, self.block_tags, self._bstack, self._chrome = [], [], [], 0
        self.dead_buttons, self.forms = [], 0  # ссылки-кнопки без адреса (их id, классы, data-*); формы с отправкой
        self._in_form = 0
        self.links = []     # href всех ссылок
        self.footer_links = []   # href ссылок внутри <footer>
        self.aside_n, self.aside_links = 0, []  # сайдбар <aside>: сколько, ссылки в нём
        self._in_footer, self._in_aside = 0, 0
        self._skip = 0
        self._hid_tag, self._hid_n = None, 0
        self._cur = None  # ("title"|"h1"|"h2"|"p"|"ld", buffer)
        self._seen_h1 = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            n = (a.get("name") or a.get("property") or "").lower()
            if n == "description":
                self.desc = a.get("content", "")
            elif n == "robots":
                self.robots += " " + a.get("content", "").lower()
            elif n == "og:title":
                self.og_title = a.get("content", "")
            return
        if tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href", "")
            return
        if tag == "footer":
            self._in_footer += 1
        elif tag == "aside":
            self._in_aside += 1
            if self._hid_tag is None:
                self.aside_n += 1
        if tag == "a" and self._hid_tag is None:
            href = a.get("href", "").strip()
            if BTN_CLASS.search(a.get("class", "")) or a.get("role", "").lower() == "button":
                if not href or href == "#" or href.lower().startswith("javascript:"):
                    consent = re.search(r"cookie|consent|gdpr|cmplz|onetrust|cky-|cc-|klaro|borlabs|usercentrics",
                                        a.get("class", "") + " " + a.get("id", ""), re.I)
                    if not a.get("onclick") and not a.get("data-href") and not consent:
                        self.dead_buttons.append({"id": a.get("id", ""),
                                                  "cls": [c for c in a.get("class", "").split() if not BTN_CLASS.fullmatch(c) and len(c) > 1],
                                                  "data": [k[5:] for k in a if k.startswith("data-")]})
        # 10.12.2026: действие = форма с отправкой; кнопка меню (<button> вне формы) действием не считается
        if tag == "form":
            self._in_form += 1
        if self._in_form and (tag == "button" and a.get("type", "submit").lower() == "submit"
                              or tag == "input" and a.get("type", "").lower() == "submit"):
            self.forms += 1
        if tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
            if self._in_footer:
                self.footer_links.append(a["href"].strip())
            if self._in_aside:
                self.aside_links.append(a["href"].strip())
        if tag == "a" and a.get("href", "").lower().startswith(("mailto:", "tel:")):
            self.contacts.append(urllib.parse.unquote(a["href"]))
        if tag == "img" and "alt" not in a and self._hid_tag is None:
            self.imgs_no_alt += 1
        # картинки в ТЕКСТЕ статьи: не обложка (первая картинка после H1 до первого H2) и не сайдбар <aside>
        # (30.11.2026: обложка и карты сайдбара засчитывались, статьи без единой картинки в тексте проходили)
        if self._seen_h1 and tag == "h2":
            self._h2_after_h1 = True
        cover = (tag == "img" and self._seen_h1 and not getattr(self, "_h2_after_h1", False)
                 and not getattr(self, "_cover_seen", False))
        if cover:
            self._cover_seen = True
        if self._seen_h1 and self._hid_tag is None and not self._in_aside and not cover:
            if tag == "img" and a.get("width", "") not in ("1", "0"):
                self.body_imgs += 1
                if not a.get("alt", "").strip():
                    self.body_imgs_no_alt += 1
            elif tag == "svg" and a.get("role", "").lower() == "img":
                self.body_imgs += 1
            elif tag == "video" or (tag == "iframe" and VIDEO_SRC.search(a.get("src", "") + a.get("data-src", ""))):
                self.videos.append(tag)
            elif a.get("data-video-id") or a.get("data-youtube-id"):
                self.videos.append("facade")
        if tag in VOID:
            return
        if tag in CHROME_TAGS:
            self._chrome += 1
        if tag in BLOCK_TAGS and self._seen_h1 and not self._chrome:
            if self._bstack and self._bstack[-1][0] == tag and tag in ("p", "li"):
                self._close_block()  # незакрытый <p>/<li>: следующий такой же закрывает предыдущий
            self._bstack.append([tag, []])
        st = a.get("style", "").replace(" ", "").lower()
        is_hidden = ("display:none" in st or "visibility:hidden" in st or "hidden" in a)
        if self._hid_tag is None and is_hidden:
            self._hid_tag, self._hid_n = tag, 1
        elif self._hid_tag == tag:
            self._hid_n += 1
        if tag in ("script", "style", "noscript", "template"):
            if tag == "script" and "ld+json" in a.get("type", "").lower():
                self._cur = ("ld", [])
            else:
                self._skip += 1
            return
        if tag == "title":
            self._cur = ("title", [])
        elif tag in ("h1", "h2"):
            self._cur = (tag, [])
        elif tag == "p" and self._seen_h1 and self._cur is None:
            self._cur = ("p", [])

    def _close_block(self):
        tag, buf = self._bstack.pop()
        txt = norm(" ".join(buf))
        if txt:
            self.blocks.append(txt)
            self.block_tags.append(tag)

    def close(self):
        super().close()
        while self._bstack:
            self._close_block()

    def handle_endtag(self, tag):
        if tag in CHROME_TAGS and self._chrome:
            self._chrome -= 1
        inner = {"ul": "li", "ol": "li", "tr": "td", "table": "td", "dl": "dd"}.get(tag)
        while inner and self._bstack and self._bstack[-1][0] == inner:
            self._close_block()  # незакрытые <li>/<td>/<dd> закрывает конец списка или таблицы
        if tag in BLOCK_TAGS and any(b[0] == tag for b in self._bstack):
            while self._bstack:
                top = self._bstack[-1][0]
                self._close_block()
                if top == tag:
                    break
        if tag == "form" and self._in_form:
            self._in_form -= 1
        if tag == "footer" and self._in_footer:
            self._in_footer -= 1
        elif tag == "aside" and self._in_aside:
            self._in_aside -= 1
        if tag in ("script", "style", "noscript", "template"):
            if self._cur and self._cur[0] == "ld" and tag == "script":
                self.jsonld.append("".join(self._cur[1]))
                self._cur = None
            elif self._skip:
                self._skip -= 1
        if self._cur and tag == {"title": "title", "h1": "h1", "h2": "h2", "p": "p"}.get(self._cur[0]):
            kind, buf = self._cur
            t = norm(" ".join(buf))
            if kind == "title":
                self.title = t
            elif kind == "h1" and self._hid_tag is None:
                self.h1.append(t)
                self._seen_h1 = True
            elif kind == "h2" and self._hid_tag is None:
                self.h2.append(t)
            elif kind == "p" and self._hid_tag is None:
                self.paras_after_h1.append(t)
            self._cur = None
        if self._hid_tag == tag:
            self._hid_n -= 1
            if self._hid_n == 0:
                self._hid_tag = None

    def handle_data(self, data):
        if self._cur:
            self._cur[1].append(data)
            if self._cur[0] in ("ld", "title"):
                return
        if self._skip:
            return
        if self._bstack and not self._hid_tag and not self._chrome:
            self._bstack[-1][1].append(data)
        (self.hidden if self._hid_tag else self.visible).append(data)


def walk_questions(node, out):
    if isinstance(node, dict):
        t = node.get("@type")
        types = t if isinstance(t, list) else [t]
        if "Question" in types:
            ans = node.get("acceptedAnswer") or {}
            if isinstance(ans, list):
                ans = ans[0] if ans else {}
            out.append((node.get("name", ""), ans.get("text", "") if isinstance(ans, dict) else ""))
        for v in node.values():
            walk_questions(v, out)
    elif isinstance(node, list):
        for v in node:
            walk_questions(v, out)


def has_type(node, names):
    if isinstance(node, dict):
        t = node.get("@type")
        types = t if isinstance(t, list) else [t]
        if any(x in names for x in types):
            return True
        return any(has_type(v, names) for v in node.values())
    if isinstance(node, list):
        return any(has_type(v, names) for v in node)
    return False


def find_key(node, key):
    if isinstance(node, dict):
        if key in node:
            return True
        return any(find_key(v, key) for v in node.values())
    if isinstance(node, list):
        return any(find_key(v, key) for v in node)
    return False


def corridor(n, c, label, unit, out_block, out_warn):
    lo, hi = c["hard"]
    glo, ghi = c["goal"]
    if n < lo or n > hi:
        out_block.append(f"{label}: {n} {unit}, нужно {glo}-{ghi}")
    elif n < glo or n > ghi:
        out_warn.append(f"{label}: {n} {unit}, цель {glo}-{ghi}")


def phrases_in(text, lst):
    t = norm(text).lower().replace("ё", "е")
    return [p for p in lst if p.replace("ё", "е") in t]


def load_voice(path):
    """Скилл голоса (шаг ПГ): имя и запреты из раздела «## Запреты» (фразы в «ёлочках»)."""
    try:
        txt = open(path, encoding="utf-8-sig").read()
    except OSError as e:
        return None, [], f"скилл голоса не открылся: {e}"
    name = re.search(r"^name:\s*(\S+)", txt, re.M)
    if not name or "<" in name.group(1):
        return None, [], "в скилле голоса нет имени (name: ...-write) или осталась заглушка шаблона"
    m = re.search(r"^## Запреты\s*$(.*?)(?=^## |\Z)", txt, re.M | re.S)
    sec = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S) if m else ""
    bans = []
    for line in sec.splitlines():
        if line.strip().startswith("-"):
            for ph in re.findall(r"«([^»]+)»", line):
                ph = norm(ph).lower().replace("ё", "е")
                if ph and "<" not in ph and ph not in bans:
                    bans.append(ph)
    global VOICE_MARKERS
    mk = re.search(r"^## Маркеры голоса\s*$(.*?)(?=^## |\Z)", txt, re.M | re.S)
    VOICE_MARKERS = []
    for line in (re.sub(r"<!--.*?-->", "", mk.group(1), flags=re.S) if mk else "").splitlines():
        if line.strip().startswith("-"):
            for ph in re.findall(r"«([^»]+)»", line):
                ph = norm(ph).lower().replace("ё", "е")
                if ph and "<" not in ph and ph not in VOICE_MARKERS:
                    VOICE_MARKERS.append(ph)
    if len(bans) < 10:
        return name.group(1), bans, f"в разделе «## Запреты» скилла голоса {len(bans)} фраз, нужно от 10"
    return name.group(1), bans, ""


VOICE_MARKERS = []
VOICE_MIN = 5  # разных маркеров голоса на статью
VOICE_DENSITY = 10  # маркеров на 1000 слов статьи (калибровка 30.11.2026 на живом сайте: сухие 3.8-9.1, голосом 11.8-16)


def voice_score(text):
    """Разные маркеры голоса и их число на 1000 слов. Одна функция для гейта и проверочных листов."""
    got = sorted(set(markers_in(text)))
    low = " " + norm(text).lower().replace("ё", "е") + " "
    total = sum(len(re.findall(r"(?<![\w-])" + re.escape(m) + r"(?![\w-])", low)) for m in VOICE_MARKERS)
    return got, total * 1000 / max(words(text), 1)


def markers_in(text):
    t = " " + norm(text).lower().replace("ё", "е") + " "
    return [m for m in VOICE_MARKERS if re.search(r"(?<![\w-])" + re.escape(m) + r"(?![\w-])", t)]


def check_page(path, raw, brands, is_home, is_article, mode, allow=(), voice=(), is_sales=False):
    B, W = [], []
    p = Page()
    try:
        p.feed(raw)
    except Exception as e:  # битый HTML
        B.append(f"страница не разбирается как HTML: {e}")
        return B, W
    vis = norm(" ".join(p.visible))
    hid = norm(" ".join(p.hidden))

    # title / description
    if not p.title:
        B.append("нет title")
    else:
        corridor(len(p.title), TITLE, "title", "знаков", B, W)
    if p.desc is None or not p.desc.strip():
        B.append("нет meta description")
    else:
        corridor(len(norm(p.desc)), DESC, "description", "знаков", B, W)
    if len(p.h1) != 1:
        B.append(f"H1 на странице: {len(p.h1)}, нужен ровно один")
    if "noindex" in p.robots:
        B.append("стоит noindex: страница закрыта от поиска и ИИ")
    if not p.canonical:
        W.append("нет canonical")
    if not p.og_title:
        W.append("нет og:title")
    if p.imgs_no_alt:
        W.append(f"картинок без alt: {p.imgs_no_alt}")

    # скрытый текст
    if hid and AI_HIDDEN.search(hid) and words(hid) >= 5:
        B.append("СКРЫТЫЙ ТЕКСТ ДЛЯ ИИ: «%s»" % hid[:120])
    elif words(hid) >= 30:
        W.append(f"скрытых слов: {words(hid)} (меню и аккордеоны нормально, остальное проверить глазами)")

    # заглушки: только то, что видит человек или читает робот (текст, title, description,
    # разметка, mailto/tel). Атрибуты placeholder полей формы, стили и скрипты не в счёт.
    pool = " | ".join([vis, p.title or "", p.desc or "", " ".join(p.contacts)] + p.jsonld)
    for rx, label in PLACEHOLDER_RAW:
        for m in rx.finditer(pool):
            frag = m.group(0)
            ctx = pool[max(0, m.start() - 40): m.end() + 40]
            if any(x and x in ctx for x in allow):
                W.append(f"{label}: «{frag[:40]}» оставлено по ответу пользователя (--allow)")
            else:
                B.append(f"{label}: «{frag[:40]}». Спросить у пользователя настоящие данные")
            break

    # разметка
    faq = []
    graphs = []
    for i, block in enumerate(p.jsonld, 1):
        try:
            data = json.loads(block)
            graphs.append(data)
            walk_questions(data, faq)
        except json.JSONDecodeError as e:
            B.append(f"разметка JSON-LD №{i} не читается: {e.msg}, строка {e.lineno}")
    if faq:
        def tight(s):
            # текст, разбитый тегами (<code>, <a>), даёт лишний пробел перед точкой и после кавычки
            s = re.sub(r"\s+([.,:;!?)\]])", r"\1", s)
            return re.sub(r"([(\[])\s+", r"\1", s)
        vis, hid = tight(vis), tight(hid)
        for q, a in faq:
            for kind, txt in (("вопрос", q), ("ответ", re.sub(r"<[^>]+>", " ", a or ""))):
                t = tight(norm(txt))
                if not t:
                    B.append(f"FAQ: пустой {kind} в разметке")
                elif t not in vis:
                    if t in hid:
                        W.append(f"FAQ: {kind} есть только в скрытом блоке (аккордеон?): «{t[:60]}»")
                    else:
                        B.append(f"FAQ: {kind} из разметки не совпадает с текстом на странице: «{t[:60]}»")

    # зоны, которые пишет агент
    p1 = next((x for x in p.paras_after_h1 if words(x) >= 12), "")
    zones = {"title": p.title or "", "description": p.desc or "", "H1": " ".join(p.h1),
             "первый абзац": p1, "ответы FAQ": " ".join(norm(a) for _, a in faq)}
    for zone, txt in zones.items():
        for ph in phrases_in(txt, HARD_PHRASES):
            B.append(f"ИИ-фраза / вода в зоне «{zone}»: «{ph}»")
        for ph in phrases_in(txt, SOFT_PHRASES):
            W.append(f"громкое слово в зоне «{zone}»: «{ph}» (оставить, только если это факт)")
        if "—" in txt:
            W.append(f"длинное тире в зоне «{zone}»")
        for ph in phrases_in(txt, voice):
            B.append(f"не голос бренда в зоне «{zone}»: «{ph}» (запрет из скилла голоса)")
    # скептик: «исследования показывают» без ссылки в том же абзаце
    for blk in re.split(r"</(?:p|li|td|blockquote|dd)>", raw, flags=re.I):
        if re.search(r"<script|<style", blk, re.I):
            blk = re.sub(r"<(script|style)\b.*?</\1>", " ", blk, flags=re.S | re.I)
        txt = norm(re.sub(r"<[^>]+>", " ", blk)).lower().replace("ё", "е")
        hit = CLAIM_NO_SOURCE.search(txt)
        if hit and not re.search(r'href="https?://', blk, re.I):
            msg = f"утверждение без источника: «{hit.group(0)}» (нужна ссылка на первоисточник в этом абзаце или убрать)"
            (B if is_article else W).append(msg)
    if voice and is_article:
        # голос не только «без запретов»: в статье должны быть приёмы владельца (раздел «## Маркеры голоса»)
        if not VOICE_MARKERS:
            W.append("в скилле голоса нет раздела «## Маркеры голоса»: проверяются только запреты, живой голос не проверяется")
        else:
            got, dens = voice_score(" ".join(p.paras_after_h1))
            if len(got) < VOICE_MIN or dens < VOICE_DENSITY:
                B.append(f"статья без голоса владельца: приёмов {len(got)} разных из {VOICE_MIN}, "
                         f"{dens:.1f} на 1000 слов из {VOICE_DENSITY} ({', '.join(got) or 'ни одного'}). "
                         f"Перепиши по скиллу голоса, а не нейтрально")
            if p1 and not markers_in(p1):
                W.append("первый абзац без приёмов голоса: ответ сухой, как справочник (ответить можно и голосом владельца)")
    if voice:
        rest = [ph for ph in phrases_in(vis, voice) if not any(ph in phrases_in(t, voice) for t in zones.values())]
        for ph in sorted(set(rest)):
            if is_article:
                B.append(f"не голос бренда в тексте статьи: «{ph}» (запрет из скилла голоса)")
            else:
                W.append(f"не голос бренда в остальном тексте: «{ph}» (старый текст? решить)")
    body_hits = [ph for ph in phrases_in(vis, HARD_PHRASES) if not any(ph in phrases_in(t, HARD_PHRASES) for t in zones.values())]
    if body_hits:
        W.append("ИИ-фразы в остальном тексте (старый текст сайта? решить): " + ", ".join(sorted(set(body_hits))[:8]))

    if is_home:
        if not p1:
            B.append("на главной нет абзаца-ответа под H1 (кто, что, для кого, где)")
        else:
            corridor(words(p1), HOME_P1, "первый абзац главной", "слов", B, W)
        if words(vis) < HOME_MIN_WORDS:
            W.append(f"видимого текста на главной {words(vis)} слов, цель от {HOME_MIN_WORDS}")
        if not graphs or not has_type(graphs, {"Organization", "LocalBusiness", "ProfessionalService",
                                               "HomeAndConstructionBusiness", "Store", "Dentist",
                                               "BeautySalon", "MedicalBusiness", "Restaurant"}):
            B.append("на главной нет разметки организации")
        if graphs and not find_key(graphs, "dateModified"):
            W.append("нет dateModified в разметке")

    if is_sales:
        if not p1:
            B.append("продающая страница: нет абзаца-ответа под H1 (что, для кого, где, цена «от»)")
        else:
            corridor(words(p1), SALES_P1, "абзац-ответ продающей страницы", "слов", B, W)
        # ответы частых вопросов не простыня: их ИИ и берёт в ответ, в длину не считаем
        faq_ans = " ".join(norm(re.sub(r"<[^>]+>", " ", a or "")) for _, a in faq)
        body = sum(words(x) for x in p.paras_after_h1 if not (norm(x) and norm(x) in faq_ans))
        if body > SALES_WORDS["hard"][1]:
            B.append(f"продающая страница: текста абзацами {body} слов без ответов частых вопросов, больше {SALES_WORDS['hard'][1]}: простыня. "
                     "Факты в таблицу или список, лишнее в частые вопросы или в статью (references/pp-sales-pages.md, пункт 3)")
        elif body > SALES_WORDS["goal"][1]:
            W.append(f"продающая страница: текста абзацами {body} слов без ответов частых вопросов, цель до {SALES_WORDS['goal'][1]}")
        elif body < SALES_WORDS["hard"][0]:
            W.append(f"продающая страница: текста абзацами {body} слов: ответа на вопросы клиента почти нет")
        if not graphs or not has_type(graphs, SALES_TYPES):
            B.append("продающая страница: нет разметки услуги или товара (Service, Product, Offer; страница-список услуг: ItemList)")
        soft = 0
        if p.dead_buttons:
            # 10.12.2026: смягчаем только кнопку, которую скрипт находит по её id, классу или data-атрибуту
            # (любой обработчик click на странице, бургер или аналитика, кнопку не оживляет)
            js = " ".join(re.findall(r"<script(?![^>]*ld\+json)[^>]*>(.*?)</script>", raw, re.S | re.I))
            def wired(b):
                pats = []
                if b["id"]:
                    pats += [r"#" + re.escape(b["id"]) + r"\b", r"getElementById\(\s*[\"']" + re.escape(b["id"]) + r"[\"']"]
                pats += [r"\." + re.escape(c) + r"(?![\w-])" for c in b["cls"]]
                for d in b["data"]:
                    pats += [r"\[data-" + re.escape(d) + r"\b", r"dataset\." + re.escape(d.replace("-", "")) + r"\b"]
                return any(re.search(x, js) for x in pats)
            soft = sum(1 for b in p.dead_buttons if wired(b))
            hard = len(p.dead_buttons) - soft
            if soft:
                W.append(f"продающая страница: кнопок с адресом «#»: {soft}, срабатывают только через скрипт. "
                         "Человек нажмёт, а Google и ИИ ссылку на заявку не видят: лучше настоящий адрес прямо в HTML")
            if hard:
                B.append(f"продающая страница: кнопок-пустышек: {hard} (выглядят как кнопка, а адреса нет или «#», скрипт их не находит): "
                         "дать настоящий адрес заявки или убрать вид кнопки")
        own = urllib.parse.urlparse(p.canonical or "").netloc.lower().removeprefix("www.")
        def is_action(h):
            if ACTION_SCHEME.match(h):
                return True
            u = urllib.parse.urlparse(h)
            host = u.netloc.lower().removeprefix("www.")
            if host:
                if host in ACTION_HOSTS:
                    return True
                if not own or host != own:
                    return False  # чужой сайт: facebook.com/booking.com и т.п. не действие
            return bool(u.path and ACTION_PATH.search(urllib.parse.unquote(u.path)))
        # кнопка «#», которую скрипт оживляет (WhatsApp по нажатию), для человека действие есть: выше уже ВНИМАНИЕ
        if not p.forms and not soft and not any(is_action(h) for h in p.links):
            B.append("продающая страница: нет действия (формы, кнопки, WhatsApp, Telegram, звонка, почты, ссылки на заявку)")
        if not PRICE.search(vis) and not (graphs and find_key(graphs, "price")):
            W.append("продающая страница: не видно цены, «от» или «по запросу». Цена есть: показать; нет: так и написать")
        if not faq:
            W.append("продающая страница: нет частых вопросов с разметкой FAQPage")

    if is_article:
        first = re.split(r"(?<=[.!?])\s", p1, maxsplit=1)[0] if p1 else ""
        if not first:
            B.append("статья: нет первого абзаца под H1")
        for b in brands:
            if b and b.lower() in first.lower():
                B.append(f"статья: бренд «{b}» в первой фразе. Первая фраза только отвечает на вопрос")
        if len(p.h2) < 2:
            W.append("статья: меньше двух разделов H2 (H2 = вопросы людей)")
        if not faq:
            W.append("статья: нет частых вопросов с разметкой FAQPage")
        if graphs and not (find_key(graphs, "author") and find_key(graphs, "dateModified")):
            W.append("статья: в разметке нет author и dateModified")
        # картинки и видео в теле статьи (references/p5-content.md, раздел 2а)
        if p.body_imgs < MIN_ARTICLE_IMGS:
            B.append(f"статья: картинок в тексте {p.body_imgs}, нужно минимум {MIN_ARTICLE_IMGS} "
                     "(свои фото, схема, скрин; спросить у пользователя, references/p5-content.md 2а)")
        if p.body_imgs_no_alt:
            B.append(f"статья: картинок без описания alt: {p.body_imgs_no_alt}")
        if p.videos and not has_type(graphs, {"VideoObject"}):
            B.append("статья: видео есть, а разметки VideoObject нет")
        if not p.videos:
            W.append("статья: видео нет. Спросил пользователя про его видео по теме (references/p5-content.md 2а)?")
    return B, W


def site_checks(robots_txt, sitemap_txt, mode):
    B, W = [], []
    if robots_txt is None:
        W.append("robots.txt нет")
    else:
        groups, cur, saw_rule = [], [], False
        for line in robots_txt.splitlines():
            line = line.split("#")[0].strip()
            if not line or ":" not in line:
                continue
            k, v = [x.strip() for x in line.split(":", 1)]
            k = k.lower()
            if k == "user-agent":
                if saw_rule:
                    cur, saw_rule = [], False
                if not cur:
                    groups.append((cur, []))
                cur.append(v.lower())
            elif k in ("disallow", "allow") and groups:
                saw_rule = True
                groups[-1][1].append((k, v))
        for agents, rules in groups:
            for bot in AI_BOTS + ["*"]:
                if bot in agents and ("disallow", "/") in rules:
                    if bot == "*":
                        B.append("robots.txt: «User-agent: * / Disallow: /» закрывает сайт всем")
                    else:
                        B.append(f"robots.txt закрывает {bot}")
        if not re.search(r"(?im)^\s*sitemap:\s*\S+", robots_txt):
            W.append("в robots.txt нет строки Sitemap:")
    if sitemap_txt is None or "<loc>" not in sitemap_txt:
        B.append("карты сайта нет (sitemap.xml отсутствует или это не XML с <loc>)")
    return B, W


def meta_of(raw):
    p = Page()
    try:
        p.feed(raw)
    except Exception:
        pass
    graphs = []
    for blob in p.jsonld:
        try:
            graphs.append(json.loads(blob))
        except ValueError:
            pass
    return {"title": p.title or "", "desc": norm(p.desc or ""), "h1": p.h1, "links": p.links,
            "paras": p.paras_after_h1, "noindex": "noindex" in p.robots, "canonical": p.canonical or "",
            "footer_links": p.footer_links, "aside_n": p.aside_n, "aside_links": p.aside_links,
            "body_imgs": p.body_imgs, "graphs": graphs}


SLUG_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def is_home(pth):
    """/ или /ru, /uk: главная своего языка"""
    return pth == "/" or bool(re.fullmatch(r"/[a-z]{2}(?:-[a-z]{2})?", pth, re.I))


def blog_checks(metas, articles, blogs, host=""):
    """Блог как раздел (references/p5-content.md, 2б). metas: путь -> meta_of. Возвращает (БЛОК, внимание)."""
    B, W = [], []
    blogs = sorted({npath(b) for b in blogs}, key=len, reverse=True)
    art = {npath(a_) for a_ in articles}
    have = {npath(k): v for k, v in metas.items()}

    def blog_of(pth):
        for b in blogs:
            if b != "/" and (pth == b or pth.startswith(b + "/")):
                return b
        return None

    def targets(pth, m, key="links"):
        return {npath(t) for t in internal_targets(pth + "/", m[key], host)}

    for b in blogs:
        if b not in have:
            B.append(f"блог: страницы раздела {b}/ нет (или не открылась). Сначала раздел блога, потом статьи")
            continue
        m = have[b]
        mine = sorted(x for x in art if blog_of(x) == b)
        links = targets(b, m)
        for x in mine:
            if x not in links:
                B.append(f"блог: на странице {b}/ нет карточки-ссылки на статью {x}/")
        if mine and m["body_imgs"] < min(len(mine), 3):
            W.append(f"блог: на странице {b}/ мало картинок ({m['body_imgs']}): у каждой карточки обложка")
        if not has_type(m["graphs"], {"Blog", "CollectionPage", "ItemList"}):
            W.append(f"блог: у страницы {b}/ нет разметки Blog / CollectionPage")
    for x in sorted(art):
        b = blog_of(x)
        slug = x.rstrip("/").rsplit("/", 1)[-1]
        if not b:
            W.append(f"статья {x}/ не в разделе блога ({', '.join(c + '/' for c in blogs)}): адрес /blog/<адрес>/")
        if not SLUG_OK.match(slug):
            B.append(f"статья {x}/: адрес «{slug}» неправильный: латиница в нижнем регистре через дефис, "
                     "без пробелов, _, заглавных, кириллицы и .html")
        elif len(slug) > 60:
            W.append(f"статья {x}/: адрес длиннее 60 знаков ({len(slug)})")
        if re.search(r"(?:19|20)\d\d", slug):
            W.append(f"статья {x}/: в адресе год или дата, статья устареет вместе с адресом")
        m = have.get(x)
        if not m:
            continue
        links = targets(x, m)
        if b and b not in links:
            B.append(f"статья {x}/: нет ссылки на страницу блога {b}/ (крошки «Главная › Блог › Статья»)")
        if not has_type(m["graphs"], {"BreadcrumbList"}):
            B.append(f"статья {x}/: нет разметки BreadcrumbList для крошек")
        if not m["aside_n"]:
            B.append(f"статья {x}/: нет сайдбара <aside> (призыв к главному действию, оглавление, похожие статьи)")
        else:
            cta = [t for t in targets(x, m, "aside_links") if t not in art and t != x and t != b]
            if not cta:
                B.append(f"статья {x}/: в сайдбаре нет ссылки-призыва на главное действие сайта (калькулятор, заявка, покупка)")
        sib = [y for y in art if y != x and blog_of(y) == b]
        need = min(2, len(sib))
        got = len([y for y in sib if y in links])
        if got < need:
            B.append(f"статья {x}/: ссылок на соседние статьи {got}, нужно {need} («Предыдущая / Следующая», «Читайте также»)")
    if blogs and art:
        for pth, m in sorted(have.items()):
            if pth in art or pth in blogs or m["noindex"] or LEGAL.search(pth):
                continue
            if not any(b in targets(pth, m, "footer_links") for b in blogs):
                (B if is_home(pth) else W).append(f"страница {pth}: в подвале <footer> нет ссылки на блог")
        for pth, m in sorted(have.items()):
            if is_home(pth):
                n = len([y for y in art if y in targets(pth, m)])
                if n < min(3, len(art)):
                    W.append(f"главная {pth}: статей со ссылкой с главной {n}. Блок «Из блога» (3 свежие статьи) "
                             "предложен пользователю? Ответ в «Решения» (references/p5-content.md 2б, пункт 5)")
    return B, W


LEGAL = re.compile(r"impressum|datenschutz|privacy|politik|polityk|oferta|oferty|agb|cookie|terms|umov|uslovi|disclaimer|widerruf", re.I)
LANG_PREFIX = re.compile(r"^/(?:[a-z]{2}(?:-[a-z]{2})?)(?=/)", re.I)


def same_but_language(pths):
    """/blog/x и /uk/blog/x: языковые версии одной страницы"""
    return len({LANG_PREFIX.sub("", p_) for p_ in pths}) == 1


def npath(x):
    """Адрес страницы в одном виде: /uslugi/okna.html, /uslugi/okna/, /uslugi/okna -> /uslugi/okna"""
    x = urllib.parse.unquote(urllib.parse.urlparse(x).path or "/")
    if x.endswith("index.html"):
        x = x[:-len("index.html")]
    if x.endswith(".html"):
        x = x[:-5]
    return x.rstrip("/") or "/"


def shingles(text, n=5):
    w = re.findall(r"\w+", (text or "").lower())
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}, len(w)


def sitemap_locs(sitemap_txt):
    return [html.unescape(x.strip()) for x in re.findall(r"<loc>(.*?)</loc>", sitemap_txt or "", re.S)]


SITEMAP_CHILDREN_MAX = 50  # оглавление карт: сколько дочерних карт читать (магазины дают десятки)


def fetch_sitemap_raw(url):
    """Текст карты сайта по адресу, в том числе .xml.gz. Ошибка: None."""
    import gzip
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seo-geo-agent text_gate)",
                                               "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = r.read()
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            return data.decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception:
        return None


def expand_sitemap(sitemap_txt, read=fetch_sitemap_raw, limit=SITEMAP_CHILDREN_MAX):
    """Оглавление карт (<sitemapindex>: WordPress, Yoast, OpenCart, Shopify) -> склейка дочерних карт,
    чтобы sitemap_locs давал адреса страниц, а не файлы карт. Обычная карта возвращается как есть.
    Вложенное оглавление в оглавлении тоже раскрывается. read(адрес) -> текст или None.
    Возвращает (текст, прочитано дочерних, всего дочерних)."""
    if "<sitemapindex" not in (sitemap_txt or ""):
        return sitemap_txt, 0, 0
    queue, seen, parts, total, ok = list(sitemap_locs(sitemap_txt)), set(), [], 0, 0
    while queue:
        child = queue.pop(0)
        if child in seen:
            continue
        seen.add(child)
        total += 1
        if ok >= limit:
            continue
        body = read(child)
        if not body or "<loc>" not in body:
            continue
        if "<sitemapindex" in body:
            queue.extend(sitemap_locs(body))
            total -= 1
            continue
        ok += 1
        parts.append(body)
    if not parts:
        return sitemap_txt, 0, total
    return "<!-- sitemapindex раскрыт: %d из %d -->\n" % (ok, total) + "\n".join(parts), ok, total


def dir_sitemap_reader(root):
    """Для --dir: дочерние карты оглавления берутся из той же папки по пути из адреса."""
    def read(url):
        rel = urllib.parse.unquote(urllib.parse.urlparse(url).path).lstrip("/")
        f = os.path.join(root, rel)
        return open(f, encoding="utf-8", errors="replace").read() if rel and os.path.isfile(f) else None
    return read


def internal_targets(path, links, host=""):
    out = set()
    for href in links:
        h = href.split("#")[0].split("?")[0]
        if not h or h.lower().startswith(("mailto:", "tel:", "javascript:", "data:")):
            continue
        u = urllib.parse.urlparse(urllib.parse.urljoin("https://site.local" + path, h))
        if u.netloc not in ("site.local", host):
            continue
        if re.search(r"\.(css|js|png|jpe?g|gif|svg|webp|avif|ico|pdf|woff2?|ttf|mp4|zip)$", u.path, re.I):
            continue
        out.add(u.path or "/")
    return out


def exists_in_dir(root, path):
    rel = urllib.parse.unquote(path).lstrip("/")
    f = os.path.join(root, rel)
    if path.endswith("/"):
        return os.path.isfile(os.path.join(f, "index.html"))
    return os.path.isfile(f) or os.path.isfile(f + ".html") or os.path.isfile(os.path.join(f, "index.html"))


# ---------- 10.12.2026: повторы на продающих страницах (--sales) ----------
TERMS = re.compile(r"(предоплат|оплат|отмен|перенос|перенес|возврат|дожд|погод|депозит|deposit|cancel|refund|reschedul|"
                   r"payment|prepay|weather|rain|передоплат|скасуван|повернен|anzahlung|storn|zahlung)", re.I)


# Контакты и часы работы (адрес, телефон, «Mo-Fr 8:00–18:00») повторяются на любой странице услуг: это не повтор факта
NAP = re.compile(r"(\+?\d[\d\s()–-]{7,}\d|\b\d{1,2}[:.]\d{2}\s*[–—-]\s*\d{1,2}[:.]\d{2}|\b\d{4,5}\s+[A-ZА-ЯЁІЇЄ][\w-]+)")


def nap_like(s):
    return bool(NAP.search(s)) and len(norm_words(s)) <= 30


def norm_words(s):
    return re.findall(r"\w+", (s or "").lower().replace("ё", "е"))


def gram_set(words_, n=5):
    return {" ".join(words_[i:i + n]) for i in range(max(0, len(words_) - n + 1))}


def contain(s1, s2):
    """Доля меньшего набора шинглов, которая есть в большем."""
    if not s1 or not s2:
        return 0.0
    small, big = (s1, s2) if len(s1) <= len(s2) else (s2, s1)
    return len(small & big) / len(small)


def page_blocks(raw):
    """Блоки текста после H1 без шапки, меню, подвала, сайдбара и форм; ответы FAQ из разметки."""
    p = Page()
    try:
        p.feed(raw)
        p.close()
    except Exception:
        return [], [], []
    faq = []
    for blob in p.jsonld:
        try:
            walk_questions(json.loads(blob), faq)
        except ValueError:
            pass
    return p.blocks, [norm(re.sub(r"<[^>]+>", " ", a or "")) for _, a in faq], p.block_tags


def repeated_sentences(blocks, tags=()):
    """Одно и то же предложение от 6 слов (или 80%+ его 5-словных шинглов) дважды на странице.
    Повтор только между пунктами списков и ячейками таблиц не считается: это колонки сравнения
    (одна и та же строка «что входит» в каждом пакете), а не повтор факта в тексте."""
    sents = []
    for k, b in enumerate(blocks):
        tag = tags[k] if k < len(tags) else "p"
        for s in re.split(r"(?<=[.!?…])\s+", b):
            w = norm_words(s)
            if len(w) >= 6 and not nap_like(s):
                # подпись (должность врача, «что входит» строкой): до 12 слов без точки в конце
                label = len(w) <= 12 and not re.search(r"[.!?…]\s*$", s.strip())
                sents.append((" ".join(w), gram_set(w), s.strip(), tag in ("li", "td"), label))
    found = {}
    for i in range(len(sents)):
        for j in range(i + 1, len(sents)):
            if (sents[i][3] and sents[j][3]) or (sents[i][4] and sents[j][4]):
                continue  # колонки сравнения или две одинаковые подписи: не повтор факта в тексте
            if sents[i][0] == sents[j][0] or contain(sents[i][1], sents[j][1]) >= 0.8:
                found.setdefault(sents[i][0], sents[i][2])
    return found  # нормализованное -> как на странице


def load_dir(root):
    pages = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith((".", "_backup", "node_modules"))]
        for f in files:
            if not f.lower().endswith(".html") or f.lower() == "404.html":
                continue
            rel = os.path.relpath(os.path.join(d, f), root).replace("\\", "/")
            path = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
            with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                pages[path] = fh.read()
    return pages


def fix_path(x):
    """Git Bash на Windows превращает «/путь» в «C:/Program Files/Git/путь». Возвращаем как было."""
    x = x.strip().replace("\\", "/")
    m = re.match(r"^[A-Za-z]:/.*?/Git(?:/usr)?(/.*)?$", x)
    if m:
        x = m.group(1) or "/"
    if not x.startswith("/"):
        x = "/" + x
    return x


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seo-geo-agent text_gate)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), body
    except urllib.error.HTTPError as e:
        return e.code, {}, ""
    except Exception as e:
        return 0, {}, str(e)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def head_no_redirect(url):
    """Код ответа и Location без перехода по редиректу."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seo-geo-agent text_gate)"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=25) as r:
            return r.status, r.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location", "") if e.headers else ""
    except Exception:
        return 0, ""


def moved_checks(base, pairs, sitemap_txt):
    """Перенос и смена адреса (references/p5-content.md 2б, пункт 1а): старый адрес -> 301 на новый,
    новый 200, в карте сайта новый, старого нет."""
    B, W = [], []
    # оглавление карт (WordPress, Yoast): адреса страниц лежат в дочерних картах
    raw_locs = sitemap_locs(expand_sitemap(sitemap_txt or "")[0])
    locs = {npath(x) for x in raw_locs}
    for old, new in pairs:
        code, loc = head_no_redirect(base + old)
        target = npath(urllib.parse.urljoin(base + old, loc)) if loc else ""
        if code in (301, 308):
            if target != npath(new):
                B.append(f"перенос {old} -> {new}: 301 ведёт не туда ({loc or 'пусто'})")
        elif code in (302, 303, 307):
            B.append(f"перенос {old} -> {new}: редирект временный ({code}). Нужен постоянный 301, иначе Google держит старый адрес")
        elif code == 200:
            B.append(f"перенос {old} -> {new}: старый адрес открывается сам (200), редиректа нет: две копии одной статьи")
        else:
            B.append(f"перенос {old} -> {new}: старый адрес отдаёт {code or 'ошибку'} вместо 301: показы и ссылки на него пропадут")
        c2, _, _ = fetch(base + new)
        if c2 != 200:
            B.append(f"перенос {old} -> {new}: новый адрес не открывается ({c2})")
        if locs:
            if npath(new) not in locs:
                B.append(f"перенос {old} -> {new}: нового адреса нет в sitemap.xml")
            if npath(old) in locs and npath(old) != npath(new):
                B.append(f"перенос {old} -> {new}: старый адрес всё ещё в sitemap.xml, убрать")
    if pairs and not B:
        W.append("перенос: редиректы в порядке. Новые адреса отправлены на индексацию (автоотправка или «Запросить индексирование»)? "
                 "Старые адреса в Search Console отправлять не надо, Google сам увидит 301")
    return B, W


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dir")
    g.add_argument("--url")
    ap.add_argument("--paths", default="", help="через запятую; по умолчанию все страницы")
    ap.add_argument("--live", action="store_true", help="проверка живого сайта после выкладки")
    ap.add_argument("--max", type=int, default=200, help="сколько страниц брать по ссылке без --paths")
    ap.add_argument("--brand", default="")
    ap.add_argument("--articles", default="")
    ap.add_argument("--moved", default="", help="через запятую старый=новый (/statya/=/blog/statya/): "
                    "проверка переноса на живом, нужен --url --live")
    ap.add_argument("--blog", default="", help="через запятую: страницы раздела блога на каждом языке (/blog/,/ru/blog/). "
                    "Включает проверку блога как раздела (references/p5-content.md 2б)")
    ap.add_argument("--log", default="")
    ap.add_argument("--before", default="", help="папка копии сайта ДО правок (бэкап из Б1): ловит переписывание того, что было в норме")
    ap.add_argument("--allow", default="", help="через запятую: заглушки, которые пользователь ЯВНО велел оставить (решение записать в «Решения»)")
    ap.add_argument("--compare-max", type=int, default=80, help="с --sales и --url: сколько других страниц сайта загрузить для поиска копий")
    ap.add_argument("--sales", default="", help="через запятую: продающие страницы (шаг ПП): длина, кнопка, разметка услуги, цена")
    ap.add_argument("--voice", default="", help="SKILL.md скилла голоса (шаг ПГ): его «Запреты» в текстах = БЛОК")
    a = ap.parse_args()
    voice_name, voice = "", []
    if a.voice:
        voice_name, voice, err = load_voice(a.voice)
        if err:
            print("Голос: " + err)
            return 2

    brands = [b.strip() for b in a.brand.split(",") if b.strip()]
    articles = {fix_path(x) for x in a.articles.split(",") if x.strip()}
    sales = {npath(fix_path(x)) for x in a.sales.split(",") if x.strip()}
    log_path = a.log or ("files/gate-log.txt" if os.path.isfile("seo-geo-project.md") else "")
    blogs = [fix_path(x) for x in a.blog.split(",") if x.strip()]
    allow = [x.strip() for x in a.allow.split(",") if x.strip()]
    pages = {}  # path -> raw
    if a.dir:
        mode = "рабочая копия"
        root = a.dir
        if not os.path.isdir(root):
            print(f"Нет папки: {root}")
            return 2
        pages = load_dir(root)
        all_dir_pages = dict(pages)
        if a.paths:
            want = {npath(fix_path(x)) for x in a.paths.split(",") if x.strip()} | {npath(b) for b in blogs}
            pages = {k: v for k, v in pages.items() if npath(k) in want}
            if not pages:
                print(f"Ни одна страница из --paths не нашлась в папке {root}")
                return 2
        rp, sp = os.path.join(root, "robots.txt"), os.path.join(root, "sitemap.xml")
        robots = open(rp, encoding="utf-8", errors="replace").read() if os.path.isfile(rp) else None
        sitemap = open(sp, encoding="utf-8", errors="replace").read() if os.path.isfile(sp) else None
        if sitemap:
            sitemap = expand_sitemap(sitemap, dir_sitemap_reader(root))[0]
        target = os.path.abspath(root)
    else:
        mode = "живой" if a.live else "пробная"
        base = a.url.rstrip("/")
        target = base
        paths = [fix_path(x) for x in a.paths.split(",") if x.strip()]
        code, hdr, home = fetch(base + "/")
        if code != 200:
            print(f"Главная не открылась: код {code} {home[:200]}")
            return 2
        if not paths:
            host = urllib.parse.urlparse(base).netloc
            found = ["/"]
            for href in re.findall(r'<a\b[^>]*?href="([^"#?]+)"', home, re.I):
                u = urllib.parse.urljoin(base + "/", href)
                pu = urllib.parse.urlparse(u)
                if pu.netloc == host and not re.search(r"\.(css|js|mjs|json|png|jpe?g|gif|svg|webp|avif|ico|pdf|xml|txt|woff2?|ttf|otf|eot|mp4|webm|mp3|zip|webmanifest)$", pu.path, re.I):
                    if pu.path not in found:
                        found.append(pu.path)
            c_sm, _, sm = fetch(base + "/sitemap.xml")
            if c_sm == 200:
                for loc in sitemap_locs(expand_sitemap(sm)[0]):
                    pu = urllib.parse.urlparse(loc)
                    if pu.netloc in (host, "") and pu.path and pu.path not in found \
                            and not re.search(r"\.(css|js|mjs|json|png|jpe?g|gif|svg|webp|avif|ico|pdf|xml|txt|woff2?|ttf|otf|eot|mp4|webm|mp3|zip|webmanifest)$", pu.path, re.I):
                        found.append(pu.path)
            if len(found) > a.max:
                print(f"Страниц {len(found)}, проверяю первые {a.max} (--max). Остальные: --paths пачками.")
            paths = found[:a.max]
        for b in blogs:
            if npath(b) not in {npath(x) for x in paths}:
                paths.append(b)
        for pth in paths:
            c, h, body = (code, hdr, home) if pth == "/" else fetch(base + pth)
            if c != 200:
                pages[pth] = None
                continue
            pages[pth] = body
            if a.live and "noindex" in h.get("x-robots-tag", "").lower():
                pages[pth] = body + "\n<!--gate:header-noindex-->"
        c, _, robots = fetch(base + "/robots.txt")
        robots = robots if c == 200 else None
        c, _, sitemap = fetch(base + "/sitemap.xml")
        sitemap = expand_sitemap(sitemap)[0] if c == 200 else None
        if not a.live and robots is not None and "disallow: /" in robots.lower().replace("\r", ""):
            # пробная ссылка хостинга может сама закрывать себя; на живом проверим строго
            pass

    before, before_raw = {}, {}
    if a.before:
        if not os.path.isdir(a.before):
            print(f"Нет папки копии до правок: {a.before}")
            return 2
        before_raw = load_dir(a.before)
        before = {k: meta_of(v) for k, v in before_raw.items()}
    old_titles = [m["title"] for m in before.values()]
    old_descs = [m["desc"] for m in before.values()]
    old_h1s = [m["h1"][0].lower() for m in before.values() if len(m["h1"]) == 1]
    metas = {}

    total_b, total_w, lines = 0, 0, []
    sales_data = {}  # путь -> (блоки текста, ответы FAQ), только продающие
    print(f"Гейт страниц · режим: {mode} · {target}" + (" · сравнение с копией до правок" if before else "")
          + (f" · голос: {voice_name}, запретов {len(voice)}" if voice_name else ""))
    for path in sorted(pages, key=lambda x: (x != "/", x)):
        raw = pages[path]
        if raw is None:
            B, W = [f"страница не открылась (не 200)"], []
            digest = "-"
        else:
            B, W = check_page(path, raw, brands, path == "/", path in articles, mode, allow, voice, npath(path) in sales)
            if npath(path) in sales:
                blk, fans, btags = page_blocks(raw)
                sales_data[path] = (blk, fans)
                reps = repeated_sentences(blk, btags)
                if reps:
                    old_reps = repeated_sentences(*[page_blocks(before_raw[path])[i] for i in (0, 2)]) if path in before_raw else {}
                    new_reps = [v for k, v in reps.items() if k not in old_reps]
                    for v in list(reps.values())[:3] if not new_reps else new_reps[:3]:
                        msg = (f"продающая страница: одно и то же предложение повторяется на странице: «{v[:90]}». "
                               "Каждый факт один раз: оставь там, где он нужнее (абзац-ответ, факты или вопрос)")
                        (B if new_reps else W).append(msg + ("" if new_reps else " (так было до правок)"))
            if "<!--gate:header-noindex-->" in raw:
                B.append("заголовок ответа X-Robots-Tag: noindex на живом сайте")
            if LEGAL.search(path) and any("noindex" in x for x in B):
                # Impressum, политика, оферта: noindex там бывает решением владельца
                W = W + [x + " (юридическая страница: если закрыта намеренно, оставить)" for x in B]
                B = []
            m = meta_of(raw)
            metas[path] = m
            scripts = " ".join(re.findall(r"<script(?![^>]*ld\+json)[^>]*>(.*?)</script>", raw, re.S | re.I))
            if re.search(r"innerHTML\s*=|insertAdjacentHTML|document\.write", scripts):
                W.append("часть текста вставляет скрипт: цены, услуги и контакты должны быть в HTML (geo_check по этой странице)")
            old = before.get(path)
            if old:
                same = {"title": old["title"] == m["title"], "description": old["desc"] == m["desc"],
                        "H1": old["h1"] == m["h1"]}
                # старое, что не меняли, не наше: мягкие замечания по нему не показываем
                W = [w for w in W if not any(w.startswith(f) or f"зоне «{f}»" in w
                                             for f, s in same.items() if s)]
                if path != "/" and old.get("paras") == m["paras"]:
                    # старый текст страницы, который ещё не правили (очередь пачки): фразы во «внимание».
                    # Главную агент пишет всегда, там БЛОК остаётся.
                    old_p = [x for x in B if "зоне «первый абзац»" in x]
                    B = [x for x in B if x not in old_p]
                    W += [x + " (старый текст, ещё не правили)" for x in old_p]
                norm_old = {
                    "title": TITLE["hard"][0] <= len(old["title"]) <= TITLE["hard"][1] and old_titles.count(old["title"]) == 1,
                    "description": DESC["hard"][0] <= len(old["desc"]) <= DESC["hard"][1] and old_descs.count(old["desc"]) == 1,
                    "H1": len(old["h1"]) == 1 and old_h1s.count(old["h1"][0].lower()) == 1,
                }
                olds = {"title": old["title"], "description": old["desc"], "H1": " / ".join(old["h1"])}
                news = {"title": m["title"], "description": m["desc"], "H1": " / ".join(m["h1"])}
                for f in ("title", "description", "H1"):
                    if not same[f] and norm_old[f]:
                        W.append(f"ПЕРЕПИСАНО ТО, ЧТО БЫЛО В НОРМЕ: {f} «{olds[f][:60]}» → «{news[f][:60]}». "
                                 "Можно только по пункту «что мешает» из Б2 или по карте страниц; причина в files/changes.md, иначе верни как было")
            digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
        total_b += len(B)
        total_w += len(W)
        mark = "БЛОК" if B else ("внимание" if W else "ок")
        print(f"\n{path}  [{mark}]")
        for x in B:
            print("   БЛОК      " + x)
        for x in W:
            print("   внимание  " + x)
        lines.append(f"{path} sha:{digest} блок:{len(B)} внимание:{len(W)}" + (" [продающая]" if npath(path) in sales else ""))
    if a.dir or a.live:
        SB, SW = site_checks(robots, sitemap, mode)
    else:
        SB, SW = [], ["пробная ссылка: robots.txt и карту сайта строго проверю на живом (--live)"]
    for field, key in (("title", "title"), ("description", "desc")):
        seen = {}
        for pth, m in metas.items():
            if m[key]:
                seen.setdefault(m[key], []).append(pth)
        for val, pths in seen.items():
            if len(pths) > 1:
                SB.append(f"одинаковый {field} на страницах {', '.join(sorted(pths))}: «{val[:60]}»")
    def untouched(pths, field):
        # повтор был до правок и это поле на этих страницах не меняли: не наш, во «внимание»
        return bool(before) and all(p_ in before and before[p_].get(field) == metas[p_][field] for p_ in pths)

    seen = {}
    for pth, m in metas.items():
        if len(m["h1"]) == 1 and m["h1"][0]:
            seen.setdefault(m["h1"][0].lower(), []).append(pth)
    for val, pths in seen.items():
        if len(pths) > 1 and not same_but_language(pths):
            msg = f"одинаковый H1 на страницах {', '.join(sorted(pths))}: «{val[:60]}»"
            (SW.append(msg + " (так было до правок, H1 не трогали)") if untouched(pths, "h1") else SB.append(msg))

    texts = {}
    for pth, m in metas.items():
        if pth == "/" or pth in articles or m["noindex"]:
            continue
        sh, n = shingles(" ".join(m["paras"][:4]))
        if n >= 30:
            texts[pth] = sh
    keys = sorted(texts)
    parent = {k: k for k in keys}

    def root_of(k):
        while parent[k] != k:
            k = parent[k]
        return k
    top = {}
    for i, p1 in enumerate(keys):
        for p2 in keys[i + 1:]:
            s1, s2 = texts[p1], texts[p2]
            share = len(s1 & s2) / max(1, len(s1 | s2))
            if share >= 0.4:
                parent[root_of(p2)] = root_of(p1)
                top[root_of(p1)] = max(top.get(root_of(p1), 0), share)
    groups = {}
    for k in keys:
        groups.setdefault(root_of(k), []).append(k)
    for r, grp in groups.items():
        if len(grp) < 2:
            continue
        share = max(v for k, v in top.items() if root_of(k) == r)
        shown = ", ".join(grp[:8]) + (f" и ещё {len(grp) - 8}" if len(grp) > 8 else "")
        msg = (f"почти одинаковый текст на {len(grp)} страницах (до {round(share * 100)}%): {shown}. "
               "Это шаблон с заменой названия, а не свой текст: каждой странице свои факты и свой ответ")
        (SW.append(msg + " (так было до правок, тексты не трогали: их очередь в пачках)") if untouched(grp, "paras") else SB.append(msg))

    if sitemap is not None and "<loc>" in sitemap and (a.dir or a.live):
        locs = {npath(x) for x in sitemap_locs(sitemap)}
        for pth, m in sorted(metas.items()):
            if m["noindex"] or (m["canonical"] and npath(m["canonical"]) != npath(pth)):
                continue
            if npath(pth) not in locs:
                SB.append(f"страницы {pth} нет в карте сайта: в sitemap.xml должны быть все страницы для поиска, не только меню")
        known = {npath(p_) for p_, raw_ in pages.items() if raw_ is not None}
        dead = []
        for loc in sorted(locs):
            if loc in known:
                continue
            if a.dir:
                if not (exists_in_dir(root, loc) or exists_in_dir(root, loc + "/")):
                    dead.append(loc)
            elif loc in {npath(p_) for p_, raw_ in pages.items() if raw_ is None}:
                dead.append(loc)
        for loc in dead[:20]:
            SB.append(f"в карте сайта адрес {loc}, которого нет (не 200): убрать из sitemap.xml")

    broken = {}
    if a.dir:
        for pth, m in metas.items():
            for tgt in internal_targets(pth, m["links"]):
                if not exists_in_dir(root, tgt):
                    broken.setdefault(tgt, set()).add(pth)
    else:
        host = urllib.parse.urlparse(base).netloc
        todo = set()
        for pth, m in metas.items():
            for tgt in internal_targets(pth, m["links"], host):
                if tgt not in pages:
                    todo.add(tgt)
                elif pages[tgt] is None:
                    broken.setdefault(tgt, set()).add(pth)
        for tgt in sorted(todo)[:40]:
            c, _, _ = fetch(base + tgt)
            if c != 200:
                for pth, m in metas.items():
                    if tgt in internal_targets(pth, m["links"], host):
                        broken.setdefault(tgt, set()).add(pth)
    for tgt, src in sorted(broken.items()):
        SB.append(f"битая внутренняя ссылка {tgt} (на страницах {', '.join(sorted(src))}): поправить адрес или убрать ссылку")
    moved = [tuple(fix_path(y) for y in x.split("=", 1)) for x in a.moved.split(",") if "=" in x]
    if moved:
        if a.url and a.live:
            mb, mw = moved_checks(base, moved, sitemap)
            SB += mb
            SW += mw
        else:
            SW.append("перенос: --moved проверяется только на живом сайте (--url ... --live)")
    if blogs:
        bb, bw = blog_checks(metas, articles, blogs, "" if a.dir else urllib.parse.urlparse(base).netloc)
        SB += bb
        SW += bw
    if sales_data:
        # сравнительный набор: все страницы папки или страницы услуг сайта (files/pages.csv, иначе карта сайта)
        compare = {}
        if a.dir:
            compare = {k: v for k, v in all_dir_pages.items() if k not in sales_data}
        else:
            want = []
            pcsv = os.path.join(os.path.dirname(os.path.abspath(log_path)) if log_path else "files", "pages.csv")
            if os.path.isfile(pcsv):
                with open(pcsv, encoding="utf-8-sig", newline="") as fh:
                    want = [r.get("Адрес", "") for r in csv.DictReader(fh, delimiter=";")
                            if r.get("Тип", "") in ("услуга", "служебная") and str(r.get("Код", "200")) == "200"]
            elif sitemap:
                want = [urllib.parse.urlparse(x).path for x in sitemap_locs(sitemap)]
            want = [w_ for w_ in dict.fromkeys(fix_path(x) for x in want if x)
                    if npath(w_) not in {npath(s_) for s_ in sales_data}][:a.compare_max]
            for w_ in want:
                if w_ in pages and pages[w_]:
                    compare[w_] = pages[w_]
                    continue
                c_, _, body_ = fetch(base + w_)
                if c_ == 200:
                    compare[w_] = body_
        comp_blocks = {k: page_blocks(v)[0] for k, v in compare.items()}
        everyone = {**{k: v[0] for k, v in sales_data.items()}, **comp_blocks}
        gsets = {k: [(b, gram_set(norm_words(b))) for b in v if len(norm_words(b)) >= 20 and not nap_like(b)] for k, v in everyone.items()}

        def on_pages(gs, skip):
            return [k for k, lst in gsets.items() if k != skip and any(contain(gs, g2) >= 0.85 for _, g2 in lst)]
        # блок сайта (как подвал): есть на половине и больше ДРУГИХ страниц сайта (не из пачки), от 3 таких страниц.
        # Совпадения только между страницами пачки шаблоном не считаются: это и есть повтор, который ищем.
        template = set()
        others = [k for k in gsets if k not in sales_data]
        if len(others) >= 3:
            for k, lst in gsets.items():
                for b, gs in lst:
                    hits = len([x for x in on_pages(gs, k) if x in others]) + (k in others)
                    # кусок сайта (подвал, блок «как заказать», перекрёстный блок пакетов): на половине других страниц
                    # или хотя бы на трёх страницах вне пачки. Совпадения только внутри пачки шаблоном не считаются
                    if hits >= 3 or hits >= len(others) / 2:
                        template.add(b)
        # 2. одинаковые блоки на разных продающих страницах пачки
        sales_keys = list(sales_data)
        for k in sales_keys:
            terms, other = [], []
            for b, gs in gsets[k]:
                if b in template:
                    continue
                if [x for x in on_pages(gs, k) if x in sales_data]:
                    (terms if TERMS.search(b) else other).append(b)
            # один общий блок (карточка врача, блок «как мы работаем») на странице услуг бывает нормой: ВНИМАНИЕ.
            # Два и больше, или общий текст от 15% слов страницы: это уже копия, БЛОК
            page_words = max(1, sum(len(norm_words(x)) for x in sales_data[k][0]))
            shared_words = sum(len(norm_words(x)) for x in other)
            if len(other) >= 2 or (other and shared_words / page_words >= 0.15) or len(terms) > 2:
                for b in (other or terms)[:2]:
                    SB.append(f"{k}: такой же блок текста есть на другой продающей странице пачки: «{b[:80]}». "
                              "У каждой страницы свои факты; общие условия (предоплата, отмена) не больше двух блоков")
            elif other:
                SW.append(f"{k}: один блок текста такой же, как на другой продающей странице пачки: «{other[0][:70]}». "
                          "Если это общий блок (врач, как мы работаем), можно; если факты услуги, переписать под эту страницу")
            elif terms:
                SW.append(f"{k}: общие условия теми же словами, что на других страницах пачки ({len(terms)}): «{terms[0][:60]}». Можно, если это правда общие условия")
        # одинаковый ответ FAQ на 3 и больше продающих страницах
        fsets = [(k, ans, gram_set(norm_words(ans))) for k, (_, fa) in sales_data.items() for ans in fa if len(norm_words(ans)) >= 6]
        seen_f = set()
        for k, ans, gs in fsets:
            if ans in seen_f:
                continue
            same = sorted({k2 for k2, a2, g2 in fsets if contain(gs, g2) >= 0.85})
            if len(same) >= 3:
                seen_f.update(a2 for k2, a2, g2 in fsets if contain(gs, g2) >= 0.85)
                SB.append(f"одинаковый ответ в частых вопросах на {len(same)} продающих страницах ({', '.join(same[:5])}): «{ans[:70]}». "
                          "Ответ под услугу этой страницы, общее вынести на одну страницу (условия, FAQ)")
        # 3. продающая страница почти копирует другую страницу сайта, в том числе вне пачки
        full = {k: gram_set(norm_words(" ".join(b for b in v if b not in template))) for k, v in everyone.items()}
        done_pairs = set()
        for k in sales_keys:
            for k2, g2 in full.items():
                if k2 == k or (k2, k) in done_pairs or len(full[k]) < 30 or len(g2) < 30:
                    continue
                share = len(full[k] & g2) / max(1, len(full[k] | g2))
                if share >= 0.4:
                    done_pairs.add((k, k2))
                    SB.append(f"{k}: текст почти совпадает со страницей {k2} ({round(share * 100)}%): это копия с заменой названия. "
                              "Своя страница: свои факты, свой ответ, свои вопросы")
        if compare:
            SW.append(f"повторы проверены по {len(sales_data)} продающим и {len(compare)} другим страницам сайта"
                      + (f"; общих блоков сайта (как подвал) не считали: {len(template)}" if template else ""))
    # 10.12.2026: адрес из --sales, которого нет среди проверенных страниц (опечатка, не попал в --paths), не засчитываем молча
    for miss in sorted(sales - {npath(x) for x in pages}):
        SB.append(f"продающая страница {miss} из --sales не проверялась (нет в --paths или опечатка в адресе)")
    print("\nСайт целиком  [%s]" % ("БЛОК" if SB else ("внимание" if SW else "ок")))
    for x in SB:
        print("   БЛОК      " + x)
    for x in SW:
        print("   внимание  " + x)
    total_b += len(SB)
    total_w += len(SW)

    ok = total_b == 0
    verdict = "ПРОЙДЕНО" if ok else "НЕ ПРОЙДЕНО"
    print(f"\nИТОГ: {verdict} · БЛОК {total_b} · внимание {total_w} · страниц {len(pages)}"
          + (f" · статей {len(articles & set(pages))}" if articles else "")
          + (f" · продающих {len(sales & {npath(x) for x in pages})}" if sales else ""))
    if not ok:
        print("Пока есть БЛОК: не показывать пробную версию, не выкладывать, шаг не закрывать. Чинить и запускать снова.")
    else:
        print("«Внимание»: по каждому пункту решение (поправил / оставил, почему) в files/changes.md.")

    log = a.log or ("files/gate-log.txt" if os.path.isfile("seo-geo-project.md") else "")
    if log:
        os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"=== {dt.datetime.now():%Y-%m-%d %H:%M} · режим: {mode} · цель: {target} · итог: {verdict} · "
                    f"блок {total_b} · внимание {total_w} · страниц {len(pages)} · статей {len(articles & set(pages))}"
                    + (f" · продающих {len(sales & {npath(x) for x in pages})}" if sales else "")
                    + (f" · разрешено пользователем: {', '.join(allow)}" if allow else "")
                    + (f" · голос: {voice_name}" if voice_name else "") + "\n")
            for l in lines:
                f.write("    " + l + "\n")
        print(f"Записано в журнал: {log}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
