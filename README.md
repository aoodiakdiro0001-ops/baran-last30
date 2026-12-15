# baran-last30 — Last-30-days research digest (Hacker News + GitHub)

**What shipped in AI in the last 30 days — one command, ranked, linked.**

Agents and builders drown in stale search results. `baran30` queries
Hacker News and GitHub for a topic, windows it to the last N days, and
emits a clean Markdown digest (or JSON) ranked by real engagement —
points/comments on HN, stars for repos created in the window.

```bash
python3 baran30.py "ai agent skills" --days 30
python3 baran30.py "ocr search" --days 14 --out digest.md
python3 baran30.py "rag pipeline" --json
```

Example output:

```markdown
## Hacker News (2)
- [Show HN: local OCR search](https://news.ycombinator.com/item?id=4001) — 2026-12-10 · 42 pts · 17 comments

## GitHub repositories (2)
- [baranvilabs/ocr-tool](https://github.com/x/ocr-tool) — ★ 128 · 2026-12-01 — Search text inside images, locally.
```

## Details

- **HN:** Algolia API, `created_at_i` window filter, score = points + comments.
- **GitHub:** repository search `created:>DATE`, sorted by stars.
  Optional `GITHUB_TOKEN` env var raises rate limits (never required,
  never stored by the tool).
- **Offline mode:** `--hn-file` / `--github-file` replay saved JSON
  responses — built for agents, CI and tests.
- **Options:** `--days N` (default 30), `--source hn,github`,
  `--out FILE`, `--json`.

Requirements: Python 3.8+ standard library only. No API key, no account,
no telemetry. Network calls go only to the two public APIs (and are
skipped entirely in file mode).

Tests (offline fixtures): `python3 -m unittest -v`

MIT © 2026 Baran Avisat <baranavisat@gmail.com>

---

## العربية

**ماذا نُشر في الذكاء الاصطناعي خلال آخر 30 يوماً — بأمر واحد، مرتباً وموثّقاً بالروابط.**

أداة `baran30` تبحث في Hacker News وGitHub عن موضوع ما، تحصره في آخر N يوماً، وتُخرج ملخصاً مرتباً بالتفاعل الحقيقي (نقاط وتعليقات HN، نجوم مستودعات أُنشئت داخل النافذة) بصيغة Markdown أو JSON. بلا مفتاح API وبلا حساب، وبوضع عدم اتصال عبر ملفات JSON محفوظة للوكلاء والاختبارات. مكتبة Python المعيارية فقط.

رخصة MIT © 2026 Baran Avisat.
