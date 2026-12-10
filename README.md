# Claude Code SEO & GEO skill: free AI SEO agent for Claude Code

**An AI SEO agent for Claude Code that makes your website visible in Google and in AI answers (ChatGPT, Google AI Mode, Perplexity, Gemini, Copilot), and fixes it, not just reports.** One session, about an hour: it connects to your site, scores it 0-100, measures whether AI assistants mention you today, collects what your customers actually search for, rewrites titles, descriptions, H1 and key texts, adds schema, robots.txt and sitemap.xml, shows everything on a preview link first, and publishes to the live site only after your "yes". Free, by [Anna Kotsur · SEO & GEO](https://annakotsur.com).

[Step-by-step guide with video](https://kotsur-geo.github.io/claude-seo-geo-agent/) · [PRO version](https://annakotsur.com/en/seo-geo-agent) · [License](LICENSE.md)

## What it does (steps 1-8)

| Step | What happens |
|---|---|
| 1. Connect | Finds where the site lives: Vercel, Cloudflare, GitHub or a folder on your computer. Makes a backup before the first change. WordPress, Shopify, Wix, Tilda: it prepares the code and tells you which field to paste it into. |
| 2. Diagnosis | Score 0-100 across 9 groups: AI bot access, bot protection on the server, noindex, text visible without JavaScript, hidden text, schema, headings, structure, freshness, author. Plus mobile speed and an inventory of every page. |
| 3. "Before" measurement | 5 questions the way real customers ask them, in ChatGPT, Google and Perplexity, logged out, with screenshots: are you named, linked, who is recommended instead. |
| 4. Search demand | Free Google autocomplete and "People also ask": one main query per page, a page map you approve. |
| 5. Fixes | Titles, descriptions, H1, homepage text, FAQ, schema.org, robots.txt, sitemap.xml, link preview, favicon, 404. What already works is left alone. |
| 6. Preview, then live | Preview first. Live only after your "yes". Then it checks the live site by code. Google Search Console and Bing Webmaster are connected step by step. |
| 7. Legal minimum | Checks imprint, privacy policy and cookie notice requirements for your country (it does not write legal texts). |
| 8. Summary | Score before and after, what changed, what to expect, what to do next. Ask "repeat the measurement" in 4-8 weeks to compare. |

**Honest frame.** No guarantees of rankings, traffic or leads: AI answers change. AI access opens as soon as the fixes are live; first mentions in AI answers usually take 2-8 weeks. White-hat only: no hidden text for AI, no bought links, no fake reviews. No paid APIs needed.

## Install (one command)

You need the Claude desktop app (Code tab) or Claude Code CLI, plus [Node.js LTS](https://nodejs.org) and [Python 3](https://www.python.org/downloads/) (on Windows tick "Add python.exe to PATH").

macOS / Linux:
```bash
git clone https://github.com/kotsur-geo/claude-seo-geo-agent.git ~/.claude/skills/seo-geo-agent
```

Windows (PowerShell):
```powershell
git clone https://github.com/kotsur-geo/claude-seo-geo-agent.git "$env:USERPROFILE\.claude\skills\seo-geo-agent"
```

No git? Click **Code → Download ZIP**, unzip, rename the folder to `seo-geo-agent` and put it into `~/.claude/skills/` (Windows: `C:\Users\<you>\.claude\skills\`). You should end up with `.claude/skills/seo-geo-agent/SKILL.md`. Then quit Claude completely and open it again.

## First run

Create a folder for your site, open it in Claude Code and write:
```
Here is my site: https://your-site.com. Do SEO and GEO.
```
Next time, in the same folder:
```
Continue SEO/GEO
```
The agent talks to you in your language and builds its report (`REPORT.html`) in your language too. Its text checks know 11 languages: English, German, Polish, Spanish, French, Italian, Portuguese, Dutch, Turkish, Ukrainian, Russian. Its internal instructions are in Russian; you never need to read them. Progress is saved in `seo-geo-project.md` in your folder, so you can stop and come back any time.

Update: `git pull` inside `.claude/skills/seo-geo-agent`.

## Safe by design

- Nothing goes live without your "yes"; preview first, backup before the first change.
- No passwords in chat: you log in to your accounts yourself in the browser.
- Does not delete anything on hosting, does not touch DNS, does not switch on anything paid.
- Integrity check: if a file of the agent is changed or missing, it stops and asks you to reinstall (`scripts/_guard.py`).

## Want more: PRO

When the quick start is done, [PRO](https://annakotsur.com/en/seo-geo-agent) goes further: rewrites your sales pages (services, packages, prices) for Google and AI, connects analytics (GA4, Clarity), runs the "after" measurement in 4 weeks with the same questions, and gives recommendations for your site. Includes 12 months of updates. Questions: [Telegram @anettiya](https://t.me/anettiya) · info@annakotsur.com.

## License

Free for your own and your clients' websites. Do not modify, take apart, resell or republish the agent. Full text: [LICENSE.md](LICENSE.md). © Anna Kotsur.

---

# SEO/GEO агент для Claude Code: бесплатная версия

Агент делает сайт видимым в Google и в ответах ИИ (ChatGPT, Google AI-режим, Perplexity, Gemini, Copilot) и сам вносит правки, а не только пишет отчёт. Один заход, около часа: подключение к сайту, диагноз баллом 0-100, замер «до» в нейросетях, запросы клиентов, заголовки и тексты, разметка, robots.txt и карта сайта, пробная ссылка и выкладка только после вашего «да», Search Console и Bing, юридический минимум по стране, итог.

[Пошаговый гайд с видео](https://kotsur-geo.github.io/claude-seo-geo-agent/ru/) · [Версия PRO](https://annakotsur.com/seo-geo-agent) · [Лицензия](LICENSE.md) · [Запуск SEO и GEO и сопровождение](https://annakotsur.com/seo) · [Аудит сайта](https://annakotsur.com/audit)

**Честно:** гарантий позиций и заявок нет, ответы ИИ меняются. Доступ для ИИ открывается сразу после выкладки, первые упоминания обычно через 2-8 недель.

## Установка

Нужны приложение Claude (вкладка Code), [Node.js LTS](https://nodejs.org) и [Python](https://www.python.org/downloads/) (на Windows отметьте «Add python.exe to PATH»).

Windows (PowerShell):
```powershell
git clone https://github.com/kotsur-geo/claude-seo-geo-agent.git "$env:USERPROFILE\.claude\skills\seo-geo-agent"
```
macOS / Linux:
```bash
git clone https://github.com/kotsur-geo/claude-seo-geo-agent.git ~/.claude/skills/seo-geo-agent
```
Без git: **Code → Download ZIP**, распакуйте, папку переименуйте в `seo-geo-agent` и положите в `.claude/skills/`. Потом полностью закройте Claude и откройте снова.

## Первый запуск

Создайте папку под сайт, откройте её в Claude Code и напишите:
```
Вот мой сайт: https://ваш-сайт.com. Сделай SEO и GEO.
```
В следующий раз в той же папке: `Продолжим SEO/GEO`. Обновление: `git pull` в папке агента.

## Дальше: PRO

После быстрого старта [PRO](https://annakotsur.com/seo-geo-agent) переписывает продающие страницы (услуги, пакеты, цены), подключает аналитику, через 4 недели делает замер «после» теми же вопросами и даёт рекомендации под ваш сайт. 12 месяцев обновлений. Вопросы: [Telegram @anettiya](https://t.me/anettiya), info@annakotsur.com.

## Лицензия

Бесплатно для своих сайтов и сайтов клиентов. Менять, разбирать, перепродавать и выкладывать агента под своим именем нельзя: [LICENSE.md](LICENSE.md). © Анна Коцур, [annakotsur.com](https://annakotsur.com).
