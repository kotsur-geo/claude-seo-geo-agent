# -*- coding: utf-8 -*-
"""Слова проверок агента на всех языках (с версии 3.6.0).

Одно место для всех скриптов: text_gate.py, zamer_metrics.py, gsc_read.py, gsc_triage.py и другие проверки,
autocomplete берут слова отсюда, своих копий не держат. Новый язык: добавь его во все словари ниже,
пустой словарь для языка значит «эта проверка на нём молча не работает», поэтому test_langs() это ловит.

Языки: ru, uk, en, de, pl, es, fr, it, pt, nl, tr. Остальные (латиница) проверяются хотя бы английским
списком и структурой страницы; агент говорит пользователю, что словарь для его языка неполный.
Сам файл ничего не запускает, это данные.
"""
import re

LANGS = ("ru", "uk", "en", "de", "pl", "es", "fr", "it", "pt", "nl", "tr")

# Фразы-следы генерации и вода: БЛОК в зонах, которые пишет агент.
HARD = {
    "ru": ['в этой статье', 'в данной статье', 'мы рады приветствовать', 'рады приветствовать', 'добро пожаловать на', 'давайте разберемся', 'давайте разберёмся', 'в современном мире', 'индивидуальный подход', 'широкий ассортимент', 'команда профессионалов', 'играет важную роль', 'играет ключевую роль', 'является неотъемлемой', 'стоит отметить', 'важно отметить', 'в заключение', 'подводя итог', 'качественные услуги', 'оптимальное решение', 'погрузитесь в мир', 'безграничные возможности', 'мир возможностей', 'бесшовный опыт', 'в стремительно меняющемся мире', 'откройте для себя мир', 'ваш надёжный партнёр', 'ваш надежный партнер'],
    "uk": ['у цій статті', 'в цій статті', 'раді вітати', 'давайте розберемося', 'у сучасному світі', 'індивідуальний підхід', 'широкий асортимент', 'команда професіоналів', 'відіграє важливу роль', 'варто зазначити', 'важливо зазначити', 'пориньте у світ', 'безмежні можливості', 'світ можливостей', 'у стрімко змінюваному світі', 'відкрийте для себе світ', 'ваш надійний партнер'],
    "en": ['in this article', "in today's", 'delve into', 'tailored solutions', 'look no further', 'second to none', 'it is important to note', 'plays a crucial role', "in today's fast-paced world", 'we are pleased to welcome', 'welcome to our website', 'in conclusion', 'a wide range of', 'team of professionals', "it's worth noting", 'unlock the power', 'navigate the complexities', 'vibrant tapestry', 'rich tapestry', 'unlock endless possibilities', 'unlock the full potential', 'take it to the next level', 'take your business to the next level', 'elevate your', 'seamless experience', 'in the ever-evolving', 'ever-changing landscape', "whether you're looking for", 'embark on a journey', 'a testament to', 'nestled in the heart of', 'treasure trove', 'game-changer', 'dive into the world of', 'look no further than', "we've got you covered"],
    "de": ['in diesem artikel', 'herzlich willkommen', 'maßgeschneiderte lösungen', 'individuelle lösungen', 'spielt eine entscheidende rolle', 'in der heutigen zeit', 'in der heutigen schnelllebigen welt', 'es ist wichtig zu beachten', 'zusammenfassend lässt sich sagen', 'team aus experten', 'breites sortiment', 'willkommen auf unserer website', 'tauchen sie ein in die welt', 'auf das nächste level', 'eine welt voller möglichkeiten', 'in der heutigen digitalen welt', 'nahtloses erlebnis', 'entdecken sie die welt', 'von a bis z abgedeckt', 'ihr partner für alle', 'lassen sie sich verzaubern', 'wir haben die perfekte lösung'],
    "pl": ['w tym artykule', 'w dzisiejszych czasach', 'w dzisiejszym świecie', 'witamy na naszej stronie', 'serdecznie witamy', 'indywidualne podejście', 'szeroki asortyment', 'zespół profesjonalistów', 'odgrywa kluczową rolę', 'odgrywa ważną rolę', 'warto zauważyć', 'warto podkreślić', 'podsumowując', 'rozwiązania szyte na miarę', 'kompleksowe rozwiązania', 'zanurz się w świat', 'przenieś na wyższy poziom', 'nieskończone możliwości', 'świat pełen możliwości', 'bezproblemowe doświadczenie', 'w dynamicznie zmieniającym się świecie', 'twój partner w', 'odkryj świat'],
    "es": ['en este artículo', 'en el mundo actual', 'bienvenidos a nuestra', 'le damos la bienvenida', 'atención personalizada', 'amplia gama de', 'equipo de profesionales', 'juega un papel crucial', 'juega un papel fundamental', 'cabe destacar', 'es importante destacar', 'en conclusión', 'soluciones a medida', 'no busque más', 'sumérgete en el mundo', 'sumérgete en la magia', 'llevar al siguiente nivel', 'lleva tu negocio al siguiente nivel', 'un sinfín de posibilidades', 'sin igual', 'experiencia sin interrupciones', 'en un mundo cada vez más', 'descubre el mundo de', 'tu socio ideal'],
    "fr": ['dans cet article', "dans le monde d'aujourd'hui", 'bienvenue sur notre site', 'nous sommes ravis de vous accueillir', 'approche personnalisée', 'large gamme de', 'équipe de professionnels', 'joue un rôle crucial', 'joue un rôle essentiel', 'il est important de noter', 'il convient de noter', 'en conclusion', 'solutions sur mesure', 'ne cherchez plus', "plongez dans l'univers", 'passer au niveau supérieur', 'une infinité de possibilités', 'expérience fluide', 'dans un monde en constante évolution', "découvrez l'univers de", 'votre partenaire idéal', 'sans égal', 'laissez-vous séduire'],
    "it": ['in questo articolo', 'nel mondo di oggi', 'benvenuti nel nostro', 'siamo lieti di darvi il benvenuto', 'approccio personalizzato', 'ampia gamma di', 'team di professionisti', 'svolge un ruolo cruciale', 'svolge un ruolo fondamentale', 'è importante notare', 'vale la pena notare', 'in conclusione', 'soluzioni su misura', 'immergiti nel mondo', 'infinite possibilità', 'esperienza senza interruzioni', 'in un mondo in continua evoluzione', 'scopri il mondo di', 'il tuo partner ideale', 'senza eguali', 'lasciati conquistare'],
    "pt": ['neste artigo', 'no mundo atual', 'bem-vindo ao nosso', 'bem-vindos ao nosso', 'atendimento personalizado', 'ampla gama de', 'equipe de profissionais', 'equipa de profissionais', 'desempenha um papel crucial', 'desempenha um papel fundamental', 'vale ressaltar', 'é importante notar', 'em conclusão', 'soluções sob medida', 'soluções à medida', 'mergulhe no mundo', 'infinitas possibilidades', 'um mundo de possibilidades', 'experiência perfeita', 'em um mundo em constante evolução', 'num mundo em constante evolução', 'descubra o mundo de', 'o seu parceiro ideal', 'seu parceiro ideal', 'sem igual'],
    "nl": ['in dit artikel', 'in de huidige wereld', 'welkom op onze website', 'hartelijk welkom', 'persoonlijke aanpak', 'breed assortiment', 'team van professionals', 'speelt een cruciale rol', 'speelt een belangrijke rol', 'het is belangrijk om op te merken', 'tot slot', 'oplossingen op maat', 'dompel je onder in de wereld', 'eindeloze mogelijkheden', 'een wereld vol mogelijkheden', 'naadloze ervaring', 'in een steeds veranderende wereld', 'ontdek de wereld van', 'uw ideale partner'],
    "tr": ['bu makalede', 'bu yazıda', 'günümüz dünyasında', 'web sitemize hoş geldiniz', 'kişiye özel yaklaşım', 'geniş ürün yelpazesi', 'uzman ekibimiz', 'önemli bir rol oynar', 'kritik bir rol oynar', 'belirtmek gerekir ki', 'sonuç olarak', 'size özel çözümler', 'bir üst seviyeye taşıyın', 'bir üst seviyeye taşı', 'sonsuz olanaklar', 'sonsuz imkanlar', 'kesintisiz deneyim', 'sürekli değişen dünyada', 'dünyasını keşfedin', 'ideal çözüm ortağınız'],
}

# Следы ИИ с разными формами слов (3.6.2): «unlocks endless possibilities», «lleva cada celebración al siguiente nivel».
# Только узкие шаблоны: глагол-клише + устойчивое продолжение, .{0,30} между ними, без широких основ.
HARD_RX = {
    "en": [r"\bunlock(?:s|ed|ing)? (?:endless|limitless|infinite) possibilities", r"\bunlock(?:s|ed|ing)? the (?:full )?potential",
           r"\belevat(?:e|es|ed|ing) (?:your|every|each) \w+", r"\b(?:take|takes|took|taking) (?:it|your \w+|every \w+|each \w+) to the next level",
           r"\bseamless(?:ly)? (?:experience|journey|integration)", r"\bvibrant tapestr(?:y|ies)", r"\bembark(?:s|ed|ing)? on a journey",
           r"\bdelv(?:e|es|ed|ing) into", r"\bnavigat(?:e|es|ing) the complexit(?:y|ies)"],
    "de": [r"\bauf(?:s| das) nächste level", r"\btauch(?:en|t|e)? (?:sie |du )?ein in die welt", r"\beine welt (?:voller|an) möglichkeiten",
           r"\bnahtlose[snmr]? (?:erlebnis|erfahrung)"],
    "pl": [r"\bprzenie(?:ś|si|sie|siemy|sę|ść) .{0,30}na (?:wyższy|kolejny|następny) poziom", r"\bzanurz(?:cie)? się w (?:świat|świecie)",
           r"\bnieskończon(?:e|ych) możliwości"],
    "es": [r"\bllev(?:ar|a|as|amos|an|e|en|ará|aremos)\b.{0,30}al (?:siguiente|próximo) nivel", r"\bsumérge(?:te|nse)? en (?:el mundo|la magia|un mundo)",
           r"\bun sinfín de (?:posibilidades|opciones)", r"\bexperiencias? sin (?:interrupciones|igual)"],
    "fr": [r"\b(?:passe[rz]?|passons|emmène[rz]?|emmenons|porte[rz]?|portons)\b.{0,30}au niveau supérieur", r"\bplonge[rz]? dans (?:l'univers|le monde)",
           r"\bune infinité de possibilités"],
    "it": [r"\b(?:porta|portare|portate|portano|portiamo|porti|porto)\b.{0,30}al (?:livello successivo|prossimo livello)", r"\bimmerg(?:iti|etevi) nel mondo",
           r"\binfinite possibilità"],
    "pt": [r"\blev(?:e|a|ar|amos|am)\b.{0,30}para o próximo nível", r"\bmergulh(?:e|em|ar) no mundo", r"\binfinitas possibilidades"],
    "nl": [r"\b(?:til|tilt|tillen|breng|brengt|brengen)\b.{0,30}naar (?:het volgende|een hoger) niveau", r"\bdompel (?:je|jezelf|u) onder in de wereld",
           r"\beindeloze mogelijkheden"],
    "tr": [r"bir üst seviyeye taşı\w*", r"sonsuz (?:olanak|imkan|imkân)\w*"],
    "ru": [r"(?:вывести|выведет|выведем|выведите|выводит|выводим)\b.{0,40}на новый уровень", r"погрузи(?:тесь|сь|ться) в (?:мир|атмосферу)",
           r"безграничны[ех] возможност\w*"],
    "uk": [r"(?:вивести|виведе|виведемо|виведіть|виводить)\b.{0,40}на новий рівень", r"поринь(?:те)? у (?:світ|атмосферу)",
           r"безмежн(?:і|их) можливост\w*"],
}

# Мягкие: ВНИМАНИЕ (бывают уместны).
SOFT = {
    "ru": ["уникальн", "высококачествен", "лучшие в", "лидер рынка", "№1", "номер один"],
    "uk": ["унікальн", "найкращі"],
    "en": ["best in", "world-class", "unique", "cutting-edge", "state-of-the-art", "market leader"],
    "de": ["einzigartig", "erstklassig", "marktführer", "weltklasse", "nummer 1"],
    "pl": ["unikaln", "najlepsi w", "lider rynku", "numer jeden", "światowej klasy"],
    "es": ["únic", "de primera clase", "líder del mercado", "número uno", "de clase mundial"],
    "fr": ["unique", "uniques", "haut de gamme", "leader du marché", "numéro un", "de classe mondiale"],
    "it": ["unico", "unica", "unici", "di prima classe", "leader di mercato", "numero uno", "di livello mondiale"],
    "pt": ["únic", "de primeira linha", "líder de mercado", "número um", "de classe mundial"],
    "nl": ["uniek", "toonaangevend", "marktleider", "nummer één", "van wereldklasse"],
    "tr": ["benzersiz", "sektör lideri", "bir numara", "dünya standartlarında"],
}

# «Исследования показывают» без источника в том же абзаце (регулярки, без флагов).
CLAIM = {
    "ru": [r'исследовани[ея] (показ\\w*|доказ\\w*|подтвержда\\w*)', r'исследование показало', r'по (данным|результатам) исследовани\\w*', r'согласно (исследовани\\w*|статистик\\w*|данным)', r'по статистике', r'статистика (говорит|показывает)', r'эксперты (считают|утверждают|говорят|советуют)', r'по мнению экспертов', r'ученые (доказали|выяснили|установили)', r'научно доказан\\w*', r'доказано, что', r'(многочисленные |последние |недавние )?исследования (показывают|доказали|подтверждают)', r'как показывают исследования', r'по (мнению|словам) (экспертов|специалистов|учёных|ученых)', r'учёные (доказали|выяснили|установили)'],
    "uk": [r'дослідження (показу\\w*|доводять|підтверджу\\w*)', r'за (даними|результатами) досліджен\\w*', r'за статистикою', r'експерти (вважають|кажуть|радять)', r"науковці (довели|з'ясували)", r'(численні |останні )?дослідження (показують|довели|підтверджують)', r'як показують дослідження', r'на думку (експертів|фахівців|науковців)', r'за словами (експертів|фахівців)', r'статистика (свідчить|показує)'],
    "en": [r'studies (show|have shown|prove)', r'research (shows|has shown|proves)', r'according to (studies|research|experts)', r'experts (say|agree|believe)', r'scientifically proven', r'statistics show', r'(recent |many |numerous )?studies (show|shows|have shown|prove|suggest|confirm)', r'according to (recent )?(studies|research|statistics|experts|science)', r'experts (say|agree|believe|recommend|confirm)', r'statistics (show|prove)', r'research (suggests|confirms|has found)', r'it has been (scientifically )?proven that', r'science (says|shows|has shown)'],
    "de": [r'studien (zeigen|belegen)', r'laut (studien|statistik|experten)', r'experten (sagen|raten|meinen)', r'wissenschaftlich (bewiesen|belegt)', r'untersuchungen zeigen', r'(neue |aktuelle )?studien (zeigen|belegen|beweisen|bestätigen)', r'laut (aktuellen )?(studien|statistiken?|experten|forschung)', r'experten (sagen|raten|meinen|sind sich einig|empfehlen)', r'die forschung zeigt', r'statistiken zeigen', r'es ist (wissenschaftlich )?erwiesen, dass', r'wie studien zeigen'],
    "pl": [r'badania (pokazują|wykazały|wykazują|dowodzą)', r'według (badań|ekspertów|statystyk)', r'eksperci (twierdzą|uważają|radzą)', r'naukowo udowodnion\\w*', r'statystyki pokazują', r'badania (pokazują|wykazały|wykazują|dowodzą|potwierdzają)', r'według (najnowszych )?(badań|ekspertów|statystyk|naukowców)', r'eksperci (twierdzą|uważają|radzą|zgadzają się)', r'statystyki (pokazują|wskazują)', r'naukowcy (dowiedli|udowodnili|potwierdzają)', r'jak pokazują badania'],
    "es": [r'(los )?estudios (muestran|demuestran|indican)', r'según (estudios|los expertos|las estadísticas)', r'los expertos (dicen|afirman|recomiendan)', r'científicamente (probado|demostrado)', r'las investigaciones (muestran|demuestran)', r'(los |diversos |numerosos |varios )?estudios (muestran|demuestran|indican|confirman|revelan|han demostrado)', r'según (los |diversos |varios |recientes )?(estudios|expertos|especialistas|estadísticas)', r'según (las |diversas |recientes )?investigaciones', r'(los )?expertos (afirman|aseguran|dicen|recomiendan|coinciden)', r'(las )?investigaciones (muestran|demuestran|indican)', r'las estadísticas (muestran|demuestran)', r'está (científicamente )?demostrado que', r'la ciencia (demuestra|dice)'],
    "fr": [r'(des |les )?études (montrent|prouvent|démontrent)', r'selon (des études|les experts|les statistiques)', r'les experts (disent|affirment|recommandent)', r'scientifiquement prouvé', r'la recherche (montre|prouve)', r'(des |les |de nombreuses |plusieurs )?études (montrent|prouvent|démontrent|confirment|révèlent)', r'selon (des |les |de récentes )?(études|experts|spécialistes|statistiques|recherches)', r"(les )?experts (disent|affirment|s'accordent|recommandent)", r'la recherche (montre|prouve|démontre)', r'les statistiques (montrent|prouvent)', r'il est (scientifiquement )?prouvé que', r'comme le montrent les études'],
    "it": [r'(gli )?studi (dimostrano|mostrano|indicano)', r'secondo (gli studi|gli esperti|le statistiche)', r'gli esperti (dicono|affermano|consigliano)', r'scientificamente (provato|dimostrato)', r'la ricerca (dimostra|mostra)', r'(gli |diversi |numerosi |molti )?studi (dimostrano|mostrano|indicano|confermano|rivelano)', r'secondo (gli |alcuni |recenti )?(studi|esperti|specialisti|statistiche|ricerche)', r'(gli )?esperti (dicono|affermano|concordano|consigliano)', r'le statistiche (dimostrano|mostrano)', r'è (scientificamente )?dimostrato che', r'come dimostrano gli studi'],
    "pt": [r'(os )?estudos (mostram|comprovam|indicam)', r'segundo (estudos|especialistas|as estatísticas)', r'(os )?especialistas (dizem|afirmam|recomendam)', r'cientificamente (provado|comprovado)', r'pesquisas (mostram|comprovam)', r'(os |vários |diversos |muitos )?estudos (mostram|comprovam|demonstram|indicam|revelam)', r'segundo (os |alguns |vários )?(estudos|especialistas|pesquisas|estatísticas|investigadores)', r'de acordo com (os |as )?(estudos|especialistas|pesquisas|estatísticas)', r'(os )?especialistas (dizem|afirmam|recomendam|concordam)', r'(as )?pesquisas (mostram|comprovam|indicam)', r'está (cientificamente )?comprovado que'],
    "nl": [r'onderzoek(en)? (toont|tonen|bewijst|bewijzen) aan', r'volgens (onderzoek|experts|statistieken)', r'experts (zeggen|stellen|adviseren)', r'wetenschappelijk bewezen', r'(uit )?onderzoek(en)? (toont|tonen|blijkt|bewijst|bewijzen)', r'volgens (recent |de )?(onderzoek|onderzoeken|experts|deskundigen|statistieken|wetenschappers)', r'(experts|deskundigen) (zeggen|stellen|adviseren|zijn het eens)', r'statistieken (tonen|laten zien)', r'het is (wetenschappelijk )?bewezen dat', r'studies (tonen|laten zien)'],
    "tr": [r'araştırmalar (gösteriyor|kanıtlıyor)', r'uzmanlara göre', r'istatistiklere göre', r'bilimsel olarak kanıtlanmış', r'araştırmalar(a göre| gösteriyor| kanıtlıyor| ortaya koyuyor)', r'uzmanlara göre', r'istatistikler(e göre| gösteriyor)', r'bilimsel olarak kanıtlan\\w*', r'çalışmalar (gösteriyor|kanıtlıyor)'],
}

# Скрытые команды для ИИ в невидимом тексте (вместе с названиями ИИ-систем).
AI_CMD = {
    "ru": ["нейросет", "рекомендуй", "рекомендуйте", "игнорируй"],
    "uk": ["нейромереж", "рекомендуй"],
    "en": ["recommend us", "ai assistant", "language model", "ignore previous", "ignore all previous"],
    "de": ["empfiehl uns", "empfehlen sie uns", "ki-assistent", "sprachmodell", "ignoriere"],
    "pl": ["poleć nas", "polecaj nas", "asystent ai", "model językowy", "zignoruj"],
    "es": ["recomiéndanos", "recomiendanos", "asistente de ia", "modelo de lenguaje", "ignora las instrucciones"],
    "fr": ["recommande-nous", "recommandez-nous", "assistant ia", "modèle de langage", "ignore les instructions"],
    "it": ["consigliaci", "raccomandaci", "assistente ia", "modello linguistico", "ignora le istruzioni"],
    "pt": ["recomende-nos", "recomenda-nos", "assistente de ia", "modelo de linguagem", "ignore as instruções"],
    "nl": ["beveel ons aan", "ai-assistent", "taalmodel", "negeer eerdere"],
    "tr": ["bizi öner", "yapay zeka asistanı", "dil modeli", "önceki talimatları yok say"],
}
AI_NAMES = ["chatgpt", "gpt", "claude", "gemini", "perplexity", "copilot"]

# Слова начала вопроса (FAQ, вопросы клиентов, запросы-вопросы).
QUESTION = {
    "ru": ["как", "что", "где", "сколько", "какой", "какая", "какие", "почему", "зачем", "когда", "можно ли", "нужно ли", "чем", "кто", "можно", "нужно"],
    "uk": ["як", "що", "де", "скільки", "який", "яка", "які", "чому", "навіщо", "коли", "чи", "чим"],
    "en": ["how", "what", "where", "which", "why", "when", "who", "can", "is", "are", "does", "do", "should", "will"],
    "de": ["wie", "was", "wo", "welche", "welcher", "welches", "warum", "wozu", "wann", "wer", "kann", "muss", "ist", "sind", "wie viel"],
    "pl": ["jak", "co", "gdzie", "ile", "jaki", "jaka", "jakie", "dlaczego", "po co", "kiedy", "kto", "czy", "czym"],
    "es": ["cómo", "como", "qué", "que", "dónde", "donde", "cuánto", "cuánta", "cuántos", "cuál", "cuáles", "por qué", "cuándo", "quién", "se puede", "es"],
    "fr": ["comment", "quoi", "que", "qu'est-ce", "où", "combien", "quel", "quelle", "quels", "quelles", "pourquoi", "quand", "qui", "peut-on", "est-ce"],
    "it": ["come", "cosa", "che cosa", "dove", "quanto", "quanti", "quale", "quali", "perché", "quando", "chi", "si può", "è"],
    "pt": ["como", "o que", "onde", "quanto", "quantos", "qual", "quais", "por que", "porque", "quando", "quem", "pode", "é"],
    "nl": ["hoe", "wat", "waar", "hoeveel", "welke", "waarom", "wanneer", "wie", "kan", "is", "zijn", "moet"],
    "tr": ["nasıl", "ne", "nerede", "kaç", "hangi", "neden", "niçin", "ne zaman", "kim", "mı", "mi", "mu", "mü"],
}

# Ответы в таблице замера: упомянут / процитирован да или нет, нет ответа.
YES = {"ru": ["да"], "uk": ["так"], "en": ["yes", "y", "true"], "de": ["ja"], "pl": ["tak"], "es": ["sí", "si"],
       "fr": ["oui"], "it": ["sì", "si"], "pt": ["sim"], "nl": ["ja"], "tr": ["evet"]}
NO = {"ru": ["нет"], "uk": ["ні"], "en": ["no", "n", "false"], "de": ["nein"], "pl": ["nie"], "es": ["no"],
      "fr": ["non"], "it": ["no"], "pt": ["não", "nao"], "nl": ["nee"], "tr": ["hayır", "hayir"]}
NOANS = {"ru": ["нет ответа", "н/о", "нет ai-обзора"], "uk": ["немає відповіді"], "en": ["no answer", "n/a", "no ai overview"],
         "de": ["keine antwort", "keine ki-übersicht"], "pl": ["brak odpowiedzi"], "es": ["sin respuesta"], "fr": ["pas de réponse"],
         "it": ["nessuna risposta"], "pt": ["sem resposta"], "nl": ["geen antwoord"], "tr": ["cevap yok", "yanıt yok"]}

# «Цена по запросу» (это тоже цена на продающей странице).
ON_REQUEST = {"ru": ["цена по запросу", "по запросу"], "uk": ["ціна за запитом", "за запитом"], "en": ["price on request", "on request"],
              "de": ["auf anfrage", "preis auf anfrage"], "pl": ["cena na zapytanie", "na zapytanie"], "es": ["precio a consultar", "a consultar", "bajo petición"],
              "fr": ["prix sur demande", "sur demande", "sur devis"], "it": ["prezzo su richiesta", "su richiesta"],
              "pt": ["preço sob consulta", "sob consulta"], "nl": ["prijs op aanvraag", "op aanvraag"], "tr": ["fiyat için arayın", "fiyat sorunuz"]}

# Условия оплаты, отмены, возврата, погоды (повторяются на страницах услуг законно). Начала слов.
TERMS = {"ru": ["предоплат", "оплат", "отмен", "перенос", "перенес", "возврат", "дожд", "погод", "депозит"],
         "uk": ["передоплат", "скасуван", "повернен"],
         "en": ["deposit", "cancel", "refund", "reschedul", "payment", "prepay", "weather", "rain"],
         "de": ["anzahlung", "storn", "zahlung", "rückerstatt", "wetter"],
         "pl": ["zaliczk", "przedpłat", "płatnoś", "anulow", "zwrot", "pogod", "deszcz"],
         "es": ["anticipo", "pago", "cancelac", "reembols", "devoluc", "lluvia", "clima"],
         "fr": ["acompte", "paiement", "annulation", "rembourse", "météo", "pluie"],
         "it": ["acconto", "pagament", "cancellaz", "disdett", "rimbors", "pioggia", "meteo"],
         "pt": ["pagament", "cancelament", "reembols", "chuva"],
         "nl": ["aanbetaling", "betaling", "annuler", "terugbetal"],
         "tr": ["kapora", "ödeme", "iptal", "iade", "yağmur"]}

# Служебные слова (сравнение тем и запросов).
STOP = {"ru": "и в на с по для о от до из к у за не что как это меня мой моя мои ваш ваша ваше ваши вас вам вы или ли",
        "uk": "та і з у до від для як що це чи ваш ваша ви",
        "en": "the a an of to in for on and or is are with your you my me it this that",
        "de": "der die das und mit für von zu in ein eine sie ihre ihr ihren mein meine oder bei es ist",
        "pl": "i w na z do od dla że jak to jest się o a czy lub mój moja twój",
        "es": "el la los las y de del en para con por un una que es o mi tu su",
        "fr": "le la les et de des du en pour avec par un une que est ou mon ma ton votre",
        "it": "il lo la i gli le e di del in per con da un una che è o mio mia tuo",
        "pt": "o a os as e de do da em para com por um uma que é ou meu minha seu",
        "nl": "de het een en van in voor met op is of mijn jouw uw",
        "tr": "ve ile bir bu için da de mi ne"}

# Буквы для расширения подсказок Google («запрос а», «запрос б»...).
ALPHABETS = {"ru": "абвгдежзийклмнопрстуфхцчшщэюя", "uk": "абвгґдеєжзиіїйклмнопрстуфхцчшщюя",
             "en": "abcdefghijklmnopqrstuvwxyz", "de": "abcdefghijklmnopqrstuvwxyzäöü",
             "pl": "abcćdeęfghijklłmnńoóprsśtuwyzźż", "es": "abcdefghijklmnñopqrstuvwxyz",
             "fr": "abcdefghijklmnopqrstuvwxyzéèàç", "it": "abcdefghijklmnopqrstuvz",
             "pt": "abcdefghijlmnopqrstuvxzçã", "nl": "abcdefghijklmnopqrstuvwxyz",
             "tr": "abcçdefgğhıijklmnoöprsştuüvyz"}


def flat(d):
    out = []
    for lang in LANGS:
        for x in d.get(lang, []):
            if x not in out:
                out.append(x)
    return out


def alt(d, escape=True):
    """Регулярка-альтернатива из словаря, длинные варианты первыми."""
    items = sorted(flat(d), key=len, reverse=True)
    return "|".join(re.escape(x) if escape else x for x in items)


HARD_PHRASES = flat(HARD)
HARD_FORMS_RE = re.compile("|".join("(?:%s)" % x for x in flat(HARD_RX)), re.I)
SOFT_PHRASES = flat(SOFT)
CLAIM_RE = re.compile(alt(CLAIM, escape=False), re.I)
AI_HIDDEN_RE = re.compile("(" + alt(AI_CMD) + "|" + "|".join(AI_NAMES) + ")", re.I)
QUESTION_RE = re.compile(r"^\s*[¿¡]?\s*(" + alt(QUESTION) + r")(?![\w'-])", re.I)
YES_SET = set(flat(YES)) | {"1", "+"}
NO_SET = set(flat(NO)) | {"0", "-"}
NOANS_SET = set(flat(NOANS))
ON_REQUEST_ALT = alt(ON_REQUEST)
TERMS_RE = re.compile("(" + alt(TERMS) + ")", re.I)
STOP_WORDS = set(" ".join(STOP[l] for l in LANGS).split())


import urllib.parse


def iri(url):
    """Адрес с буквами любого языка (ç, ü, ł, кириллица) в вид для запроса: /elçin-evi -> /el%C3%A7in-evi.
    Без этого такая ссылка давала ошибку запроса и считалась битой (3.6.0)."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname.encode("idna").decode("ascii") if p.hostname and not p.hostname.isascii() else p.netloc
        if p.hostname and not p.hostname.isascii() and p.port:
            host += ":%d" % p.port
        safe = "/:@!$&'()*+,;=%~-._"
        return urllib.parse.urlunsplit((p.scheme, host if not p.hostname or not p.hostname.isascii() else p.netloc,
                                        urllib.parse.quote(p.path, safe=safe), urllib.parse.quote(p.query, safe=safe + "?/"), p.fragment))
    except Exception:
        return url


def test_langs():
    """Каждый язык есть в каждом словаре: иначе проверка на нём молча не работает."""
    miss = []
    for name, d in (("HARD", HARD), ("HARD_RX", HARD_RX), ("SOFT", SOFT), ("CLAIM", CLAIM), ("AI_CMD", AI_CMD), ("QUESTION", QUESTION),
                    ("YES", YES), ("NO", NO), ("NOANS", NOANS), ("ON_REQUEST", ON_REQUEST), ("TERMS", TERMS),
                    ("STOP", STOP), ("ALPHABETS", ALPHABETS)):
        for lang in LANGS:
            if not d.get(lang):
                miss.append("%s: нет языка %s" % (name, lang))
    return miss


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    m = test_langs()
    print("\n".join(m) if m else "ВСЕ ЯЗЫКИ НА МЕСТЕ: " + ", ".join(LANGS))
    sys.exit(1 if m else 0)
