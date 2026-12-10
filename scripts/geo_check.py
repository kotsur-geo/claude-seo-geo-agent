# -*- coding: utf-8 -*-
"""
geo_check.py: балл сайта 0-100 по 9 группам (шаг Б2 «Диагноз», повтор на П6).

Только читает сайт: страницу, /robots.txt, карту сайта и ту же страницу ещё раз
под именами ИИ-ботов. Ничего не отправляет, ключей и платных сервисов не нужно.
Только стандартная библиотека Python 3.8+.

Запуск:
    py geo_check.py https://example.com            (Windows)
    python3 geo_check.py https://example.com       (macOS / Linux)
    ... --json      вывод в JSON (для сравнения «до / после»)
    ... --hosts=proj.pages.dev,proj.vercel.app   технические адреса того же сайта
        (из паспорта проекта): проверить, что они не отдают копию сайта поиску

Правила начисления совпадают с таблицей в references/b2-diagnosis.md.
Это оценка по признакам, а не приговор: спорное агент поправляет руками.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import gzip
import html as htmllib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import lang_words as LW  # адреса и слова на всех языках (3.6.0)
from html.parser import HTMLParser

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
BOT_UAS = {
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
# Контроль для пункта 2: если отказывают и «Googlebot», хостинг проверяет подлинность бота по адресу.
BOT_UAS_CONTROL = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
}
KEY_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot",
            "Claude-SearchBot", "Google-Extended", "Googlebot", "Bingbot"]
CHALLENGE = re.compile(r"just a moment|cf-chl|captcha|access denied|attention required|"
                       r"checking your browser|ddos-guard", re.I)
# Organization и LocalBusiness со всеми основными подтипами schema.org (без сети: список здесь).
# AutoRental, Dentist, Bakery и т.п. это тоже организация.
ORG_TYPES = set(x.lower() for x in """
Organization LocalBusiness Corporation OnlineBusiness OnlineStore NGO Airline Consortium Cooperative
FundingScheme GovernmentOrganization LibrarySystem NewsMediaOrganization PoliticalParty
ResearchOrganization SearchRescueOrganization WorkersUnion Project FundingAgency ResearchProject
PerformingGroup DanceGroup MusicGroup TheaterGroup SportsOrganization SportsTeam
EducationalOrganization CollegeOrUniversity ElementarySchool HighSchool MiddleSchool Preschool School
MedicalOrganization DiagnosticLab Hospital MedicalClinic Pharmacy Physician VeterinaryCare Dentist
AnimalShelter ArchiveOrganization ChildCare DryCleaningOrLaundry EmploymentAgency InternetCafe Library
ProfessionalService RadioStation TelevisionStation RealEstateAgent RecyclingCenter SelfStorage
ShoppingCenter TouristInformationCenter TravelAgency
AutomotiveBusiness AutoBodyShop AutoDealer AutoPartsStore AutoRental AutoRepair AutoWash GasStation
MotorcycleDealer MotorcycleRepair
EmergencyService FireStation PoliceStation
EntertainmentBusiness AdultEntertainment AmusementPark ArtGallery Casino ComedyClub MovieTheater NightClub
FinancialService AccountingService AutomatedTeller BankOrCreditUnion InsuranceAgency
FoodEstablishment Bakery BarOrPub Brewery CafeOrCoffeeShop Distillery FastFoodRestaurant IceCreamShop
Restaurant Winery
GovernmentOffice PostOffice
HealthAndBeautyBusiness BeautySalon DaySpa HairSalon HealthClub NailSalon TattooParlor
HomeAndConstructionBusiness Electrician GeneralContractor HVACBusiness HousePainter Locksmith
MovingCompany Plumber RoofingContractor
LegalService Attorney Notary
LodgingBusiness BedAndBreakfast Campground Hostel Hotel Motel Resort SkiResort VacationRental
MedicalBusiness CommunityHealth Dermatology DietNutrition Geriatric Gynecologic Midwifery Nursing
Obstetric Oncologic Optician Optometric Otolaryngologic Pediatric Physiotherapy PlasticSurgery
Podiatric PrimaryCare Psychiatric PublicHealth
SportsActivityLocation BowlingAlley ExerciseGym GolfCourse PublicSwimmingPool SportsClub
StadiumOrArena TennisComplex
Store BikeStore BookStore ClothingStore ComputerStore ConvenienceStore DepartmentStore
ElectronicsStore Florist FurnitureStore GardenStore GroceryStore HardwareStore HobbyShop
HomeGoodsStore JewelryStore LiquorStore MensClothingStore MobilePhoneStore MovieRentalStore
MusicStore OfficeEquipmentStore OutletStore PawnShop PetStore ShoeStore SportingGoodsStore
TireShop ToyStore WholesaleStore
""".split())
ORG_SUFFIX = ("business", "salon", "store", "shop", "service", "clinic", "studio",
              "agency", "restaurant", "organization", "rental", "repair", "contractor", "dealer")
OFFER_TYPES = {"service", "product", "offer", "faqpage", "offercatalog", "course"}
CONTACT_RE = re.compile(r"impressum|kontakt|contact|about|ueber-uns|uber-uns|о-нас|про-нас|"
                        r"контакт|o-nas|pro-nas|kontakty|about-us", re.I)
TIMEOUT = 20
CLOSED_CAP = 30   # потолок балла у сайта, закрытого от поиска (noindex или Disallow: / для Google)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


def fetch(url, ua=BROWSER_UA):
    """(код, заголовки, текст, итоговый адрес). Ошибка сети: код 0."""
    url = LW.iri(url)  # адреса с буквами любого языка (3.6.0)
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip",
                                               "Accept": "text/html,application/xml,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            enc = r.headers.get_content_charset() or "utf-8"
            return r.status, dict(r.headers), raw.decode(enc, errors="replace"), r.geturl()
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return e.code, dict(e.headers or {}), body, url
    except Exception as e:  # сеть, DNS, SSL
        return 0, {}, str(e), url


class Page(HTMLParser):
    """Собирает то, что видно без JavaScript, заголовки, мета, ссылки, JSON-LD."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.text = []
        self.headings = []          # (уровень, текст)
        self.paragraphs = []
        self.meta = {}
        self.links = []
        self.canonical = None
        self.icons = []             # href из <link rel="icon">
        self.lang = None
        self.ld = []
        self.lists_tables = 0
        self.has_time = False
        self._in_ld = False
        self._ld_buf = []
        self._h = None
        self._h_buf = []
        self._p = False
        self._p_buf = []
        self._title = False
        self.title = ""
        self.has_title = False
        self.password_inputs = 0
        self.script_srcs = []       # src внешних скриптов
        self.link_items = []        # [href, текст ссылки]
        self._a = None
        self.data_inputs = 0        # поля формы, которые собирают личные данные (почта, телефон)
        self._hid_tag = None        # тег, с которого начался скрытый блок
        self._hid_depth = 0
        self.hidden = []            # текст в блоках, скрытых от людей

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if self._hid_tag:
            if tag == self._hid_tag and tag not in VOID:
                self._hid_depth += 1
        elif not self.skip and tag not in VOID and tag not in ("script", "style", "noscript", "template"):
            # пустые теги (img, br, input...) закрывающего тега не имеют: скрытый блок с них не начинается,
            # иначе пиксель Meta <noscript><img style="display:none"></noscript> «прятал» всю страницу.
            # Внутри noscript/script/style текст и так не считается, скрытый блок там не открываем.
            st = a.get("style", "").replace(" ", "").lower()
            if "display:none" in st or "visibility:hidden" in st or "hidden" in a:
                self._hid_tag, self._hid_depth = tag, 1
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "input" and a.get("type", "").lower() == "password":
            self.password_inputs += 1
        if tag in ("input", "textarea") and a.get("type", "").lower() not in ("hidden", "search", "submit", "button", "checkbox", "radio") \
                and (a.get("type", "").lower() in ("email", "tel")
                     or PERSONAL_FIELD.search(a.get("name", "") + " " + a.get("id", "") + " " + a.get("autocomplete", ""))):
            self.data_inputs += 1
        if tag == "script" and a.get("src"):
            self.script_srcs.append(a.get("src"))
        if tag == "script":
            if "ld+json" in a.get("type", "").lower():
                self._in_ld = True
                self._ld_buf = []
            else:
                self.skip += 1
        elif tag in ("style", "noscript", "template", "svg"):
            self.skip += 1
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href")
        elif tag == "link" and "icon" in a.get("rel", "").lower().split() and a.get("href"):
            self.icons.append(a.get("href"))
        elif tag == "a":
            self.links.append(a.get("href", ""))
            self._a = [a.get("href", ""), ""]
            self.link_items.append(self._a)
        elif tag in ("h1", "h2", "h3", "h4"):
            self._h = int(tag[1])
            self._h_buf = []
        elif tag == "p":
            self._p = True
            self._p_buf = []
        elif tag in ("ul", "ol", "table", "dl"):
            self.lists_tables += 1
        elif tag == "time":
            self.has_time = True
        elif tag == "title":
            self._title = True
            self.has_title = True

    def handle_endtag(self, tag):
        if tag == "a":
            self._a = None
        if self._hid_tag and tag == self._hid_tag:
            self._hid_depth -= 1
            if self._hid_depth == 0:
                self._hid_tag = None
        if tag == "script":
            if self._in_ld:
                self.ld.append("".join(self._ld_buf))
                self._in_ld = False
            elif self.skip:
                self.skip -= 1
        elif tag in ("style", "noscript", "template", "svg") and self.skip:
            self.skip -= 1
        elif tag in ("h1", "h2", "h3", "h4") and self._h:
            self.headings.append((self._h, " ".join("".join(self._h_buf).split())))
            self._h = None
        elif tag == "p" and self._p:
            self.paragraphs.append(" ".join("".join(self._p_buf).split()))
            self._p = False
        elif tag == "title":
            self._title = False

    def handle_data(self, data):
        if self._in_ld:
            self._ld_buf.append(data)
            return
        if self._a is not None and not self.skip:
            self._a[1] += data
        if self._title:
            self.title += data
            return
        if self.skip:
            return
        if self._hid_tag:
            self.hidden.append(data)
            return
        self.text.append(data)
        if self._h:
            self._h_buf.append(data)
        if self._p:
            self._p_buf.append(data)


# ---------- счётчики и трекеры (шаг Б2, references/b2-diagnosis.md раздел 1а) ----------
# (название, вид, признак наличия, регэкспы ID). Вид: stats = даёт статистику визитов,
# tags = менеджер тегов (внутри может быть что угодно), ads = рекламный пиксель, old = не собирает данные,
# consent = окно согласия на cookies. Ищем только в коде страницы, без сети и ключей.
_Q = "['\"]"
_QE = r"\\?" + _Q  # кавычка, возможно экранированная (данные Next.js: \"gaId\":\"G-…\")
TRACKERS = [
    ("Google Tag Manager", "tags", r"googletagmanager\.com/(?:gtm\.js|ns\.html)|\bGTM-[A-Z0-9]{4,9}\b",
     [r"\b(GTM-[A-Z0-9]{4,9})\b"]),
    ("Google Analytics 4", "stats",
     r"googletagmanager\.com/gtag/js\?id=G-|gtag\(\s*" + _Q + "config" + _Q + r"\s*,\s*" + _Q + "G-|data-ga4?(?:-id)?=" + _Q + "G-|"
     r"(?i:" + _QE + r"(?:ga|gtag|ga4|google_?analytics|analytics|measurement)[_-]?(?:id|key)" + _QE + r")\s*:\s*" + _QE + "G-[A-Z0-9]{6,12}" + _QE,
     [r"gtag/js\?id=(G-[A-Z0-9]{4,15})", r"data-ga4?(?:-id)?=" + _Q + "(G-[A-Z0-9]{4,15})",
      _Q + "config" + _Q + r"\s*,\s*" + _Q + "(G-[A-Z0-9]{4,15})" + _Q,
      r"measurement_?id" + _Q + r"?\s*[:=]\s*" + _Q + "(G-[A-Z0-9]{4,15})",
      _Q + "(G-[A-Z0-9]{6,12})" + _Q,
      r"(?i:" + _QE + r"(?:ga|gtag|ga4|google_?analytics|analytics|measurement)[_-]?(?:id|key)" + _QE + r")\s*:\s*" + _QE + "(G-[A-Z0-9]{6,12})" + _QE]),
    ("Universal Analytics (старый Google Analytics)", "old",
     _Q + r"UA-\d{4,10}-\d{1,4}" + _Q + r"|google-analytics\.com/(?:analytics|ga)\.js",
     [_Q + r"(UA-\d{4,10}-\d{1,4})" + _Q]),
    ("Google Ads (конверсии и ремаркетинг)", "ads", r"\bAW-\d{6,12}\b|googleadservices\.com/pagead/conversion",
     [r"\b(AW-\d{6,12})\b"]),
    ("Meta Pixel (Facebook / Instagram)", "ads",
     r"connect\.facebook\.net/\S*?fbevents\.js|fbq\(\s*" + _Q + r"init|facebook\.com/tr\?id=|"
     r"(?i:" + _QE + r"(?:fb|facebook|meta)?_?pixel_?id" + _QE + r")\s*:\s*" + _QE + r"?\d{12,20}",
     [r"fbq\(\s*" + _Q + "init" + _Q + r"\s*,\s*" + _Q + r"?(\d{8,20})", r"facebook\.com/tr\?id=(\d{8,20})",
      r"(?i:" + _QE + r"(?:fb|facebook|meta)?_?pixel_?id" + _QE + r")\s*:\s*" + _QE + r"?(\d{12,20})"]),
    ("Microsoft Clarity", "stats", r"clarity\.ms/tag/|" + _Q + "clarity" + _Q + r"\s*,\s*" + _Q + "script" + _Q,
     [r"clarity\.ms/tag/([a-z0-9]{6,14})",
      _Q + "clarity" + _Q + r"\s*,\s*" + _Q + "script" + _Q + r"\s*,\s*" + _Q + "([a-z0-9]{6,14})" + _Q]),
    ("Hotjar", "stats", r"static\.hotjar\.com|hotjar\.com/c/hotjar-|\bhjid\s*:",
     [r"\bhjid\s*:\s*(\d{4,10})", r"hotjar-(\d{4,10})\.js"]),
    ("Яндекс Метрика", "stats", r"mc\.yandex\.(?:ru|com)/(?:metrika|watch)|\bym\(\s*\d{5,12}\s*,\s*" + _Q + "init",
     [r"\bym\(\s*(\d{5,12})\s*,\s*" + _Q + "init", r"mc\.yandex\.(?:ru|com)/watch/(\d{5,12})"]),
    ("Plausible", "stats", r"plausible\.io/js/|/js/plausible[\w.-]*\.js", []),
    ("Matomo", "stats", r"matomo\.js|piwik\.js|_paq\.push", [r"setSiteId" + _Q + r"\s*,\s*" + _Q + r"?(\d{1,6})"]),
    ("Umami", "stats", r"umami[\w.-]*\.js|cloud\.umami\.is|analytics\.umami\.is",
     [r"data-website-id=" + _Q + "([0-9a-f-]{36})" + _Q]),
    ("Cloudflare Web Analytics", "stats", r"static\.cloudflareinsights\.com/beacon|data-cf-beacon",
     [_Q + "token" + _Q + r"\s*:\s*" + _Q + "([0-9a-f]{32})" + _Q]),
    ("TikTok Pixel", "ads", r"analytics\.tiktok\.com|\bttq\.load\(", [r"ttq\.load\(\s*" + _Q + "([A-Z0-9]{10,25})" + _Q]),
    ("LinkedIn Insight Tag", "ads", r"snap\.licdn\.com|_linkedin_partner_id",
     [r"_linkedin_partner_id\s*=\s*" + _Q + r"?(\d{3,10})"]),
    ("Pinterest Tag", "ads", r"s\.pinimg\.com/ct/|\bpintrk\(",
     [r"pintrk\(\s*" + _Q + "load" + _Q + r"\s*,\s*" + _Q + r"(\d{8,16})"]),
    ("Microsoft Ads (UET)", "ads", r"bat\.bing\.com/bat\.js|\buetq\b", [r"\bti\s*:\s*" + _Q + r"?(\d{5,10})"]),
    # окна согласия на cookies
    ("Cookiebot", "consent", r"consent\.cookiebot\.(?:com|eu)|\bCookiebot\b", [r"data-cbid=" + _Q + "([0-9a-f-]{36})" + _Q]),
    ("Usercentrics", "consent", r"usercentrics\.eu|app\.usercentrics|\busercentrics\b",
     [r"data-settings-id=" + _Q + r"([\w-]{6,20})" + _Q]),
    ("Borlabs Cookie", "consent", r"borlabs-cookie|BorlabsCookie", []),
    ("CookieYes", "consent", r"cdn-cookieyes\.com|cookieyes", []),
    ("OneTrust", "consent", r"cdn\.cookielaw\.org|otSDKStub|optanon", []),
    ("Complianz", "consent", r"complianz|\bcmplz", []),
    ("Didomi", "consent", r"sdk\.privacy-center\.org|didomi", []),
    ("iubenda", "consent", r"cdn\.iubenda\.com|\b_iub\b", []),
    ("CookieFirst", "consent", r"consent\.cookiefirst\.com|cookiefirst", []),
    ("Klaro", "consent", r"klaro(?:\.min)?\.js|klaroConfig", []),
    ("Termly", "consent", r"app\.termly\.io", []),
    ("Osano", "consent", r"cmp\.osano\.com", []),
    ("Tilda: окно cookies включено", "consent", r"data-tilda-cookie=" + _Q + "yes", []),
    ("Tilda: окно cookies, похоже, выключено (data-tilda-cookie=\"no\")", "consent_check", r"data-tilda-cookie=" + _Q + "no", []),
    ("Wix: свой баннер cookies включается в настройках сайта, по коду не видно", "consent_check",
     r"static\.parastorage\.com|static\.wixstatic\.com|wix-bolt|_wixCssImports", []),
    ("Cookie Notice / Real Cookie Banner / GDPR Cookie Compliance (WordPress)", "consent",
     r"cookie-notice-front|cn-cookie|real-cookie-banner|moove_gdpr|cookie-law-info|cli-bar-container|gdpr-cookie-consent", []),
    ("своё окно cookies (по коду сайта)", "consent",
     r"consent(?:-banner|-manager)?\.(?:min\.)?js|cookie-?(?:bar|banner|consent|notice|settings|popup|einstellungen)\b|"
     r"data-cookie-settings|cookieconsent|cookie-einstellungen|cookie settings|настройки cookie|налаштування cookie|"
     r"(?:accept|akzeptieren|принять|прийняти|zaakceptuj)[^<]{0,40}cookie|cookie[^<]{0,80}(?:akzeptieren|accept|принять|прийняти)", []),
    ("Google Consent Mode", "consent", r"gtag\(\s*" + _Q + "consent" + _Q + r"\s*,\s*" + _Q + "default" + _Q, []),
]
_CI = {"Microsoft Clarity", "Umami", "Cloudflare Web Analytics", "Plausible", "Matomo"}
PERSONAL_FIELD = re.compile(r"phone|tel\b|telefon|mobile|handy|email|e-mail|mail\b|whatsapp|телефон|почт", re.I)


def detect_trackers(*htmls):
    """Какие счётчики, пиксели и окна согласия видно в коде страниц. [{name, kind, ids}] в порядке TRACKERS."""
    raw = "\n".join(h for h in htmls if h)
    out = []
    for name, kind, sign, id_rxs in TRACKERS:
        fl = re.I if (kind == "consent" or name in _CI) else 0
        if not re.search(sign, raw, fl):
            continue
        ids = []
        for rx in id_rxs:
            for m in re.finditer(rx, raw, fl):
                if m.group(1) not in ids:
                    ids.append(m.group(1))
        out.append({"name": name, "kind": kind, "ids": ids[:5]})
    return out


def trackers_report(found):
    """(строки списка, оговорки, запрос статистики владельцу)."""
    lines = []
    for t in found:
        if t["kind"] in ("consent", "consent_check"):
            continue
        idtxt = ("ID " + ", ".join(t["ids"])) if t["ids"] else "ID в коде не виден"
        extra = {"tags": " (менеджер тегов: внутри может стоять ещё что-то, по коду сайта не видно)",
                 "ads": " (рекламный пиксель: визиты не считает, видит конверсии рекламы)",
                 "old": " (с июля 2023 не собирает данные: статистику из него не взять)"}.get(t["kind"], "")
        lines.append("%s: %s%s" % (t["name"], idtxt, extra))
    cons = [t["name"] for t in found if t["kind"] == "consent"]
    if cons:
        lines.append("окно согласия на cookies: " + ", ".join(cons))
    if not [t for t in found if t["kind"] not in ("consent", "consent_check")]:
        lines.append("в коде страницы счётчиков не видно; часть счётчиков включается скриптами уже в браузере "
                     "(часто после согласия на cookies), поэтому спроси владельца")
    kinds = {t["kind"] for t in found}
    notes = []
    if "tags" in kinds:
        notes.append("Стоит Google Tag Manager: через него могут работать GA4, пиксели и другое, чего в коде страниц не видно. "
                     "Не пиши «аналитики нет»: спроси владельца или посмотри список тегов в GTM.")
    notes.append("По коду не видно счётчиков, которые включают скрипты в браузере, сервер, хостинг или Cloudflare "
                 "(например Cloudflare Web Analytics из панели). Есть сомнение: спроси владельца.")
    stats = [t["name"] for t in found if t["kind"] == "stats"]
    if stats or "tags" in kinds:
        src = ", ".join(stats + (["того, что стоит через GTM"] if "tags" in kinds else []))
        ask = ("ПОПРОСИ СТАТИСТИКУ одним сообщением (references/b2-diagnosis.md, раздел 1а): за последние 28 дней "
               "(или 3 месяца) из: %s; и из Search Console, если подключена. Визиты и пользователи, источники "
               "(особенно переходы из chatgpt.com, perplexity.ai, copilot, gemini), топ страниц, заявки, если "
               "считаются. Скриншоты подойдут." % src)
    elif "ads" in kinds:
        ads = ", ".join(t["name"] for t in found if t["kind"] == "ads")
        ask = ("СЧЁТЧИКА ВИЗИТОВ НЕ ВИДНО, только рекламные пиксели (%s). Попроси одним сообщением "
               "(references/b2-diagnosis.md, раздел 1а): если идёт реклама, клики и заявки за последние 28 дней "
               "из рекламного кабинета; Search Console, если подключена; и нет ли статистики визитов где-то ещё "
               "(конструктор сайта, хостинг, GTM). Скриншоты подойдут. Нет цифр: заключение только по сайту." % ads)
    else:
        ask = ("СЧЁТЧИКОВ В КОДЕ НЕ ВИДНО, но статистику всё равно попроси одним сообщением "
               "(references/b2-diagnosis.md, раздел 1а): стоит ли у владельца Google Analytics, Clarity или другой "
               "счётчик, и если да, цифры за последние 28 дней (визиты, источники, переходы из chatgpt.com, perplexity.ai, "
               "copilot, gemini, топ страниц, заявки); Search Console, если подключена. Скриншоты подойдут. "
               "Ничего нет: заключение только по сайту, так и скажи.")
    return lines, notes, ask


# ---------- юридический минимум по коду (Б2, подхватывает Б7; не консультация, балл не меняет) ----------
PRIVACY_RE = re.compile(r"privacy|datenschutz|confidential|konfidenc|rgpd|gdpr|dsgvo|прайвеси|"
                        r"политик\w*\s+конфиденц|конфиденциальн|обработк\w*\s+персональн|персональных\s+данных|"
                        r"політик\w*\s+конфіденц|конфіденційн|персональних\s+даних|"
                        r"polityk\w*[\s-]+prywatno|prywatno|ochrana[\s-]+osobn|osobn\w*[\s-]+[uú]daj|"
                        r"protection[\s-]+des[\s-]+donn|donn[ée]es[\s-]+personn|privacidad|protecci[oó]n[\s-]+de[\s-]+datos|"
                        r"informativa|privacybeleid|integritetspolicy|personvern|/(?:pp|policy|politika|polityka)(?:/|\.html|$)", re.I)
IMPRESSUM_RE = re.compile(r"impressum|imprint|anbieterkennzeichnung", re.I)
DE_WORDS = set("der die das und nicht mit für sie ist wir ihr ihre auf auch eine einen sich bei oder werden wird "
               "kontakt jetzt mehr über unsere unser zum zur vom".split())
# Следующий шаг после предупреждения про согласие
CONSENT_NEXT = ("Следующий шаг: поставить окно согласия, чтобы счётчики включались только после «Принять» (встроенная настройка или плагин конструктора, на своём коде сервис окна согласия). Этот агент окно не ставит и счётчики не перенастраивает.")
POLICY_NEXT = ("Текст политики и Impressum делает юрист или сервис-генератор, готовую страницу агент ставит на сайт "
               "по шагу Б7 (references/b7-legal.md).")


def german_signs(lang, host, text):
    """Признаки немецкоязычного сайта: lang, домен .de/.at, немецкий текст. Список причин (пусто = нет)."""
    out = []
    if (lang or "").lower().startswith("de"):
        out.append("lang=%s" % lang)
    h = host.split(":")[0].lower()
    if h.endswith((".de", ".at")):
        out.append("домен ." + h.rsplit(".", 1)[-1])
    w = [x.lower() for x in words(text)]
    if len(w) >= 80 and sum(1 for x in w if x in DE_WORDS) / len(w) >= 0.06:
        out.append("текст на немецком")
    return out


def legal_check(found, parsed, host):
    """found: счётчики; parsed: [(адрес, Page)]. Возвращает dict для отчёта и Б7."""
    trk = [t for t in found if t["kind"] in ("stats", "tags", "ads")]
    consent = [t["name"] for t in found if t["kind"] == "consent"]
    check = [t["name"] for t in found if t["kind"] == "consent_check"]
    items = [(h or "", (txt or "").strip()) for _, pg in parsed for h, txt in pg.link_items]
    privacy = [h for h, txt in items if PRIVACY_RE.search(urllib.parse.unquote(h)) or PRIVACY_RE.search(txt)]
    impressum = [h for h, txt in items if IMPRESSUM_RE.search(urllib.parse.unquote(h)) or IMPRESSUM_RE.search(txt)]
    forms = sum(pg.data_inputs for _, pg in parsed)
    home = parsed[0][1]
    de = german_signs(home.lang, host, " ".join(home.text))
    res = {"trackers": [t["name"] for t in trk], "consent": consent, "consent_check": check,
           "forms_personal_fields": forms, "privacy_link": privacy[:3], "impressum_link": impressum[:3],
           "german_signs": de, "consent_status": "не нужно", "warnings": [], "notes": []}
    W, N = res["warnings"], res["notes"]
    only_tags = trk and all(t["kind"] == "tags" for t in trk)
    if trk and consent:
        res["consent_status"] = "есть"
        N.append("окно согласия видно: %s. Проверь в чистом окне браузера, что счётчики не включаются до «Принять»"
                 % ", ".join(consent))
    elif trk and (only_tags or (check and not any("выключено" in c for c in check))):
        res["consent_status"] = "проверить"
        W.append("ПРОВЕРЬТЕ ОКНО СОГЛАСИЯ: стоит %s, а окна согласия на cookies в коде не видно. Это не обязательно "
                 "нарушение: окно может подгружаться через Google Tag Manager или включаться в настройках конструктора%s. "
                 "Открой сайт в чистом окне браузера (инкогнито): есть ли окно и включаются ли счётчики только после "
                 "«Принять». %s" % (", ".join(t["name"] for t in trk), " (" + "; ".join(check) + ")" if check else "", CONSENT_NEXT))
    elif trk:
        res["consent_status"] = "нет"
        W.append("СЧЁТЧИКИ БЕЗ ОКНА СОГЛАСИЯ: стоит %s, а окна согласия на cookies в коде не видно%s. Для посетителей "
                 "из ЕС аналитика и пиксели должны включаться только после согласия. Окно может подгружаться через GTM "
                 "или конструктор (Tilda, Wix): проверь глазами в чистом окне браузера. %s"
                 % (", ".join(t["name"] for t in trk), " (" + "; ".join(check) + ")" if check else "", CONSENT_NEXT))
    if (trk or forms) and not privacy:
        why = " и ".join(x for x in ("стоят счётчики" if trk else "", "есть форма с почтой или телефоном" if forms else "") if x)
        W.append("НЕТ ССЫЛКИ НА ПОЛИТИКУ КОНФИДЕНЦИАЛЬНОСТИ на главной и в контактах, а %s. Ссылка нужна в подвале и "
                 "рядом с формой. %s" % (why, POLICY_NEXT))
    elif privacy:
        N.append("ссылка на политику конфиденциальности есть: %s" % privacy[0][:80])
    if de:
        if impressum:
            N.append("ссылка на Impressum есть: %s" % impressum[0][:80])
        else:
            W.append("НЕТ IMPRESSUM: сайт похож на немецкоязычный (%s), а ссылки на Impressum на главной и в контактах "
                     "нет. Для сайтов из Германии и Австрии Impressum обязателен; узнай у владельца страну бизнеса. %s"
                     % (", ".join(de), POLICY_NEXT))
    return res


def words(s):
    return re.findall(r"[^\W\d_]{2,}", s, re.U)


def ld_nodes(blocks):
    """Все узлы JSON-LD плоским списком + число нечитаемых блоков."""
    nodes, broken = [], 0

    def walk(x):
        if isinstance(x, dict):
            nodes.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    for b in blocks:
        try:
            walk(json.loads(b))
        except Exception:
            broken += 1
    return nodes, broken


def types_of(node):
    t = node.get("@type", [])
    t = t if isinstance(t, list) else [t]
    # "https://schema.org/AutoRental", "schema:AutoRental" -> "autorental"
    return [re.split(r"[/:#]", str(x).strip())[-1].lower() for x in t]


def parse_robots(txt):
    """{user-agent (lower): [disallow-правила]} по группам."""
    groups, cur, last_was_ua = {}, [], False
    for line in txt.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not last_was_ua:
                cur = []
            cur.append(v.lower())
            groups.setdefault(v.lower(), [])
            last_was_ua = True
        else:
            last_was_ua = False
            if k == "disallow":
                for ua in cur:
                    groups.setdefault(ua, []).append(v)
    return groups


def bot_blocked(groups, bot):
    """Закрыт ли бот от всего сайта: своя группа важнее общей «*»."""
    rules = groups.get(bot.lower())
    if rules is None:
        rules = groups.get("*", [])
    return any(r.strip() == "/" for r in rules)


def grade(score):
    for g, lim in (("A", 90), ("B", 80), ("C", 68), ("D", 50)):
        if score >= lim:
            return g
    return "F"


def fetch_bin(url):
    """(код, тип содержимого, первые байты) для картинки."""
    url = LW.iri(url)
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept": "image/*,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, (r.headers.get("Content-Type") or "").lower(), r.read(65536)
    except urllib.error.HTTPError as e:
        return e.code, "", b""
    except Exception:
        return 0, "", b""


def icon_size(data):
    """(ширина, высота) для PNG, ICO, JPEG, WebP, GIF; ('svg','svg') для SVG; None если не понять."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:4] == b"\x00\x00\x01\x00" and len(data) >= 6:
        n = int.from_bytes(data[4:6], "little")
        best = (0, 0)
        for i in range(min(n, 32)):
            e = data[6 + 16 * i: 22 + 16 * i]
            if len(e) < 2:
                break
            w, h = e[0] or 256, e[1] or 256
            if w * h > best[0] * best[1]:
                best = (w, h)
        return best
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        kind = data[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if kind == b"VP8 ":
            return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF
        if kind == b"VP8L":
            v = int.from_bytes(data[21:25], "little")
            return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            m = data[i + 1]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
        return None
    head = data[:600].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return ("svg", "svg")
    return None


def _img_urls(v):
    """Адреса картинок из значения JSON-LD (строка, ImageObject, список)."""
    out = []
    for x in (v if isinstance(v, list) else [v]):
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            u = x.get("url") or x.get("contentUrl") or x.get("@id")
            if isinstance(u, str):
                out.append(u)
    return out


def check_images(page, nodes, base):
    """Картинки, которыми сайт представляется: превью ссылки в соцсетях и чатах (og:image),
    логотип и фото в разметке (их берут Google и ИИ в ответах). (замечания, список «что увидят»)."""
    notes, shown = [], []
    og = page.meta.get("og:image") or page.meta.get("og:image:url") or page.meta.get("og:image:secure_url")
    tw = page.meta.get("twitter:image")
    if not og:
        notes.append("НЕТ КАРТИНКИ-ПРЕВЬЮ (og:image): ссылка в Telegram, WhatsApp, Facebook, LinkedIn и в карточках ИИ "
                     "без картинки или со случайной картинкой со страницы")
    else:
        u = urllib.parse.urljoin(base, og)
        if not og.startswith("http"):
            notes.append("og:image относительный адрес (%s): соцсети его не откроют, нужен полный https://..." % og)
        c, ctype, data = fetch_bin(u)
        size = icon_size(data) if c == 200 else None
        if c != 200:
            notes.append("og:image не открывается (код %s): %s" % (c, u))
        elif size and size[0] != "svg" and (size[0] < 600 or size[1] < 315):
            notes.append("og:image маленькая (%dx%d): нужна 1200x630, иначе превью мелкое или без картинки" % size)
        elif size and size[0] == "svg":
            notes.append("og:image в SVG: соцсети SVG не показывают, нужен JPG или PNG 1200x630")
        shown.append("превью ссылки (og:image): %s%s" % (u, " %dx%d" % size if size and size[0] != "svg" else ""))
    for k in ("og:description",):
        if not page.meta.get(k):
            notes.append("нет %s: превью ссылки возьмёт что попало" % k)
    if not page.meta.get("twitter:card"):
        notes.append("нет twitter:card (X/Twitter покажет ссылку без большой картинки)")
    if tw and tw != og:
        shown.append("превью в X/Twitter (twitter:image): %s" % urllib.parse.urljoin(base, tw))
    org_nodes = [n for n in nodes if set(types_of(n)) & ORG_TYPES
                 or any(t.endswith(ORG_SUFFIX) and t not in OFFER_TYPES for t in types_of(n))]
    if org_nodes:
        logos = [u for n in org_nodes for u in _img_urls(n.get("logo"))]
        if not logos:
            notes.append("у Organization в разметке нет logo: Google и ИИ подставят значок сами или чужой")
        for u in logos:
            c, _, data = fetch_bin(urllib.parse.urljoin(base, u))
            if c == 0:
                notes.append("logo в разметке не удалось скачать (сеть или защита сайта), проверь глазами: %s" % u)
            elif c != 200:
                notes.append("logo в разметке не открывается (код %s): %s" % (c, u))
            shown.append("логотип в разметке (logo): %s" % u)
    for n in nodes:
        if "person" in types_of(n):
            for u in _img_urls(n.get("image")):
                shown.append("фото человека в разметке (Person.image, %s): %s" % (n.get("name", "?"), u))
    return notes, shown


def check_favicon(page, base, origin):
    """Иконка сайта во вкладке и в выдаче Google. Возвращает список замечаний (пусто = в порядке).
    Смотрит все <link rel="icon"> и /favicon.ico; хватает одной квадратной от 48x48 или SVG."""
    inline = [h for h in page.icons if h.strip().lower().startswith("data:")]
    files = [h for h in page.icons if not h.strip().lower().startswith("data:")]
    cands = [urllib.parse.urljoin(base, h) for h in files] + [origin + "/favicon.ico"]
    declared = bool(files)
    found, bad = [], []
    for u in dict.fromkeys(cands):
        c, ctype, data = fetch_bin(u)
        if c != 200 or not data or data[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
            continue
        size = icon_size(data)
        if size is None:
            bad.append("иконка сайта %s не читается как PNG, ICO или SVG (тип %s)" % (u, ctype or "?"))
        else:
            found.append(size)
    if not found and inline:
        return ["иконка сайта вшита в код страницы (%s…): во вкладке браузера она видна, но Google в выдаче нужна "
                "отдельная картинка-файл (PNG от 48x48 или SVG по своему адресу, <link rel=\"icon\" href=\"/favicon.png\">). "
                "Без файла рядом с адресом в Google серый глобус" % inline[0][:30]]
    if not found:
        if bad:
            return bad
        if declared:
            return ["ИКОНКИ САЙТА НЕТ: <link rel=\"icon\"> указан, но файл не открывается (%s). Во вкладке и в выдаче Google серый глобус"
                    % ", ".join(cands[:-1])]
        return ["ИКОНКИ САЙТА НЕТ (favicon): ни <link rel=\"icon\">, ни /favicon.ico. Во вкладке и в выдаче Google серый глобус"]
    notes = []
    good = [z for z in found if z[0] == "svg" or (z[0] == z[1] and z[0] >= 48)]
    if not good:
        w, h = max(found, key=lambda z: z[0] * z[1])
        if w != h:
            notes.append("иконка сайта не квадратная (%dx%d): Google её не покажет" % (w, h))
        else:
            notes.append("иконка сайта %dx%d: Google просит от 48x48 (лучше 96 или 192)" % (w, h))
    if not declared:
        notes.append("иконка есть только как /favicon.ico без <link rel=\"icon\"> в <head>: добавить строку")
    return notes


def check_hosts(url, extra):
    """Копии сайта на других адресах: http, www / без www, технические адреса хостинга.
    Нормально: 301/308 на основной адрес, или noindex, или 404. Плохо: 200 с той же страницей."""
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.lower()
    bare = host[4:] if host.startswith("www.") else host
    other = bare if host.startswith("www.") else "www." + bare
    checks = [("http://" + host + "/", "http без https")] if parts.scheme == "https" else []  # сам адрес не копия
    checks.append((parts.scheme + "://" + other + "/", other))
    for h in extra:
        h = h.strip().lower().strip("/")
        sch = "http://" if h.startswith("http://") else "https://"
        h = h.replace("https://", "").replace("http://", "")
        if h:
            checks.append((sch + h + "/", h))
    notes = []
    for u, label in checks:
        req = urllib.request.Request(u, headers={"User-Agent": BROWSER_UA})
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(req, timeout=TIMEOUT) as r:
                code, hdrs, body = r.status, dict(r.headers), r.read(200000)
        except urllib.error.HTTPError as e:
            code, hdrs, body = e.code, dict(e.headers or {}), b""
        except Exception:
            continue                                   # адреса нет совсем: копии нет
        hdrs = {k.lower(): v for k, v in hdrs.items()}
        if code in (301, 308):
            loc = hdrs.get("location", "")
            if urllib.parse.urlsplit(urllib.parse.urljoin(u, loc)).netloc.lower() != host:
                notes.append("%s: редирект %s не на основной адрес, а на %s" % (label, code, loc))
            continue
        if code in (302, 303, 307):
            notes.append("%s: временный редирект %s, нужен постоянный 301 или 308" % (label, code))
            continue
        if code != 200:
            continue
        text = body.decode("utf-8", errors="replace")
        low = text.lower()
        if "noindex" in hdrs.get("x-robots-tag", "").lower() or re.search(r'<meta[^>]+robots[^>]+noindex', low):
            continue
        canon = canonical_of(text)
        cu = urllib.parse.urlsplit(urllib.parse.urljoin(u, canon)) if canon else None
        if cu and cu.netloc.lower() == host and cu.scheme == parts.scheme:
            notes.append("копия на %s открывается (код 200), но canonical ведёт на основной адрес: Google обычно "
                         "берёт основной, это мелочь. Надёжнее постоянный редирект 301 на основной адрес" % u)
            continue
        notes.append("КОПИЯ САЙТА: %s отдаёт страницу с кодом 200 без редиректа, без noindex и без canonical на "
                     "основной адрес. Google может взять в поиск копию вместо основного адреса, доверие делится пополам" % u)
    return notes


def canonical_of(html_text):
    """href из <link rel="canonical"> в сыром HTML (любой порядок атрибутов) или None."""
    for m in re.finditer(r"<link\b[^>]*>", html_text[:300000], re.I):
        tag = m.group(0)
        if re.search(r"rel\s*=\s*[\"']?canonical", tag, re.I):
            h = re.search(r"href\s*=\s*[\"']([^\"']+)", tag, re.I)
            if h:
                return htmllib.unescape(h.group(1).strip())
    return None


TECH_HOSTS = (".vercel.app", ".pages.dev", ".workers.dev", ".netlify.app", ".github.io", ".onrender.com",
              ".web.app", ".firebaseapp.com", ".tilda.ws", ".wixsite.com", ".webflow.io", ".framer.website",
              ".framer.app", ".surge.sh", ".fly.dev", ".herokuapp.com", ".azurestaticapps.net", ".carrd.co",
              ".weebly.com", ".wordpress.com", ".blogspot.com", ".myshopify.com", ".squarespace.com", ".webnode.page",
              ".ucoz.net", ".nethouse.ru", ".taplink.ws", ".lovable.app", ".replit.app", ".glitch.me")

# ---------- связанные сайты (Б2): поддомены и свой домен бизнеса, без перехода по ссылкам ----------
SLD2 = {"com.ua", "org.ua", "net.ua", "in.ua", "kiev.ua", "kyiv.ua", "co.uk", "org.uk", "com.au", "co.il", "com.br",
        "co.nz", "co.za", "com.pl", "com.tr", "co.jp", "com.cn", "com.mx", "co.in", "com.ru", "msk.ru", "spb.ru",
        "com.kz", "co.at", "or.at", "com.de", "com.es", "com.ar", "com.sg", "com.hk", "co.id", "my.id", "web.id", "or.id"}
# не «свои сайты»: соцсети, мессенджеры, платёжки, карты, CDN, сервисы
NOT_OWN = re.compile(
    r"^(facebook|fb|instagram|ig|threads|twitter|x|tiktok|youtube|youtu|vimeo|linkedin|pinterest|telegram|t|wa|whatsapp|"
    r"viber|vk|ok|snapchat|reddit|tumblr|medium|behance|dribbble|github|gitlab|discord|messenger|signal|skype|zoom|calendly|"
    r"google|goo|g|gstatic|googleapis|googleusercontent|googletagmanager|apple|microsoft|bing|yandex|ya|mail|gmail|outlook|"
    r"stripe|paypal|liqpay|wayforpay|fondy|monobank|privatbank|portmone|klarna|revolut|wise|payoneer|sumup|square|"
    r"maps|openstreetmap|waze|2gis|booking|airbnb|tripadvisor|trustpilot|yelp|uber|bolt|glovo|"
    r"cloudflare|cloudflareinsights|jsdelivr|unpkg|cdnjs|bootstrapcdn|fontawesome|typekit|fonts|wix|wixsite|tilda|tildacdn|"
    r"vercel|netlify|webflow|framer|shopify|wordpress|wp|squarespace|weebly|getcourse|taplink|linktr|linktree|bit|"
    r"cliniccards|kwiga|helsi|fresha|treatwell|altegio|yclients|dikidi|setmore|simplybook|acuityscheduling|doctolib|jameda|"
    r"amazon|amzn|ebay|etsy|aliexpress|rozetka|prom|olx|kleinanzeigen|hotline|"
    r"schema|w3|creativecommons|mozilla|cookiebot|usercentrics|onetrust|iubenda|termly|hotjar|clarity|"
    r"wikipedia|wikimedia|archive|gov|europa|eur-lex|zakon|rada|consultant|gesetze-im-internet)\.[a-z.]+$", re.I)


def reg_domain(host):
    """Зарегистрированный домен: kyiv.example.com.ua -> example.com.ua (по простому списку зон)."""
    h = host.split(":")[0].lower().strip(".")
    if h.startswith("www."):
        h = h[4:]
    parts = h.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in SLD2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def related_sites(parsed, here):
    """(поддомены, свои внешние домены, похожий свой домен) по ссылкам главной и контактов, без перехода."""
    me = urllib.parse.urlsplit(here).netloc.split(":")[0].lower()
    me_bare = me[4:] if me.startswith("www.") else me
    on_tech = me.endswith(TECH_HOSTS)
    my_reg = reg_domain(me)
    subs, others = [], []
    for _, pg in parsed:
        for h in pg.links:
            u = urllib.parse.urlsplit(urllib.parse.urljoin(here, h or ""))
            if u.scheme not in ("http", "https") or not u.netloc:
                continue
            host = u.netloc.split(":")[0].lower()
            bare = host[4:] if host.startswith("www.") else host
            if bare == me_bare:
                continue
            if not on_tech and reg_domain(host) == my_reg:
                if bare not in subs:
                    subs.append(bare)
            elif on_tech and not host.endswith(TECH_HOSTS) and not NOT_OWN.search(reg_domain(bare)):
                if bare not in others:
                    others.append(bare)
    own = None
    if on_tech and others:
        # свой домен: зарегистрированный домен, на который ведёт больше всего адресов (поддомены считаются вместе)
        count = {}
        for o in others:
            count[reg_domain(o)] = count.get(reg_domain(o), 0) + 1
        best = max(count, key=lambda k: count[k])
        name_hint = re.sub(r"[^a-z0-9]", "", me.split(".")[0])
        if count[best] >= 2 or (name_hint and name_hint[:5] in best.replace("-", "")):
            own = best
    return subs[:15], others[:15], own
LOGIN_RE = re.compile(r"/(login|signin|sign-in|sign_in|auth|anmelden|cms/system/login|wp-login\.php|user/login|account/login)(/|\?|$)", re.I)
LOGIN_TITLE = re.compile(r"вход|войти|логин|авторизац|login|log in|sign in|anmeld", re.I)
UNPAID_RE = re.compile(r"renew your subscription|subscription (?:has )?expired|site is (?:not paid|suspended|unpaid)|"
                       r"сайт (?:не оплачен|заблокирован|приостановлен)|продлите (?:оплату|подписку)|account suspended", re.I)


def canonical_note(canon, final):
    """Замечание, если canonical главной указывает не на эту страницу. (текст, другой_хост) или (None, False)."""
    if not canon:
        return None, False
    cu = urllib.parse.urlsplit(urllib.parse.urljoin(final, canon))
    fu = urllib.parse.urlsplit(final)
    tgt = urllib.parse.urlunsplit((cu.scheme, cu.netloc, cu.path or "/", "", ""))
    if cu.netloc.lower() != fu.netloc.lower():
        return ("CANONICAL НА ДРУГОЙ АДРЕС: главная говорит Google «основной сайт это %s», а эта страница копия. "
                "Google, скорее всего, покажет в поиске тот адрес, а не этот. Если основной сайт этот: canonical "
                "должен указывать на %s. Если основной тот: продвигать надо его" % (tgt, final)), True
    if cu.scheme != fu.scheme:
        return ("canonical на %s:// вместо %s:// (%s): вы говорите Google, что основной адрес незащищённый "
                "или не тот. Поправить canonical на %s" % (cu.scheme, fu.scheme, tgt,
                                                          urllib.parse.urlunsplit((fu.scheme, fu.netloc, cu.path or "/", "", "")))), False
    if (cu.path or "/").rstrip("/") != (fu.path or "/").rstrip("/"):
        return ("canonical главной ведёт на другую страницу (%s): вы говорите Google, что главная копия той страницы" % tgt), False
    return None, False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    as_json = "--json" in argv
    extra_hosts = [h for a in argv[1:] if a.startswith("--hosts=") for h in a[8:].split(",")]
    if not args:
        print(__doc__)
        return 2
    url = args[0].strip()
    if not url.startswith("http"):
        url = "https://" + url
    parts = urllib.parse.urlsplit(url)
    origin = "%s://%s" % (parts.scheme, parts.netloc)

    code, headers, body, final = fetch(url)
    hdr = {k.lower(): v for k, v in headers.items()}
    res = {"url": url, "final_url": final, "status": code, "date": time.strftime("%Y-%m-%d"),
           "groups": [], "notes": []}
    if code == 0:
        print("Сайт не открылся: %s" % body)
        return 2

    if code == 402 or (code >= 400 and UNPAID_RE.search(body[:20000])):
        msg = ("САЙТ НЕ РАБОТАЕТ: хостинг или конструктор сайта не оплачен (код %s%s). Сайт не открывается ни людям, "
               "ни Google, ни ИИ. Первый шаг: владелец продлевает оплату; балл до этого не считается." %
               (code, ", на странице просьба продлить подписку" if UNPAID_RE.search(body[:20000]) else ""))
        res.update({"score": 0, "grade": "F", "headline": [msg], "unpaid": True})
        if as_json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            print(msg)
            print("Сайт: %s · дата %s · код %s · БАЛЛ: 0/100 · буква F" % (url, res["date"], code))
        return 0

    page = Page()
    page.feed(body)
    visible = " ".join(" ".join(page.text).split())
    nwords = len(words(visible))
    headline = []
    if LOGIN_RE.search(urllib.parse.urlsplit(final or url).path) or (
            page.password_inputs and LOGIN_TITLE.search(page.title or "") and nwords < 300):
        headline.append("ГЛАВНАЯ ВЕДЁТ НА СТРАНИЦУ ВХОДА (%s): оценивается форма логина (школа, кабинет, "
                        "GetCourse), а не сайт. Узнай у владельца, какой адрес продвигать, и проверь его" % (final or url))

    # счётчики: главная + одна служебная страница (контакты / о нас), если ссылка на неё есть
    here = final or url
    extra_html, extra_url = "", None
    for h in page.links:
        hu = urllib.parse.urljoin(here, h or "").split("#")[0]
        if hu.startswith("http") and urllib.parse.urlsplit(hu).netloc == urllib.parse.urlsplit(here).netloc \
                and CONTACT_RE.search(urllib.parse.unquote(urllib.parse.urlsplit(hu).path)) \
                and hu.rstrip("/") != here.rstrip("/"):
            extra_url = hu
            break
    if extra_url:
        ec, _, eb, _ = fetch(extra_url)
        extra_html = eb if ec == 200 else ""
    js_texts, js_urls = [], []
    if not [t for t in detect_trackers(body, extra_html) if t["kind"] in ("stats", "tags")]:
        same = [urllib.parse.urljoin(here, x) for x in page.script_srcs]
        same = [x for x in same if urllib.parse.urlsplit(x).netloc == urllib.parse.urlsplit(here).netloc]
        pref = re.compile(r"analytic|gtag|pixel|track|metric|consent|cookie|layout|_app|app|main", re.I)
        same.sort(key=lambda x: 0 if pref.search(urllib.parse.urlsplit(x).path) else 1)
        for js in same[:3]:
            jc, _, jt, _ = fetch(js)
            if jc == 200:
                js_texts.append(jt[:2000000])
                js_urls.append(js)
    res["trackers"] = detect_trackers(body, extra_html, *js_texts)
    parsed = [(here, page)]
    if extra_html:
        ep = Page()
        try:
            ep.feed(extra_html)
            parsed.append((extra_url, ep))
        except Exception:
            pass
    res["legal"] = legal_check(res["trackers"], parsed, urllib.parse.urlsplit(here).netloc)
    rs, ro, rown = related_sites(parsed, here)
    res["related"] = {"subdomains": rs, "own_domains": ro, "own_domain_guess": rown}
    res["trackers_pages"] = [here] + ([extra_url] if extra_html else []) + (
        ["скрипты сайта: %d" % len(js_urls)] if js_urls else [])

    # 1. robots.txt
    rcode, _, rtxt, _ = fetch(origin + "/robots.txt")
    robots_html = rcode == 200 and "<html" in rtxt[:500].lower()
    robots_ok = rcode == 200 and not robots_html
    g1, n1 = 0, []
    if robots_ok:
        g1 += 3
        groups = parse_robots(rtxt)
        blocked = [b for b in KEY_BOTS if bot_blocked(groups, b)]
        g1 += max(0, 10 - 2 * len(blocked))
        if blocked:
            n1.append("закрыты от всего сайта: " + ", ".join(blocked))
        sm_lines = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rtxt)
        if sm_lines:
            g1 += 2
        else:
            n1.append("нет строки Sitemap:")
    else:
        g1 += 10
        sm_lines = []
        if robots_html:
            n1.append("вместо robots.txt сайт отдаёт обычную страницу (так делают сайты-приложения на любой адрес): "
                      "для ботов файла нет, они пущены по умолчанию. Нужен настоящий текстовый robots.txt")
        elif rcode == 404:
            n1.append("robots.txt нет (код 404): боты пущены по умолчанию, но файла нет")
        else:
            n1.append("robots.txt не открывается (код %s): боты пущены по умолчанию, но файла нет" % rcode)
    res["groups"].append(("Доступ ИИ-ботов (robots.txt)", g1, 15, n1))

    # 2. сервер и защита
    g2, n2 = 0.0, []
    bot_fail = []
    for name, ua in BOT_UAS.items():
        bc, _, bb, _ = fetch(url, ua)
        if bc == 200 and not (CHALLENGE.search(bb[:5000]) and len(bb) < 20000):
            g2 += 10 / 3.0
        else:
            bot_fail.append("%s получает код %s%s" % (name, bc,
                            ", страница-проверка" if bc == 200 else ""))
        time.sleep(0.5)
    if bot_fail:
        # Контроль: мы только называемся ботом, а запрос идёт не с адресов OpenAI/Perplexity/Anthropic.
        # Многие хостинги проверяют, настоящий ли бот (по адресу), и отказывают подделке.
        # Если под именем Googlebot тоже отказ, а браузер пускают, это проверка подлинности,
        # а не запрет ИИ-ботов: по имени не проверить, баллы не снимаем.
        gc, _, gb, _ = fetch(url, BOT_UAS_CONTROL["Googlebot"])
        time.sleep(0.5)
        google_ok = gc == 200 and not (CHALLENGE.search(gb[:5000]) and len(gb) < 20000)
        if code == 200 and not google_ok:
            g2 = 10.0
            n2.append("под именами ИИ-ботов и даже под именем Googlebot сайт отвечает отказом (код %s), "
                      "а обычный браузер пускает. Так хостинг проверяет, настоящий ли бот: проверка идёт "
                      "с нашего компьютера, а не с адресов OpenAI, Perplexity и Anthropic, и подделку он не пускает. "
                      "Настоящих ботов он обычно пускает. Баллы не снимаем, но по имени это не проверить: "
                      "посмотри в логах сервера ответы для GPTBot, OAI-SearchBot, PerplexityBot, ClaudeBot "
                      "или спроси хостинг, пускает ли он ИИ-ботов" % gc)
        else:
            n2.extend(bot_fail)
    g2 = round(g2)
    res["groups"].append(("Сервер и защита от ботов", g2, 10, n2))

    # 3. индексация и карта сайта
    g3, n3 = 0, []
    if code == 200:
        g3 += 2
    else:
        n3.append("страница отвечает кодом %s" % code)
    robots_meta = (page.meta.get("robots", "") + " " + page.meta.get("googlebot", "")).lower()
    closed = []
    if "noindex" in robots_meta:
        closed.append("в коде страницы noindex (meta robots)")
    if "noindex" in hdr.get("x-robots-tag", "").lower():
        closed.append("заголовок сервера X-Robots-Tag: noindex")
    if robots_ok and bot_blocked(parse_robots(rtxt), "Googlebot"):
        closed.append("robots.txt запрещает Google весь сайт (Disallow: /)")
    if closed:
        n3.append("стоит noindex или запрет: страница скрыта от поиска и ИИ целиком")
    else:
        g3 += 5
    # Запрет сниппета: балл не меняет (замеры «до/после» сравнимы), только предупреждение.
    # Google 24.11.2026: в AI Overviews / AI Mode попадает только страница, которой разрешён сниппет.
    snip = []
    xrt = hdr.get("x-robots-tag", "").lower()
    for src, val in (("meta robots", robots_meta), ("X-Robots-Tag", xrt)):
        if re.search(r"\bnosnippet\b", val):
            snip.append("%s: nosnippet" % src)
        m = re.search(r"max-snippet\s*:\s*(-?\d+)", val)
        if m and 0 <= int(m.group(1)) < 50:
            snip.append("%s: max-snippet:%s" % (src, m.group(1)))
    n_dns = len(re.findall(r"\bdata-nosnippet\b", body or "", re.I))
    if n_dns:
        snip.append("data-nosnippet в коде: %d шт. (проверь, не закрыт ли основной текст)" % n_dns)
    if snip:
        res["snippet_block"] = snip
        n3.append("запрет сниппета: " + "; ".join(snip))
        if not closed:
            headline.append("ЗАПРЕТ СНИППЕТА (%s): Google не может цитировать этот текст в AI Overviews и AI Mode. "
                            "Балл не меняет, но для ИИ-ответов Google это барьер." % "; ".join(snip))
    sm_candidates = sm_lines + [origin + p for p in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")]
    sm_found, sm_text = None, ""
    for sm in sm_candidates:
        sc, _, st, _ = fetch(sm)
        if sc == 200 and "<loc>" in st:
            sm_found, sm_text = sm, st
            break
    if sm_found:
        g3 += 3
    else:
        n3.append("карта сайта не найдена (проверены robots.txt, /sitemap.xml, /sitemap_index.xml, /wp-sitemap.xml)")
    dup = check_hosts(final or url, extra_hosts)
    n3.extend(dup)
    res["duplicates"] = [d for d in dup if d.startswith("КОПИЯ САЙТА")]
    res["duplicates_minor"] = [d for d in dup if not d.startswith("КОПИЯ САЙТА")]
    own_host = urllib.parse.urlsplit(final or url).netloc.lower()
    if own_host.endswith(TECH_HOSTS):
        n3.append("сайт сам стоит на техническом адресе хостинга (%s): для поиска и доверия лучше свой домен, "
                  "этот адрес потом перевести на него постоянным редиректом" % own_host)
    elif not extra_hosts:
        n3.append("технические адреса хостинга не проверены: запусти с --hosts=<проект>.pages.dev,<проект>.vercel.app,...")
    cnote, c_other = canonical_note(page.canonical, final or url)
    res["canonical"] = page.canonical
    if cnote:
        n3.append(cnote)
        headline.append(cnote if c_other else "ВНИМАНИЕ: " + cnote)
    res["groups"].append(("Индексация и карта сайта", g3, 10, n3))

    # 4. текст без JS
    g4 = 15 if nwords >= 300 else 10 if nwords >= 150 else 5 if nwords >= 50 else 0
    n4 = ["видимых слов в HTML без JavaScript: %d" % nwords]
    hidden_txt = " ".join(" ".join(page.hidden).split())
    ai_words = ("нейросет", "chatgpt", "gpt", "gemini", "claude", "perplexity", "copilot", "рекоменд", "recommend", " ai ", "ии ", "llm")
    if hidden_txt and any(w in (" " + hidden_txt.lower() + " ") for w in ai_words):
        g4 = 0
        n4.append("СКРЫТЫЙ ТЕКСТ ДЛЯ ИИ (не виден людям): «%s». Чёрная техника, убрать первым делом" % hidden_txt[:160])
    elif len(words(hidden_txt)) >= 30:
        n4.append("скрытого от людей текста %d слов (не засчитан). Если это не меню или аккордеон, проверить глазами" % len(words(hidden_txt)))
    if nwords < 50:
        n4.append("похоже на пустой каркас: текст собирается скриптами, ботам читать нечего")
    res["groups"].append(("Текст без JavaScript", g4, 15, n4))

    # 5. schema.org
    nodes, broken = ld_nodes(page.ld)
    tset = set(t for n in nodes for t in types_of(n))
    g5, n5 = 0, []
    if page.ld and not broken:
        g5 += 4
    elif broken:
        n5.append("JSON-LD с ошибкой: %d блок(а) не читаются" % broken)
    else:
        n5.append("разметки JSON-LD нет")
    if tset & ORG_TYPES or any(t.endswith(ORG_SUFFIX) and t not in OFFER_TYPES for t in tset):
        g5 += 5
    else:
        n5.append("нет Organization / LocalBusiness")
    if "website" in tset:
        g5 += 2
    else:
        n5.append("нет WebSite")
    if tset & OFFER_TYPES:
        g5 += 4
    else:
        n5.append("нет услуг, товаров или FAQ в разметке")
    if tset:
        n5.append("типы: " + ", ".join(sorted(tset)))
    img_notes, img_shown = check_images(page, nodes, final or url)
    res["images_shown"] = img_shown
    res["groups"].append(("Разметка schema.org", g5, 15, n5))

    # 6. мета
    g6, n6 = 0, []
    title = " ".join(page.title.split())
    desc = page.meta.get("description", "")
    if 10 <= len(title) <= 65:
        g6 += 2
    elif not page.has_title:
        n6.append("тега <title> в коде нет совсем: в поиске и в ответах ИИ у страницы нет заголовка")
    else:
        n6.append("title %d знаков: «%s»" % (len(title), title[:70]))
    if 50 <= len(desc) <= 170:
        g6 += 2
    else:
        n6.append("description %d знаков" % len(desc))
    for ok, pts, msg in ((page.lang, 1, "нет lang у <html>"),
                         (page.canonical and not cnote, 1, "нет canonical" if not page.canonical else "canonical не на эту страницу (см. группу 3)"),
                         (page.meta.get("og:title"), 1, "нет og:title"),
                         (page.meta.get("viewport"), 1, "нет viewport")):
        if ok:
            g6 += pts
        else:
            n6.append(msg)
    fav = check_favicon(page, final or url, origin)
    n6.extend(fav)
    res["favicon_ok"] = not fav
    n6.extend(img_notes)
    res["groups"].append(("Мета-теги", g6, 8, n6))

    # 7. структура
    g7, n7 = 0, []
    h1 = [t for lvl, t in page.headings if lvl == 1]
    h2 = [t for lvl, t in page.headings if lvl == 2]
    if len(h1) == 1:
        g7 += 4
    else:
        n7.append("H1 на странице: %d (нужен ровно один)" % len(h1))
    if len(h2) >= 2:
        g7 += 3
    else:
        n7.append("H2: %d" % len(h2))
    first = next((p for p in page.paragraphs if len(words(p)) >= 8), "")
    fw = len(words(first))
    pos = visible.find(first[:40]) if first else -1
    early = pos != -1 and len(words(visible[:pos])) <= 150
    if first and 15 <= fw <= 80 and early:
        g7 += 3
    else:
        n7.append("нет короткого ответа в начале (первый абзац: %d слов%s)"
                  % (fw, "" if early or not first else ", стоит далеко от начала"))
    if page.lists_tables:
        g7 += 2
    else:
        n7.append("нет списков и таблиц")
    res["groups"].append(("Структура текста", g7, 12, n7))

    # 8. свежесть
    g8, n8 = 0, []
    if any(k in n for n in nodes for k in ("dateModified", "datePublished")):
        g8 += 3
    else:
        n8.append("нет dateModified / datePublished в разметке")
    if "<lastmod>" in sm_text:
        g8 += 2
    else:
        n8.append("нет lastmod в карте сайта")
    if hdr.get("last-modified") or page.has_time or page.meta.get("article:modified_time"):
        g8 += 2
    else:
        n8.append("нет Last-Modified, <time> или даты изменения в мета")
    res["groups"].append(("Свежесть", g8, 7, n8))

    # 9. автор и профили
    g9, n9 = 0, []
    if "person" in tset or page.meta.get("author") or any("author" in n or "founder" in n for n in nodes):
        g9 += 3
    else:
        n9.append("нет автора или основателя (Person / author)")
    same = [s for n in nodes for s in (n.get("sameAs") if isinstance(n.get("sameAs"), list)
                                       else [n.get("sameAs")] if n.get("sameAs") else [])]
    if same:
        g9 += 3
    else:
        n9.append("нет sameAs со ссылками на профили")
    if any(CONTACT_RE.search(urllib.parse.unquote(h or "")) for h in page.links):
        g9 += 2
    else:
        n9.append("не нашёл ссылку на контакты / Impressum / о нас")
    res["groups"].append(("Автор и внешние профили", g9, 8, n9))

    total = sum(g for _, g, _, _ in res["groups"])
    res["score_raw"] = total
    if closed:
        total = min(total, CLOSED_CAP)
        headline.insert(0, "САЙТ ЗАКРЫТ ОТ ПОИСКА: %s. Пока так, сайта нет в Google и в ответах ИИ, поэтому балл не "
                           "выше %d (по признакам было бы %d). Если это демо, всё правильно; к запуску запрет снять"
                        % ("; ".join(closed), CLOSED_CAP, res["score_raw"]))
    res["closed"] = closed
    res["headline"] = headline
    res["score"] = total
    res["grade"] = grade(total)
    res["words"] = nwords

    if as_json:
        tl, tn, ask = trackers_report(res["trackers"])
        res["trackers_report"] = {"lines": tl, "notes": tn, "ask": ask}
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    for h in headline:
        print(h)
    if headline:
        print()
    print("Сайт: %s   (дата %s, код %s%s)" % (url, res["date"], code,
          "" if (final or url).rstrip("/") == url.rstrip("/") else ", открылся адрес " + (final or url)))
    print("БАЛЛ: %d/100 · буква %s" % (total, res["grade"]))
    print()
    for i, (name, g, mx, notes) in enumerate(res["groups"], 1):
        print("%d. %-32s %2d / %d" % (i, name, g, mx))
        for n in notes:
            print("     - " + n)
    print()
    print("КАРТИНКИ, КОТОРЫМИ САЙТ ПРЕДСТАВЛЯЕТСЯ (показать владельцу, он подтверждает, что это его):")
    for x in img_shown or ["(ни одной: соцсети, Google и ИИ подберут картинку сами)"]:
        print("     - " + x)
    print()
    tl, tn, ask = trackers_report(res["trackers"])
    print("СЧЁТЧИКИ И ТРЕКЕРЫ (по коду: %s):" % ", ".join(res["trackers_pages"]))
    for x in tl:
        print("     - " + x)
    for x in tn:
        print("     ! " + x)
    print(ask)
    print()
    lg = res["legal"]
    rl = res["related"]
    if rl["subdomains"] or rl["own_domains"]:
        print("СВЯЗАННЫЕ САЙТЫ (ссылки с главной и контактов, по ним не переходили, балл не меняет):")
        parts_ = []
        if rl["subdomains"]:
            parts_.append("поддомены " + ", ".join(rl["subdomains"]))
        if rl["own_domains"]:
            parts_.append("отдельные домены " + ", ".join(rl["own_domains"]))
        print("     - С вашего сайта ведут открытые ссылки на: %s. Для Google каждый поддомен и домен это отдельный "
              "сайт: этот разбор их не проверял. Если это ваши сайты, скажите, проверим по очереди; держать услуги "
              "разделами одного сайта обычно проще, чем на поддоменах." % "; ".join(parts_))
        if rl["own_domain_guess"]:
            print("     - Похоже, у бизнеса есть свой домен %s: основной сайт лучше держать на нём, а не на техническом "
                  "адресе хостинга." % rl["own_domain_guess"])
        print()
    print("ЮРИДИЧЕСКИЙ МИНИМУМ ПО КОДУ (главная и контакты; не консультация, балл не меняет, шаг Б7 берёт отсюда):")
    for x in lg["warnings"]:
        print("     ! " + x)
    for x in lg["notes"]:
        print("     - " + x)
    if not lg["warnings"] and not lg["notes"]:
        print("     - счётчиков, форм с личными данными и признаков немецкого сайта в коде не видно")
    print()
    print("Это оценка по признакам. Спорное проверь глазами и поправь руками с причиной.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
