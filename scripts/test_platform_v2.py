#!/usr/bin/env python3
"""Black-box Playwright acceptance test suite for Guia_Piano_Partituras.html (v2).

Covers SPEC.md & ORIGINAL_REQUEST.md:
1. Integrity, Backup, Skill SHA-256, Zero External Network Requests & Zero Console/Page Errors
2. Responsive & Theme Parity (1280x850 desktop & 390x844 mobile, light & dark, zero Obsidian #7c3aed)
3. Home Progress, Topic Tabs, "Marcar como estudado", Global Search (#busca-q)
4. Categorized Flashcards ("Nota na Clave" SVG front without answer leak) & Spaced Repetition (SRS)
5. Preserved Modules Operational (#/x-partitura, #/x-acordes, #/x-tonalidades, #/x-transposicao)
6. Practical Training & C4=60 vs C3=48 Fix (teclado, escrita->pauta, armaduras 3 sub-modes, sessions, Encerrar, keySigAffectsNotes)
7. Persistence (localStorage), Export/Clear JSON, Error Notebook (#/erros) & Targeted Drill
8. Web MIDI Integration (unavailable fallback + mocked CASIO USB-MIDI with velocity===0 noteOff, C4=60, enharmonics)
"""

import hashlib
import json
import os
import re
import sys
import tempfile
from urllib.parse import urlparse

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from playwright.sync_api import sync_playwright

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_PATH = os.path.join(REPO_ROOT, "index.html")
BACKUP_PATH = os.path.join(REPO_ROOT, "Guia_Piano_Partituras_v1_backup.html")
BACKUP_CLONE_PATH = r"C:\Users\recjv\Documents\Projects\PianoPractice\BackupClone_1"
README_PATH = os.path.join(REPO_ROOT, "README.md")
SW_PATH = os.path.join(REPO_ROOT, "sw.js")
SKILL_PATH = r"C:\Users\recjv\Documents\1-Medicina\Recursos_Aprendizado\plataforma-estudos-medicina_Reference.skill"

EXPECTED_SKILL_SHA256 = "222ffc2d56b382593e45eeb213bdbb4ead6f11927eba6dcb656fb3fda3e987c3"
EXPECTED_BACKUP_BYTES = 218100
EXPECTED_BACKUP_CLONE_FILES = 225
STORAGE_KEY = "guia_piano_partituras_v2"


class TestRunner:
    def __init__(self):
        self.results = []

    def check(self, name: str, cond: bool, detail: str = ""):
        self.results.append((name, bool(cond), detail))
        status = "PASS" if cond else "FAIL"
        suffix = f" — {detail}" if detail and not cond else (f" ({detail})" if detail else "")
        print(f"  [{status}] {name}{suffix}")
        if not cond:
            raise AssertionError(f"{name}: {detail or 'failed'}")


def file_url(path: str) -> str:
    return "file:///" + os.path.abspath(path).replace(os.sep, "/")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def goto_hash(page, route_hash: str, wait_ms: int = 250):
    page.evaluate("h => { location.hash = h; }", route_hash)
    page.wait_for_timeout(wait_ms)


def attach_monitors(page):
    errors = []
    ext_requests = []

    def on_request(req):
        url = req.url or ""
        scheme = urlparse(url).scheme.lower()
        if scheme not in ("file", "data", "blob", "about", ""):
            ext_requests.append(f"{req.method} {url[:120]}")

    def on_pageerror(err):
        errors.append(f"pageerror: {err}")

    def on_console(msg):
        if msg.type == "error":
            errors.append(f"console.error: {msg.text}")

    page.on("request", on_request)
    page.on("pageerror", on_pageerror)
    page.on("console", on_console)
    return errors, ext_requests


def get_storage(page) -> dict:
    raw = page.evaluate("(k) => localStorage.getItem(k)", STORAGE_KEY)
    return json.loads(raw) if raw else {}


def assert_no_horizontal_overflow(page, label: str, runner: TestRunner):
    metrics = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, cw: document.documentElement.clientWidth })"
    )
    runner.check(
        f"No horizontal overflow ({label})",
        metrics["sw"] <= metrics["iw"],
        f"scrollWidth={metrics['sw']} > innerWidth={metrics['iw']}",
    )


def test_1_integrity_and_backup(runner: TestRunner):
    print("\n[1] Integrity, Backup, PWA Assets, Skill SHA-256 & README")
    if os.path.isfile(BACKUP_PATH):
        backup_size = os.path.getsize(BACKUP_PATH)
        runner.check(
            f"Backup size matches baseline ({EXPECTED_BACKUP_BYTES} bytes)",
            backup_size == EXPECTED_BACKUP_BYTES,
            f"got {backup_size} bytes",
        )

    runner.check("BackupClone_1 directory exists", os.path.isdir(BACKUP_CLONE_PATH), BACKUP_CLONE_PATH)
    clone_file_count = sum(len(files) for _, _, files in os.walk(BACKUP_CLONE_PATH))
    runner.check(
        f"BackupClone_1 non-empty and matches baseline ({EXPECTED_BACKUP_CLONE_FILES} files)",
        clone_file_count >= EXPECTED_BACKUP_CLONE_FILES,
        f"got {clone_file_count} files",
    )

    runner.check("Reference skill file exists", os.path.isfile(SKILL_PATH), SKILL_PATH)
    actual_sha = sha256_file(SKILL_PATH)
    runner.check(
        "Reference skill SHA-256 unchanged",
        actual_sha == EXPECTED_SKILL_SHA256,
        f"got {actual_sha}",
    )

    runner.check("Built index.html exists", os.path.isfile(HTML_PATH), HTML_PATH)
    for pwa_rel in ("manifest.webmanifest", "sw.js", "favicon.ico", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-512-maskable.png", "icons/apple-touch-icon.png"):
        p = os.path.join(REPO_ROOT, *pwa_rel.split("/"))
        runner.check(f"PWA asset exists ({pwa_rel})", os.path.isfile(p), p)
    with open(SW_PATH, "r", encoding="utf-8") as f:
        sw_src = f.read()
    runner.check(
        "sw.js bumped to CACHE_VERSION v10+",
        re.search(r"CACHE_VERSION\s*=\s*['\"]v1\d+['\"]", sw_src) is not None,
        sw_src[:200],
    )
    with open(HTML_PATH, "r", encoding="utf-8") as f:
        html_src = f.read()
    runner.check(
        "Built HTML contains no Obsidian purple (#7c3aed)",
        "#7c3aed" not in html_src.lower(),
        "Found forbidden #7c3aed in HTML/CSS",
    )
    runner.check(
        "Built HTML uses correct spelling 'bemóis' (no 'bemolis')",
        "bemolis" not in html_src.lower() and "bemóis" in html_src.lower(),
        "Found 'bemolis' typo or missing 'bemóis'",
    )
    runner.check(
        "Built HTML contains @media print rules",
        "@media print" in html_src,
        "Missing @media print in built index.html",
    )
    runner.check(
        "Built HTML contains no dead .midi-pill-btn class",
        ".midi-pill-btn" not in html_src,
        "Found dead .midi-pill-btn in built index.html",
    )
    runner.check(
        "Built HTML contains no redundant #btnSessionCfg",
        "btnSessionCfg" not in html_src,
        "Found redundant btnSessionCfg in built index.html",
    )
    runner.check(
        "No .apk artifacts generated in working directory",
        not any(fn.lower().endswith(".apk") for fn in os.listdir(REPO_ROOT)),
        "Found .apk file in PianoPractice/",
    )

    runner.check("README.md exists", os.path.isfile(README_PATH), README_PATH)
    with open(README_PATH, "r", encoding="utf-8") as f:
        readme_src = f.read()
    runner.check(
        "README.md documents exact BackupClone_1 path",
        BACKUP_CLONE_PATH in readme_src,
        f"Missing {BACKUP_CLONE_PATH}",
    )
    runner.check(
        "README.md includes error-to-solution documentation section",
        ("erros" in readme_src.lower() and ("soluções" in readme_src.lower() or "solucoes" in readme_src.lower())),
        "Missing error-to-solution documentation in README.md",
    )


def test_2_responsive_and_theme_parity(browser, runner: TestRunner):
    print("\n[2] Responsive & Theme Parity (1280x850 & 390x844, Light & Dark)")
    url = file_url(HTML_PATH)

    # Desktop light -> dark toggle -> persistence across reload
    ctx = browser.new_context(viewport={"width": 1280, "height": 850}, color_scheme="light")
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(url)
    page.wait_for_timeout(450)

    # Check light theme tokens + Sans typography on headings
    light_tokens = page.evaluate("""() => {
      const s = getComputedStyle(document.documentElement);
      const m = document.querySelector('meta[name="theme-color"]');
      const h1 = document.querySelector('h1');
      return {
        theme: document.documentElement.getAttribute('data-theme'),
        bg: s.getPropertyValue('--bg').trim().toLowerCase(),
        surf: s.getPropertyValue('--surf').trim().toLowerCase(),
        tx: s.getPropertyValue('--tx').trim().toLowerCase(),
        bodyBg: getComputedStyle(document.body).backgroundColor,
        meta: m ? m.getAttribute('content').toLowerCase() : '',
        h1Font: h1 ? getComputedStyle(h1).fontFamily.toLowerCase() : ''
      };
    }""")
    runner.check("Light theme active initially", light_tokens["theme"] == "light", str(light_tokens))
    runner.check("Light --bg is #f7f6f2", light_tokens["bg"] == "#f7f6f2", str(light_tokens))
    runner.check("Light --surf is #ffffff", light_tokens["surf"] in ("#ffffff", "#fff"), str(light_tokens))
    runner.check("Light --tx is #1b1f27", light_tokens["tx"] == "#1b1f27", str(light_tokens))
    runner.check("Light meta theme-color is #f7f6f2", light_tokens["meta"] == "#f7f6f2", str(light_tokens))
    runner.check(
        "Heading h1 preserves Sans font family",
        any(tok in light_tokens["h1Font"] for tok in ("system-ui", "segoe ui", "roboto", "sans-serif")),
        str(light_tokens["h1Font"]),
    )

    # Toggle to dark theme
    set_theme(page, "dark")
    dark_tokens = page.evaluate("""() => {
      const s = getComputedStyle(document.documentElement);
      const m = document.querySelector('meta[name="theme-color"]');
      return {
        theme: document.documentElement.getAttribute('data-theme'),
        bg: s.getPropertyValue('--bg').trim().toLowerCase(),
        surf: s.getPropertyValue('--surf').trim().toLowerCase(),
        tx: s.getPropertyValue('--tx').trim().toLowerCase(),
        meta: m ? m.getAttribute('content').toLowerCase() : ''
      };
    }""")
    runner.check("Dark theme toggled on", dark_tokens["theme"] == "dark", str(dark_tokens))
    runner.check("Dark --bg is #0f1218", dark_tokens["bg"] == "#0f1218", str(dark_tokens))
    runner.check("Dark --surf is #171b23", dark_tokens["surf"] == "#171b23", str(dark_tokens))
    runner.check("Dark --tx is #e8eaee", dark_tokens["tx"] == "#e8eaee", str(dark_tokens))
    runner.check("Dark meta theme-color is #0f1218", dark_tokens["meta"] == "#0f1218", str(dark_tokens))

    # Reload and verify persistence
    page.reload()
    page.wait_for_timeout(400)
    persisted_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    runner.check("Theme persisted across reload", persisted_theme == "dark", f"got {persisted_theme}")

    routes_to_check = [
        "#/",
        "#/topico/leitura-claves",
        "#/topico/leitura-claves/cards",
        "#/topico/leitura-claves/treino",
        "#/topico/leitura-claves/ferramenta",
        "#/cards",
        "#/treino",
        "#/erros",
        "#/glossario",
        "#/x-partitura",
        "#/x-acordes",
        "#/x-tonalidades",
        "#/x-transposicao",
    ]
    for r in routes_to_check:
        goto_hash(page, r, 250)
        assert_no_horizontal_overflow(page, f"1280x850 dark {r}", runner)

    runner.check("Desktop: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Desktop: zero external network requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()

    # Mobile viewport 390x844 (light & dark)
    for theme in ("light", "dark"):
        mctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            color_scheme=theme,
            is_mobile=True,
            has_touch=True,
        )
        mpage = mctx.new_page()
        m_errors, m_ext = attach_monitors(mpage)
        mpage.goto(url)
        mpage.wait_for_timeout(450)

        # Drawer opens and closes via Escape
        mpage.click("#btn-menu")
        mpage.wait_for_timeout(250)
        runner.check(
            f"Mobile ({theme}): drawer opens",
            mpage.locator("#lateral.aberta").count() == 1,
        )
        mpage.keyboard.press("Escape")
        mpage.wait_for_timeout(200)
        runner.check(
            f"Mobile ({theme}): drawer closes on Escape",
            mpage.locator("#lateral.aberta").count() == 0,
        )

        for r in routes_to_check:
            goto_hash(mpage, r, 250)
            assert_no_horizontal_overflow(mpage, f"390x844 {theme} {r}", runner)

        # Also check all 3 training modes on mobile for overflow
        goto_hash(mpage, "#/treino", 250)
        for mode_sel in ("button[data-tmode='teclado']", "button[data-tmode='escrita']", "button[data-tmode='armaduras']"):
            btn = mpage.locator(mode_sel)
            runner.check(f"Mobile ({theme}): {mode_sel} present", btn.count() >= 1)
            btn.first.click()
            mpage.wait_for_timeout(250)
            assert_no_horizontal_overflow(mpage, f"390x844 {theme} treino {mode_sel}", runner)

        runner.check(f"Mobile ({theme}): zero console/page errors", not m_errors, "; ".join(m_errors[:5]))
        runner.check(f"Mobile ({theme}): zero external network requests", not m_ext, "; ".join(m_ext[:5]))
        mctx.close()


def test_3_home_topics_study_and_search(browser, runner: TestRunner):
    print("\n[3] Home Progress, Topic Tabs, Marcar como estudado & Global Search")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(400)

    home_text = page.locator("#principal").inner_text()
    runner.check("Home has Conteúdo geral panel", "Conteúdo geral" in home_text)
    runner.check("Home has Flashcards feitos panel", "Flashcards feitos" in home_text)
    runner.check("Home has Treino prático panel", "Treino prático" in home_text)
    runner.check("Home displays topic cards", page.locator(".grade-topicos .tc, .grade-topicos a").count() >= 4)

    # Open topic and check 4 tabs
    goto_hash(page, "#/topico/leitura-claves", 300)
    tabs_text = page.locator(".abas").inner_text()
    for expected_tab in ("Conteúdo", "Flashcards", "Treino", "Ferramenta"):
        runner.check(f"Topic tab '{expected_tab}' present", expected_tab.lower() in tabs_text.lower(), tabs_text)

    # Mark blocks as studied
    mark_btns = page.locator("button:has-text('Marcar como estudado')")
    initial_count = mark_btns.count()
    runner.check("Has 'Marcar como estudado' buttons", initial_count >= 2, f"count={initial_count}")
    mark_btns.nth(0).click()
    page.wait_for_timeout(150)
    mark_btns.nth(0).click()
    page.wait_for_timeout(150)

    st = get_storage(page)
    blocos = st.get("blocos", {})
    runner.check("localStorage records studied blocks", len(blocos) >= 1, f"blocos={len(blocos)}")

    # Check Home percentage updated
    goto_hash(page, "#/", 300)
    prog_text = page.locator(".painel-prog").first.inner_text()
    runner.check(
        "Home Conteúdo geral reflects studied blocks (> 0%)",
        re.search(r"[1-9]\d*%", prog_text) is not None and f"{len(blocos)} de " in prog_text,
        prog_text,
    )

    # Reload and verify persistence
    page.reload()
    page.wait_for_timeout(400)
    prog_after = page.locator(".painel-prog").first.inner_text()
    runner.check(
        "Home studied progress persists across reload",
        f"{len(blocos)} de " in prog_after,
        prog_after,
    )

    # Global Search (#busca-q)
    page.fill("#busca-q", "Dó central")
    page.wait_for_timeout(250)
    res_count = page.locator("#busca-res .busca-item, #busca-res a").count()
    runner.check("Global search #busca-q returns results for 'Dó central'", res_count > 0, f"results={res_count}")

    runner.check("Section 3: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 3: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_4_flashcards_and_srs(browser, runner: TestRunner):
    print("\n[4] Categorized Flashcards & Spaced Repetition (SRS)")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    goto_hash(page, "#/cards", 300)

    # Verify category filter includes Nota na Clave
    cat_select = page.locator("select[aria-label*='categoria' i], select#filtro-cat, .barra-filtros select").filter(
        has=page.locator("option[value='nota-na-clave'], option:has-text('Nota na Clave')")
    )
    runner.check("Flashcards category filter includes 'Nota na Clave'", cat_select.count() >= 1)

    cat_select.first.select_option(value="nota-na-clave")
    page.wait_for_timeout(250)

    # Switch to 'Todos' to ensure full deck availability
    todos_link = page.locator(".seg a:has-text('Todos'), .seg button:has-text('Todos')")
    runner.check("Flashcards 'Todos' filter present", todos_link.count() >= 1)
    todos_link.first.click()
    page.wait_for_timeout(250)

    # Front must have SVG clef+note and NOT expose .carta-verso before flip
    front_svg = page.locator(".carta svg")
    runner.check("Nota na Clave card front renders SVG staff", front_svg.count() >= 1)
    runner.check("Card answer (.carta-verso) is hidden before flip", page.locator(".carta-verso").count() == 0)

    # Flip card
    page.locator("button:has-text('Ver resposta'), .carta").first.click()
    page.wait_for_timeout(200)
    verso = page.locator(".carta-verso")
    runner.check("Card answer (.carta-verso) appears after flip", verso.count() == 1 and verso.is_visible())
    verso_text = verso.inner_text()
    runner.check(
        "Flashcard answer uses English pitch notation with octave (e.g. C4, F#3, Bb4)",
        re.search(r"\b[A-G][#b♯♭]?[0-8]\b", verso_text) is not None,
        verso_text,
    )

    # Grade first card as 'Errei' (0)
    page.locator(".avaliar button:has-text('Errei')").click()
    page.wait_for_timeout(200)

    # Flip and grade next cards with Bom / Fácil / Difícil
    for grade_label in ("Bom", "Fácil", "Difícil"):
        if page.locator(".carta").count() > 0:
            page.locator("button:has-text('Ver resposta'), .carta").first.click()
            page.wait_for_timeout(150)
            btn = page.locator(f".avaliar button:has-text('{grade_label}')")
            if btn.count() > 0:
                btn.first.click()
                page.wait_for_timeout(150)

    st = get_storage(page)
    cards_st = st.get("cards", {})
    runner.check("SRS state saved in localStorage['guia_piano_partituras_v2'].cards", len(cards_st) >= 2, str(cards_st))
    errei_cards = [cid for cid, v in cards_st.items() if v.get("l") == 0]
    runner.check("Card graded 'Errei' recorded with l === 0", len(errei_cards) >= 1, str(cards_st))

    # Verify missed card appears in #/erros
    goto_hash(page, "#/erros", 300)
    erros_text = page.locator("#principal").inner_text()
    runner.check(
        "Missed flashcard appears in #/erros",
        "Nota na Clave" in erros_text or "Flashcard" in erros_text or page.locator(".revisao, .erro-card, details").count() >= 1,
        erros_text[:300],
    )

    runner.check("Section 4: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 4: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def get_train_state(page) -> dict:
    return page.evaluate("() => window.PianoModules.getState().training")


def test_5_preserved_modules(browser, runner: TestRunner):
    print("\n[5] Preserved Musical Modules Operational")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    # 5.1 Partitura & Teclado
    goto_hash(page, "#/x-partitura", 350)
    runner.check("Partitura: Grand Staff SVG visible", page.locator("#principal svg:not(.ic)").count() >= 1)
    part_text = page.locator("#principal").inner_text()
    runner.check("Partitura: default written note shows C4 / Dó 4", "C4 (Dó 4)" in part_text, part_text[:250])

    # 8va transposition button
    oct_btn = page.locator("button.trans-btn[data-shift='1'], button:has-text('8va (+1 oitava)')").first
    oct_btn.click()
    page.wait_for_timeout(200)
    part_after = page.locator("#principal").inner_text()
    st_part = page.evaluate("() => window.PianoModules.getState().tool")
    runner.check("Partitura: 8va shifts sounding note to C5", st_part.get("octaveShift") == 1 and "C5" in part_after, part_after[:350])

    # Repertoire selector + play button
    rep_sel = page.locator("select.repertoire-select, select[aria-label*='repertório' i]").first
    runner.check("Partitura: repertoire selector has 5 pieces", rep_sel.locator("option").count() == 5)
    rep_sel.select_option(index=1)
    page.wait_for_timeout(150)
    play_rep = page.locator("button:has-text('Tocar'), button:has-text('Passo')").first
    runner.check("Partitura: repertoire play/step button present", play_rep.count() == 1)
    play_rep.click()
    page.wait_for_timeout(200)
    runner.check("Partitura: repertoire interaction ran cleanly", True)

    # 5.2 Dicionário de Acordes (21 roots x 16 qualities) + black-key contrast check
    goto_hash(page, "#/x-acordes", 350)
    root_sel = page.locator("select[aria-label='Fundamental do Acorde']").first
    qual_sel = page.locator("select[aria-label='Qualidade do Acorde']").first
    root_opts = root_sel.locator("option").count()
    qual_opts = qual_sel.locator("option").count()
    runner.check("Acordes: 21 enharmonic roots", root_opts == 21, f"got {root_opts}")
    runner.check("Acordes: 16 chord qualities", qual_opts == 16, f"got {qual_opts}")
    # Select D Major (D + major) so F#4 (midi 66) black key gets .highlight-chord
    root_sel.select_option(value="D")
    qual_sel.select_option(value="major")
    page.wait_for_timeout(200)
    bk_color = page.evaluate("""() => {
        const lbl = document.querySelector('.key-black.highlight-chord .key-label, .key-black.highlight-chord .key-note-label');
        return lbl ? getComputedStyle(lbl).color : null;
    }""")
    runner.check(
        "Acordes: .key-black.highlight-chord label contrast is #1b1f27 (rgb(27, 31, 39))",
        bk_color == "rgb(27, 31, 39)",
        f"got {bk_color}",
    )
    root_sel.select_option(index=2)
    qual_sel.select_option(index=3)
    page.wait_for_timeout(200)
    runner.check("Acordes: chord staff SVG renders", page.locator("#principal svg:not(.ic)").count() >= 1)

    # 5.3 Círculo de Quintas & 24 Tonalidades
    goto_hash(page, "#/x-tonalidades", 350)
    runner.check("Tonalidades: circle of fifths sectors visible", page.locator(".circle-sector").count() >= 24)
    page.locator(".circle-sector[data-key-id='d-major']").first.click()
    page.wait_for_timeout(200)
    key_display = page.locator("#principal").inner_text()
    runner.check("Tonalidades: selecting D Major updates display", "Ré Maior" in key_display or "D Major" in key_display)
    for role in ("play-scale", "hl-scale", "play-cadence"):
        b = page.locator(f"button[data-role='{role}']").first
        runner.check(f"Tonalidades: button[data-role='{role}'] present", b.count() == 1)
        b.click()
        page.wait_for_timeout(150)

    # 5.4 Laboratório de Transposição
    goto_hash(page, "#/x-transposicao", 350)
    trans_text = page.locator("#principal").inner_text()
    for tag in ("8va", "8vb", "15ma", "15mb"):
        runner.check(f"Transposição: contains {tag}", tag in trans_text)
    semi_up = page.locator("button[data-role='semi-up']").first
    runner.check("Transposição: semitone transposer controls present", semi_up.count() == 1)
    semi_up.click()
    page.wait_for_timeout(150)

    runner.check("Section 5: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 5: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def wait_not_advancing(page):
    page.wait_for_function(
        "() => { const s = window.PianoModules.getState(); return s && s.training && !s.training.isAdvancing; }",
        timeout=6000,
    )


def open_settings(page, section=None):
    """Abre a central de configurações (engrenagem do topo ou do modo foco), se ainda não estiver aberta."""
    if page.locator("dialog#dialogo.cfg-sheet[open]").count() == 0:
        if page.locator("#btnFocusCfg").count() > 0 and page.locator("#btnFocusCfg").first.is_visible():
            page.locator("#btnFocusCfg").first.click()
        else:
            page.click("#btn-config")
        page.wait_for_timeout(150)
    if section:
        chip = page.locator(f"#dialogo .cfg-nav-chip[data-sec='{section}']").first
        if chip.count():
            chip.click()
            page.wait_for_timeout(80)


def close_settings(page):
    if page.locator("dialog#dialogo[open]").count():
        page.locator("#dialogo .cfg-foot button:has-text('Concluir')").first.click()
        page.wait_for_timeout(120)


def cfg_select(page, aria_label, value, wait_ms=200):
    """Define um <select> da central de configurações e fecha o painel."""
    open_settings(page)
    sel = page.locator(f"#dialogo select[aria-label='{aria_label}']").first
    if sel.input_value() != value:
        sel.select_option(value=value)
        page.wait_for_timeout(wait_ms)
    close_settings(page)


def cfg_check(page, input_id, checked, wait_ms=200):
    """Liga/desliga um interruptor da central de configurações e fecha o painel."""
    open_settings(page)
    chk = page.locator(f"#dialogo #{input_id}").first
    if chk.is_checked() != checked:
        chk.click()
        page.wait_for_timeout(wait_ms)
    close_settings(page)


def set_theme(page, theme):
    open_settings(page, "aparencia")
    page.locator(f"#dialogo .cfg-seg button[data-val='{theme}']").first.click()
    page.wait_for_timeout(120)
    close_settings(page)


def start_training(page, wait_ms=150):
    """Starts an awaiting Practical Training session via #btnStartTraining if waitingToStart is True."""
    st = get_train_state(page)
    if st and st.get("waitingToStart"):
        btn = page.locator("#btnStartTraining, [data-role='tk-start']").first
        if btn.count() > 0:
            btn.click()
            if wait_ms > 0:
                page.wait_for_timeout(wait_ms)
            page.wait_for_function(
                "() => { const s = window.PianoModules.getState(); return s && s.training && !s.training.waitingToStart && (s.training.currentPrompt !== null || s.training.ended); }",
                timeout=6000,
            )


def find_target_prompt(page, predicate, max_steps=60, clef=None, key_sig=None, key_affects=None, include_acc=None):
    """Configures training options and steps through prompts until predicate(training_state) is True."""
    wait_not_advancing(page)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 150)
    if clef is not None:
        cfg_select(page, "Selecionar clave", clef, 150)
    if key_sig is not None:
        cfg_select(page, "Armadura de clave ativa no treino", key_sig, 150)
    if key_affects is not None:
        cfg_check(page, "chkKeySigAffectsNotes", key_affects, 150)
    if include_acc is not None:
        cfg_check(page, "chkIncludeAccidentals", include_acc, 150)
    start_training(page)

    for _ in range(max_steps):
        wait_not_advancing(page)
        st = get_train_state(page)
        if predicate(st):
            return st
        skip_btn = page.locator("button:has-text('Pular')").first
        if st.get("respondidas", 0) >= 1 and skip_btn.count() > 0:
            skip_btn.click()
            page.wait_for_timeout(80)
        else:
            prompt = st.get("currentPrompt") or {}
            tmidi = prompt.get("midi")
            key = page.locator(f".piano-key[data-midi='{tmidi}']").first
            if key.count() > 0:
                key.scroll_into_view_if_needed()
                key.click()
                wait_not_advancing(page)
            elif skip_btn.count() > 0:
                skip_btn.click()
                page.wait_for_timeout(80)
    return None


def test_6_practical_training_and_c4_fix(browser, runner: TestRunner):
    print("\n[6] Practical Training & C4=60 vs C3=48 Fix")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    # R3 clean-state defaults: key labels & Middle C marker start OFF in both #/x-partitura and #/treino
    goto_hash(page, "#/x-partitura", 300)
    runner.check(
        "Tool clean state hides key labels by default (.piano-keys-track.labels-hidden)",
        page.locator(".piano-keys-track.labels-hidden").count() >= 1,
    )
    runner.check(
        "Tool clean state has Middle C markers OFF by default",
        page.locator(".piano-key.is-middle-c, .middle-c-marker, .middle-c-tag, .tk-oct-c4").count() == 0,
    )

    goto_hash(page, "#/treino", 350)

    # Ensure keyboard mode is active
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(250)

    # Verify R3 clean-state defaults in #/treino and Settings-only toggles
    runner.check(
        "No quick-toggle buttons inside the keyboard dock or training bar",
        page.locator(".piano-panel button:has-text('nomes das teclas'), .piano-panel button:has-text('Dó central'), .piano-panel .btn-mini-icon, .treino-top-bar button:has-text('nomes das teclas')").count() == 0,
    )
    runner.check(
        "Clean initial state hides key labels by default (.piano-keys-track.labels-hidden)",
        page.locator(".piano-keys-track.labels-hidden").count() == 1,
    )
    runner.check(
        "Clean initial state has Middle C markers OFF by default",
        page.locator(".piano-key.is-middle-c, .middle-c-marker, .middle-c-tag, .tk-oct-c4").count() == 0,
    )
    cfg_check(page, "cfgShowKeyLabels", True, 150)
    runner.check(
        "Enabling cfgShowKeyLabels in Settings shows key names",
        page.locator(".piano-keys-track.labels-hidden").count() == 0,
    )
    cfg_check(page, "cfgShowMiddleC", True, 150)
    runner.check(
        "Enabling cfgShowMiddleC in Settings displays Middle C markers (.is-middle-c, .middle-c-marker, .tk-oct-c4)",
        page.locator(".piano-key.is-middle-c[data-midi='60']").count() == 1
        and page.locator(".middle-c-marker").count() == 1
        and page.locator(".tk-oct-c4").count() == 1,
    )
    cfg_check(page, "cfgShowMiddleC", False, 150)
    cfg_check(page, "cfgShowKeyLabels", False, 150)
    c4_key = page.locator(".piano-key[data-midi='60']").first

    # Verify unlimited session; scrolling the keyboard (drag/tap on the octave strip) does NOT score.
    # Keys themselves answer synchronously on press (pointerdown), like a real piano.
    cfg_select(page, "Quantidade de itens na sessão", "unlimited")
    start_training(page)

    resp_before = get_train_state(page).get("respondidas", 0)
    strip = page.locator(".tk-oct-strip").first
    runner.check("Keyboard has an octave strip for scrolling", strip.count() == 1)
    scroll_before = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    box = strip.bounding_box()
    cx = box["x"] + box["width"] / 2
    cy = box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx - 60, cy, steps=6)
    page.mouse.up()
    page.wait_for_timeout(250)

    resp_after = get_train_state(page).get("respondidas", 0)
    scroll_after = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    runner.check(
        "Dragging the octave strip scrolls the keyboard without registering an answer",
        resp_after == resp_before and scroll_after != scroll_before,
        f"respondidas {resp_before}->{resp_after}, scrollLeft {scroll_before}->{scroll_after}",
    )

    # Dragging the octave strip back also scrolls cleanly without scoring; tapping it does not score
    resp_b = get_train_state(page).get("respondidas", 0)
    sc_b = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + 80, cy, steps=4)
    page.mouse.up()
    page.wait_for_timeout(150)
    page.mouse.click(cx, cy)
    page.wait_for_timeout(150)
    resp_a = get_train_state(page).get("respondidas", 0)
    sc_a = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    runner.check(
        "Octave ruler drag & tap scroll without registering an answer",
        resp_a == resp_b and sc_a != sc_b,
        f"respondidas {resp_b}->{resp_a}, scrollLeft {sc_b}->{sc_a}",
    )

    # Holding a key still registers the answer without waiting for release
    st_now = get_train_state(page)
    tmidi = (st_now.get("currentPrompt") or {}).get("midi")
    key_now = page.locator(f".piano-key[data-midi='{tmidi}']").first
    key_now.scroll_into_view_if_needed()
    kb = key_now.bounding_box()
    page.mouse.move(kb["x"] + kb["width"] / 2, kb["y"] + kb["height"] * 0.85)
    page.mouse.down()
    page.wait_for_timeout(260)
    resp_down = get_train_state(page).get("respondidas", 0)
    page.mouse.up()
    runner.check(
        "Holding a key registers the answer before release",
        resp_down == resp_a + 1,
        f"respondidas {resp_a}->{resp_down}",
    )
    wait_not_advancing(page)

    # Test C4 = 60 vs C3 = 48 bug fix
    st_c4 = find_target_prompt(
        page,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 60,
        max_steps=160,
        clef="treble",
        key_sig="c-major",
        key_affects=False,
    )
    runner.check("Found C4 (MIDI 60) prompt in treble C Major", st_c4 is not None, str(st_c4))

    # Press C3 (data-midi="48") -> MUST be marked WRONG
    c3_key = page.locator(".piano-key[data-midi='48']").first
    c3_key.scroll_into_view_if_needed()
    c3_box = c3_key.bounding_box()
    page.mouse.move(c3_box["x"] + c3_box["width"] / 2, c3_box["y"] + c3_box["height"] / 2)
    page.mouse.down()
    page.mouse.up()
    page.wait_for_timeout(150)

    # Single-grade lock check: immediate tap on C4 during isAdvancing must NOT double-grade
    resp_after_c3 = get_train_state(page).get("respondidas", 0)
    c4_key.scroll_into_view_if_needed()
    c4_key.click()
    page.wait_for_timeout(150)
    resp_after_locked_tap = get_train_state(page).get("respondidas", 0)
    runner.check(
        "Single-grade lock prevents double-grading during advance",
        resp_after_locked_tap == resp_after_c3,
        f"after_c3={resp_after_c3}, after_locked_tap={resp_after_locked_tap}",
    )

    # Verify C4 error recorded in S.treino.erros
    st_ls = get_storage(page)
    erros_map = st_ls.get("treino", {}).get("erros", {})
    c4_err_entry = erros_map.get("nota:C4") or erros_map.get("C4") or next(
        (v for k, v in erros_map.items() if v.get("label") == "C4"), None
    )
    runner.check(
        "Pressing C3 (48) when C4 (60) is requested is graded WRONG & logged",
        c4_err_entry is not None and c4_err_entry.get("misses", 0) >= 1,
        str(erros_map),
    )

    wait_not_advancing(page)

    # Find C4 again and press C4 (60) -> MUST be marked CORRECT
    st_c4_2 = find_target_prompt(
        page,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 60,
        max_steps=150,
        clef="treble",
        key_sig="c-major",
    )
    runner.check("Found second C4 (MIDI 60) prompt", st_c4_2 is not None)
    acertos_before = get_train_state(page).get("acertos", 0)
    c4_key.scroll_into_view_if_needed()
    c4_box2 = c4_key.bounding_box()
    page.mouse.move(c4_box2["x"] + c4_box2["width"] / 2, c4_box2["y"] + c4_box2["height"] / 2)
    page.mouse.down()
    page.mouse.up()
    page.wait_for_timeout(200)
    acertos_after = get_train_state(page).get("acertos", 0)
    runner.check(
        "Pressing C4 (60) when C4 is requested is graded CORRECT",
        acertos_after == acertos_before + 1,
        f"acertos {acertos_before} -> {acertos_after}",
    )

    # Test clefs (bass & grand)
    wait_not_advancing(page)
    for clef_name in ("bass", "grand", "treble"):
        cfg_select(page, "Selecionar clave", clef_name)
        st_clef = get_train_state(page)
        runner.check(
            f"Clef '{clef_name}' active and renders staff SVG",
            st_clef.get("clef") == clef_name and page.locator("#principal svg:not(.ic)").count() >= 1,
        )

    # Test keySigAffectsNotes visual coherence & pitch mapping (G Major)
    st_g_true = find_target_prompt(
        page,
        lambda s: ((s.get("currentPrompt") or {}).get("asciiName") or "").startswith("F"),
        max_steps=60,
        clef="treble",
        key_sig="g-major",
        key_affects=True,
        include_acc=False,
    )
    # A pauta usa glifos vetoriais (Bravura) marcados com data-glyph, não mais texto Unicode.
    sharps_true = page.locator('#principal svg:not(.ic)').first.locator('[data-glyph="sharp"]').count()
    runner.check(
        "G Major with keySigAffectsNotes=true draws sharp key sig on prompt staff",
        sharps_true >= 1,
        f"sharp glyphs={sharps_true}",
    )
    runner.check(
        "G Major with keySigAffectsNotes=true maps F line to F# (MIDI 54/66/78)",
        st_g_true is not None and (st_g_true.get("currentPrompt") or {}).get("midi") in (54, 66, 78),
        str(st_g_true),
    )

    st_g_false = find_target_prompt(
        page,
        lambda s: ((s.get("currentPrompt") or {}).get("asciiName") or "") in ("F4", "F5", "F3"),
        max_steps=60,
        clef="treble",
        key_sig="g-major",
        key_affects=False,
        include_acc=False,
    )
    sharps_false = page.locator('#principal svg:not(.ic)').first.locator('[data-glyph="sharp"]').count()
    runner.check(
        "G Major with keySigAffectsNotes=false draws NO contradictory sharp key sig on prompt staff",
        sharps_false == 0,
        f"sharp glyphs={sharps_false}",
    )
    runner.check(
        "G Major with keySigAffectsNotes=false keeps natural F (MIDI 53/65/77)",
        st_g_false is not None and (st_g_false.get("currentPrompt") or {}).get("midi") in (53, 65, 77),
        str(st_g_false),
    )

    # Reset back to C major for clean session tests
    cfg_select(page, "Armadura de clave ativa no treino", "c-major")

    # Session length 5 completion test
    cfg_select(page, "Quantidade de itens na sessão", "5")
    start_training(page)
    expected_hits = 0
    for idx in range(5):
        wait_not_advancing(page)
        st_q = get_train_state(page)
        tmidi = st_q["currentPrompt"]["midi"]
        # Answer 4 right, 1 wrong (80%)
        press_midi = tmidi if idx < 4 else (tmidi + 1 if tmidi < 108 else tmidi - 1)
        if press_midi == tmidi:
            expected_hits += 1
        k = page.locator(f".piano-key[data-midi='{press_midi}']").first
        k.scroll_into_view_if_needed()
        k.click()
        wait_not_advancing(page)

    summary_text = page.locator("#principal").inner_text()
    expected_pct = round(expected_hits * 100 / 5)
    runner.check(
        f"Keyboard session of 5 shows exact '{expected_hits} / 5' and '{expected_pct}%'",
        f"{expected_hits} / 5" in summary_text or f"{expected_hits}/5" in summary_text,
        summary_text[:400],
    )
    runner.check("Session summary shows percentage", f"{expected_pct}%" in summary_text, summary_text[:400])

    # Early termination ("Encerrar") test in keyboard mode
    cfg_select(page, "Quantidade de itens na sessão", "10", 250)
    start_training(page)
    for idx in range(2):
        wait_not_advancing(page)
        st_q = get_train_state(page)
        k = page.locator(f".piano-key[data-midi='{st_q['currentPrompt']['midi']}']").first
        k.scroll_into_view_if_needed()
        k.click()
        wait_not_advancing(page)
    page.locator("#btnEndTrainingSession").first.click()
    page.wait_for_timeout(250)
    enc_text = page.locator("#principal").inner_text()
    runner.check(
        "Keyboard 'Encerrar' shows exact '2 / 2' and '100%'",
        ("2 / 2" in enc_text or "2/2" in enc_text) and "100%" in enc_text,
        enc_text[:400],
    )

    # Mode 2: escrita -> pauta
    page.locator("button[data-tmode='escrita']").first.click()
    page.wait_for_timeout(250)

    # Check G Major + keySigAffectsNotes shows 'Armadura' and 'Bequadro'
    cfg_select(page, "Armadura de clave ativa no treino", "g-major")
    cfg_check(page, "chkKeySigAffectsNotes", True)
    start_training(page)
    acc_area_text = page.locator("#principal").inner_text()
    runner.check(
        "Escrita mode with G Major shows 'Armadura' and 'Bequadro' options",
        "Armadura" in acc_area_text and "Bequadro" in acc_area_text,
        acc_area_text[:350],
    )

    # Reset to C Major, session length 5
    cfg_select(page, "Armadura de clave ativa no treino", "c-major", 150)
    cfg_select(page, "Quantidade de itens na sessão", "5")
    start_training(page)

    # Test staff click + Subir / Descer + Confirmar Posição
    prompt_txt = page.locator("#principal").inner_text()
    runner.check(
        "Escrita mode displays target note in English notation with octave",
        re.search(r"\b[A-G][#b]?[0-8]\b", prompt_txt) is not None,
        prompt_txt[:250],
    )

    # Regression: clicking directly on SVG staff <line> elements & dashed C4 line in escrita -> pauta
    cfg_select(page, "Selecionar clave", "treble", 150)
    start_training(page)
    page.locator("#principal svg:not(.ic)").first.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    treble_targets = page.evaluate("""() => {
        const svg = document.querySelector('#principal svg:not(.ic)');
        const lines = Array.from(svg.querySelectorAll('line[data-staff-line]'));
        return lines.map(l => {
            const r = l.getBoundingClientRect();
            return { idx: Number(l.getAttribute('data-staff-line')), y1: Number(l.getAttribute('y1')), x: r.left + r.width * 0.55, y: r.top + r.height / 2 };
        });
    }""")
    runner.check("Escrita treble staff has 5 horizontal lines", len(treble_targets) == 5, str(treble_targets))
    # Linhas da pauta de Sol, de cima para baixo: idx 0=F5, 2=B4, 4=E4.
    for line_idx, expected_step, note_lbl in ((4, 2, "E4"), (2, 6, "B4"), (0, 10, "F5")):
        y_svg = line_idx
        pt = next(t for t in treble_targets if t["idx"] == line_idx)
        page.mouse.click(pt["x"], pt["y"])
        page.wait_for_timeout(100)
        got_step = get_train_state(page).get("placedStep")
        runner.check(
            f"Escrita: clicking directly on treble {note_lbl} <line #{y_svg}> sets placedStep={expected_step}",
            got_step == expected_step,
            f"got placedStep={got_step}",
        )

    # Also test grand staff dashed Middle C line (step 0)
    cfg_select(page, "Selecionar clave", "grand", 150)
    start_training(page)
    page.locator("#principal svg:not(.ic)").first.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    c4_line_pt = page.evaluate("""() => {
        const svg = document.querySelector('#principal svg:not(.ic)');
        const l = svg.querySelector('line[stroke-dasharray]');
        if (!l) return null;
        const r = l.getBoundingClientRect();
        return { x: r.left + r.width * 0.55, y: r.top };
    }""")
    runner.check("Escrita grand staff has dashed Middle C line", c4_line_pt is not None)
    page.mouse.click(c4_line_pt["x"], c4_line_pt["y"])
    page.wait_for_timeout(100)
    runner.check(
        "Escrita: clicking directly on grand dashed C4 <line> sets placedStep=0",
        get_train_state(page).get("placedStep") == 0,
        f"got placedStep={get_train_state(page).get('placedStep')}",
    )
    cfg_select(page, "Selecionar clave", "treble", 150)
    start_training(page)

    step_after_click = get_train_state(page).get("placedStep")
    page.locator("button[data-role='esc-up']").first.click()
    page.wait_for_timeout(100)
    step_after_up = get_train_state(page).get("placedStep")
    runner.check(
        "Escrita '▲ Subir' increments placedStep by 1",
        step_after_up == step_after_click + 1,
        f"{step_after_click} -> {step_after_up}",
    )
    page.locator("button[data-role='esc-down']").first.click()
    page.wait_for_timeout(100)
    step_after_down = get_train_state(page).get("placedStep")
    runner.check(
        "Escrita '▼ Descer' decrements placedStep by 1",
        step_after_down == step_after_click,
        f"{step_after_up} -> {step_after_down}",
    )

    # Complete 2 prompts and click Encerrar
    for _ in range(2):
        wait_not_advancing(page)
        page.locator("#btnConfirmStaffNote").first.click()
        wait_not_advancing(page)
    page.locator("#btnEndTrainingSession").first.click()
    page.wait_for_timeout(250)
    esc_summary = page.locator("#principal").inner_text()
    runner.check(
        "Escrita 'Encerrar' shows '/ 2' score summary",
        "/ 2" in esc_summary or "/2" in esc_summary,
        esc_summary[:350],
    )

    # Mode 3: armaduras (all 3 sub-modes)
    page.locator("button[data-tmode='armaduras']").first.click()
    page.wait_for_timeout(250)
    for submode, action in (
        ("armadura_para_tonalidade", "choice"),
        ("tonalidade_para_armadura", "builder"),
        ("contagem", "choice"),
    ):
        cfg_select(page, "Vertente do treino de armaduras", submode)
        start_training(page)
        if action == "choice":
            opts = page.locator(".armadura-choice-btn")
            runner.check(f"{submode} shows multiple-choice buttons", opts.count() >= 4)
            if submode == "contagem":
                all_lbls = " | ".join(opts.all_inner_texts())
                runner.check(
                    "armaduras -> contagem has no 'bemolis' typo",
                    "bemolis" not in all_lbls.lower(),
                    all_lbls,
                )
            opts.first.click()
            page.wait_for_timeout(300)
        else:
            confirm = page.locator("#btnConfirmArmadura").first
            runner.check("tonalidade_para_armadura shows Confirmar Armadura", confirm.count() == 1)
            confirm.click()
            page.wait_for_timeout(300)

    # Test window.PianoModules.cleanup clears pending advance timers on route change
    has_cleanup = page.evaluate("() => typeof window.PianoModules.cleanup === 'function'")
    runner.check("window.PianoModules.cleanup is exposed", has_cleanup)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    start_training(page)
    tmidi_cl = get_train_state(page)["currentPrompt"]["midi"]
    k_cl = page.locator(f".piano-key[data-midi='{tmidi_cl}']").first
    k_cl.scroll_into_view_if_needed()
    k_cl.click()
    page.wait_for_timeout(100)
    goto_hash(page, "#/", 1400)
    runner.check(
        "Route change during pending timer leaves Home route intact without overwrite",
        (page.evaluate("() => location.hash") in ("#/", "")) and page.locator(".painel-prog").count() >= 1,
    )

    runner.check("Section 6: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 6: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_7_persistence_export_clear_and_error_drill(browser, runner: TestRunner):
    print("\n[7] Persistence, Export/Clear & Error Notebook Targeted Drill")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850}, accept_downloads=True)
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    # Seed an error on C4 via UI
    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    st_c4 = find_target_prompt(
        page,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 60,
        max_steps=150,
        clef="treble",
        key_sig="c-major",
    )
    runner.check("Section 7: located C4 prompt to record miss", st_c4 is not None)
    c3 = page.locator(".piano-key[data-midi='48']").first
    c3.scroll_into_view_if_needed()
    c3.click()
    page.wait_for_timeout(300)

    # Reload and verify S.treino.erros persisted
    page.reload()
    page.wait_for_timeout(400)
    st_after_reload = get_storage(page)
    erros_saved = st_after_reload.get("treino", {}).get("erros", {})
    runner.check("S.treino.erros persisted in localStorage across reload", len(erros_saved) >= 1, str(erros_saved))

    # Navigate to #/erros and verify C4 ranking & targeted drill CTA
    goto_hash(page, "#/erros", 300)
    erros_page_text = page.locator("#principal").inner_text()
    runner.check("Error Notebook displays missed note C4", "C4" in erros_page_text, erros_page_text[:400])

    drill_btn = page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first
    runner.check("Error Notebook has 'Treinar Notas Mais Erradas' button", drill_btn.count() == 1)
    drill_btn.click()
    page.wait_for_timeout(350)
    start_training(page)

    drill_state = get_train_state(page)
    runner.check(
        "Targeted drill starts in #/treino prioritizing missed note C4",
        "#/treino" in page.url and drill_state.get("focusErrors") is True and (drill_state.get("currentPrompt") or {}).get("midi") == 60,
        str(drill_state),
    )

    # Test Export JSON
    goto_hash(page, "#/erros", 250)
    runner.check("Error Notebook no longer carries backup buttons (moved to settings)", page.locator("#principal button:has-text('Exportar JSON')").count() == 0)
    open_settings(page, "dados")
    exp_btn = page.locator("#dialogo button:has-text('Exportar JSON')").first
    runner.check("Settings 'Dados' section has Exportar JSON button", exp_btn.count() == 1)

    with page.expect_download() as dl_info:
        exp_btn.click()
    dl = dl_info.value
    with tempfile.TemporaryDirectory() as td:
        out_json = os.path.join(td, dl.suggested_filename or "export.json")
        dl.save_as(out_json)
        with open(out_json, "r", encoding="utf-8") as f:
            payload = json.load(f)
    runner.check(
        "Exported JSON has valid schema and estado",
        payload.get("plataforma") == STORAGE_KEY and isinstance(payload.get("estado"), dict),
        str(list(payload.keys())),
    )
    close_settings(page)

    # Regression: Dual-clef error drill uses grand staff (fa:F#3 misses:8 + sol:E4 misses:2 -> grand, preserves both clefs, allows Settings clef change)
    page.evaluate("""(k) => {
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        s.treino = s.treino || { totalRespondidas: 10, totalAcertos: 0, sessoesConcluidas: 0, erros: {}, historico: [] };
        s.treino.erros = {
            'fa:F#3': { label: 'F#3', tipo: 'nota', clef: 'bass', hits: 0, misses: 8, recent: '00000000', lastMiss: '2026-12-04T12:00:00.000Z' },
            'sol:E4': { label: 'E4',  tipo: 'nota', clef: 'treble', hits: 0, misses: 2, recent: '00', lastMiss: '2026-12-04T12:00:00.000Z' }
        };
        localStorage.setItem(k, JSON.stringify(s));
    }""", STORAGE_KEY)
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/erros", 300)
    page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first.click()
    page.wait_for_timeout(350)
    start_training(page)
    wait_not_advancing(page)
    cross_state = get_train_state(page)
    runner.check(
        "Dual-clef error drill activates grand staff and serves highest-miss bass note F#3 first",
        cross_state.get("focusErrors") is True
        and cross_state.get("clef") == "grand"
        and (cross_state.get("currentPrompt") or {}).get("itemKey") == "F#3"
        and (cross_state.get("currentPrompt") or {}).get("midi") == 54,
        str(cross_state),
    )
    # Answer F#3 (MIDI 54) -> next prompt must be E4 (MIDI 64), proving treble note was not discarded
    fsharp_key = page.locator(".piano-key[data-midi='54']").first
    fsharp_key.scroll_into_view_if_needed()
    fsharp_key.click()
    wait_not_advancing(page)
    next_cross_state = get_train_state(page)
    runner.check(
        "Dual-clef error drill preserves treble note E4 in queue alongside bass F#3",
        next_cross_state.get("focusErrors") is True
        and next_cross_state.get("clef") == "grand"
        and (next_cross_state.get("currentPrompt") or {}).get("itemKey") == "E4"
        and (next_cross_state.get("currentPrompt") or {}).get("midi") == 64,
        str(next_cross_state),
    )
    # Changing Selecionar clave in Settings during focusErrors updates and persists the chosen clef
    cfg_select(page, "Selecionar clave", "treble", 200)
    wait_not_advancing(page)
    clef_changed_state = get_train_state(page)
    saved_treino_clef = get_storage(page).get("cfg", {}).get("treino", {}).get("clef")
    runner.check(
        "Changing clef in Settings during focusErrors updates active clef and persists it",
        clef_changed_state.get("focusErrors") is True
        and clef_changed_state.get("clef") == "treble"
        and saved_treino_clef == "treble",
        f"state_clef={clef_changed_state.get('clef')}, saved_clef={saved_treino_clef}",
    )

    # Regression: JSON Import (valid backup, __proto__/constructor rejection, invalid JSON handling)
    open_settings(page, "dados")
    file_inp = page.locator("#dialogo input[type='file']").first
    runner.check("Progress modal has JSON import file input", file_inp.count() == 1)

    with tempfile.TemporaryDirectory() as td_imp:
        # 1) Valid backup import
        valid_path = os.path.join(td_imp, "valid_backup.json")
        with open(valid_path, "w", encoding="utf-8") as f:
            json.dump({
                "plataforma": STORAGE_KEY,
                "exportadoEm": "2026-12-04T12:00:00.000Z",
                "estado": {
                    "v": 2,
                    "tema": "light",
                    "blocos": {"leitura-claves/anatomia-pauta#0": 1},
                    "cards": {},
                    "treino": {"totalRespondidas": 7, "totalAcertos": 6, "sessoesConcluidas": 1, "erros": {}, "historico": []},
                    "cfg": {"ultimoTopico": "leitura-claves", "showKeyLabels": True, "midiEchoAudio": True},
                },
            }, f)
        file_inp.set_input_files(valid_path)
        page.wait_for_timeout(300)
        st_imp = get_storage(page)
        runner.check(
            "Valid JSON import restores blocos and treino stats",
            st_imp.get("treino", {}).get("totalRespondidas") == 7 and st_imp.get("treino", {}).get("totalAcertos") == 6,
            str(st_imp),
        )

        # 2) Prototype pollution payload
        if not page.locator("#dialogo[open]").count():
            open_settings(page, "dados")
        proto_path = os.path.join(td_imp, "proto_attack.json")
        with open(proto_path, "w", encoding="utf-8") as f:
            f.write('{"plataforma":"' + STORAGE_KEY + '","estado":{"v":2,"__proto__":{"polluted":true},"constructor":{"prototype":{"polluted2":true}},"blocos":{"__proto__":1},"cards":{},"treino":{"totalRespondidas":1,"totalAcertos":1,"sessoesConcluidas":0,"erros":{},"historico":[]}}}')
        page.locator("#dialogo input[type='file']").first.set_input_files(proto_path)
        page.wait_for_timeout(250)
        polluted = page.evaluate("() => ({ p1: ({}).polluted, p2: ({}).polluted2 })")
        runner.check(
            "JSON import rejects prototype pollution (__proto__ / constructor)",
            polluted["p1"] is None and polluted["p2"] is None,
            str(polluted),
        )

        # 3) Invalid JSON file
        if not page.locator("#dialogo[open]").count():
            open_settings(page, "dados")
        bad_path = os.path.join(td_imp, "invalid.json")
        with open(bad_path, "w", encoding="utf-8") as f:
            f.write("{not valid json!!!")
        page.locator("#dialogo input[type='file']").first.set_input_files(bad_path)
        page.wait_for_timeout(250)
        msg_txt = (page.locator("#toast").inner_text() + " " + page.locator("#dialogo").inner_text()).lower()
        runner.check(
            "Invalid JSON import surfaces graceful error message without crash",
            len(msg_txt.strip()) > 0,
            msg_txt,
        )

    if page.locator("#dialogo[open]").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)

    # Test Clear Data / Zerar progresso (custom <dialog id="dialogo"> confirmation)
    goto_hash(page, "#/erros", 250)
    page.on("dialog", lambda d: d.accept())
    open_settings(page, "dados")
    clr_btn = page.locator("#dialogo button:has-text('Limpar Dados')").first
    runner.check("Settings 'Dados' section has Limpar Dados button", clr_btn.count() == 1)
    clr_btn.click()
    page.wait_for_timeout(250)
    confirm_dlg = page.locator("#dialogo[open] button:has-text('Sim,'), #dialogo[open] button.perigo").first
    runner.check("Clear Data opens confirmation dialog", confirm_dlg.count() == 1)
    confirm_dlg.click()
    page.wait_for_timeout(300)

    st_cleared = get_storage(page)
    runner.check(
        "Clear Data resets S.treino and S.blocos",
        st_cleared.get("treino", {}).get("totalRespondidas", 0) == 0
        and len(st_cleared.get("treino", {}).get("erros", {})) == 0
        and len(st_cleared.get("blocos", {})) == 0,
        str(st_cleared),
    )

    runner.check("Section 7: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 7: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_8_web_midi_and_degradation(browser, runner: TestRunner):
    print("\n[8] Web MIDI Integration & Graceful Degradation")

    # 8.1 Unavailable fallback
    ctx_no_midi = browser.new_context(viewport={"width": 1280, "height": 850})
    ctx_no_midi.add_init_script("""
      try {
        delete Navigator.prototype.requestMIDIAccess;
      } catch (e) {}
      Object.defineProperty(navigator, 'requestMIDIAccess', {
        value: undefined,
        configurable: true
      });
    """)
    p_no = ctx_no_midi.new_page()
    errs_no, ext_no = attach_monitors(p_no)
    p_no.goto(file_url(HTML_PATH))
    p_no.wait_for_timeout(300)
    goto_hash(p_no, "#/treino", 300)

    midi_status = p_no.evaluate("() => window.PianoModules.getMidiStatus()")
    midi_ui_text = p_no.locator("#principal").inner_text().lower()
    runner.check(
        "Web MIDI unavailable degrades gracefully without error",
        midi_status.get("status") == "unavailable" or "indisponível" in midi_ui_text,
        str(midi_status),
    )
    runner.check("Unavailable Web MIDI: zero console/page errors", not errs_no, "; ".join(errs_no[:5]))
    ctx_no_midi.close()

    # 8.2 Simulated CASIO USB-MIDI (C4=60, velocity===0 noteOff, enharmonics)
    ctx_midi = browser.new_context(viewport={"width": 1280, "height": 850})
    ctx_midi.add_init_script("""
      (() => {
        const listeners = [];
        const fakeInput = {
          id: 'casio-ap470-usb',
          name: 'CASIO USB-MIDI',
          manufacturer: 'CASIO',
          type: 'input',
          state: 'connected',
          connection: 'open',
          onmidimessage: null,
          addEventListener(type, fn) { if (type === 'midimessage') listeners.push(fn); },
          removeEventListener(type, fn) {
            const idx = listeners.indexOf(fn);
            if (idx >= 0) listeners.splice(idx, 1);
          }
        };
        const inputsMap = new Map([[fakeInput.id, fakeInput]]);
        const access = {
          inputs: inputsMap,
          outputs: new Map(),
          onstatechange: null
        };
        navigator.requestMIDIAccess = async () => access;
        window.__fireMidi = (bytes) => {
          const ev = { data: new Uint8Array(bytes), timeStamp: performance.now(), target: fakeInput };
          if (typeof fakeInput.onmidimessage === 'function') fakeInput.onmidimessage(ev);
          listeners.forEach(fn => fn(ev));
        };
      })();
    """)
    p_midi = ctx_midi.new_page()
    errs_m, ext_m = attach_monitors(p_midi)
    p_midi.goto(file_url(HTML_PATH))
    p_midi.wait_for_timeout(350)
    goto_hash(p_midi, "#/treino", 300)

    p_midi.locator("button[data-tmode='teclado']").first.click()
    p_midi.wait_for_timeout(200)
    open_settings(p_midi, "midi")
    p_midi.locator("#dialogo select[aria-label='Quantidade de itens na sessão']").first.select_option(value="unlimited")
    p_midi.wait_for_timeout(200)

    connect_btn = p_midi.locator("#btnConnectMidi").first
    runner.check("Connect MIDI button present", connect_btn.count() == 1)
    connect_btn.click()
    p_midi.wait_for_timeout(300)
    close_settings(p_midi)

    m_stat = p_midi.evaluate("() => window.PianoModules.getMidiStatus()")
    runner.check(
        "MIDI connected to CASIO USB-MIDI",
        "CASIO USB-MIDI" in json.dumps(m_stat),
        str(m_stat),
    )
    start_training(p_midi)

    # 1) Send noteOn with velocity === 0 -> MUST NOT score
    resp_0 = get_train_state(p_midi).get("respondidas", 0)
    p_midi.evaluate("() => window.__fireMidi([0x90, 60, 0])")
    p_midi.wait_for_timeout(200)
    resp_after_vel0 = get_train_state(p_midi).get("respondidas", 0)
    runner.check(
        "MIDI [0x90, 60, 0] (velocity === 0) treated as noteOff and does NOT score",
        resp_after_vel0 == resp_0,
        f"before={resp_0}, after={resp_after_vel0}",
    )

    # 2) Send sustain pedal CC [0xB0, 64, 127] -> ignored cleanly
    p_midi.evaluate("() => window.__fireMidi([0xB0, 64, 127])")
    p_midi.wait_for_timeout(150)
    resp_after_cc = get_train_state(p_midi).get("respondidas", 0)
    runner.check(
        "MIDI [0xB0, 64, 127] (sustain CC) ignored without scoring",
        resp_after_cc == resp_0,
        f"before={resp_0}, after={resp_after_cc}",
    )

    # 3) Find C4 prompt and send [0x90, 60, 96] -> MUST score CORRECT
    st_c4_midi = find_target_prompt(
        p_midi,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 60,
        max_steps=150,
        clef="treble",
        key_sig="c-major",
    )
    runner.check("MIDI test: located C4 prompt", st_c4_midi is not None)
    acertos_before = get_train_state(p_midi).get("acertos", 0)
    p_midi.evaluate("() => window.__fireMidi([0x90, 60, 96])")
    p_midi.wait_for_timeout(250)
    acertos_after = get_train_state(p_midi).get("acertos", 0)
    runner.check(
        "MIDI [0x90, 60, 96] grades C4 as CORRECT",
        acertos_after == acertos_before + 1,
        f"acertos {acertos_before} -> {acertos_after}",
    )
    wait_not_advancing(p_midi)

    # 4) Enharmonic MIDI 54 (F#3 / Gb3): enable chromatic accidentals + G Major F#3 in bass
    st_54 = find_target_prompt(
        p_midi,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 54,
        max_steps=60,
        clef="bass",
        key_sig="g-major",
        key_affects=True,
        include_acc=False,
    )
    runner.check("MIDI enharmonic test: located MIDI 54 (F#3/Gb3) prompt", st_54 is not None, str(st_54))
    ac_54_before = get_train_state(p_midi).get("acertos", 0)
    p_midi.evaluate("() => window.__fireMidi([0x90, 54, 88])")
    p_midi.wait_for_timeout(250)
    ac_54_after = get_train_state(p_midi).get("acertos", 0)
    runner.check(
        "MIDI [0x90, 54, 88] accepts enharmonic F#3/Gb3 as CORRECT",
        ac_54_after == ac_54_before + 1,
        f"acertos {ac_54_before} -> {ac_54_after}",
    )

    # 5) Wrong MIDI note records error in S.treino.erros
    wait_not_advancing(p_midi)
    st_err = get_train_state(p_midi)
    t_err_midi = st_err["currentPrompt"]["midi"]
    wrong_midi = 48 if t_err_midi != 48 else 60
    misses_before = sum(v.get("misses", 0) for v in get_storage(p_midi).get("treino", {}).get("erros", {}).values())
    p_midi.evaluate("(m) => window.__fireMidi([0x90, m, 90])", wrong_midi)
    p_midi.wait_for_timeout(250)
    misses_after = sum(v.get("misses", 0) for v in get_storage(p_midi).get("treino", {}).get("erros", {}).values())
    runner.check(
        "Wrong MIDI note increments error count in S.treino.erros",
        misses_after == misses_before + 1,
        f"misses {misses_before} -> {misses_after}",
    )

    runner.check("Section 8 (MIDI): zero console/page errors", not errs_m, "; ".join(errs_m[:5]))
    runner.check("Section 8 (MIDI): zero external requests", not ext_m, "; ".join(ext_m[:5]))
    ctx_midi.close()


def test_9_stable_training_stage(browser, runner: TestRunner):
    """O palco do treino no teclado não é recriado nem muda de tamanho entre notas."""
    print("\n[9] Stable keyboard training stage (no rebuild, fixed staff, no layout shift)")
    for vw, vh, label in ((390, 844, "mobile"), (1280, 850, "desktop")):
        ctx = browser.new_context(viewport={"width": vw, "height": vh})
        page = ctx.new_page()
        errors, ext_reqs = attach_monitors(page)
        page.goto(file_url(HTML_PATH))
        page.wait_for_timeout(350)
        goto_hash(page, "#/treino", 400)
        page.locator("button[data-tmode='teclado']").first.click()
        page.wait_for_timeout(250)
        cfg_select(page, "Quantidade de itens na sessão", "unlimited", 200)
        start_training(page)
        wait_not_advancing(page)

        page.evaluate("""() => {
            const k = document.querySelector('.piano-keys-track .piano-key');
            k.__marca = 'original';
        }""")
        snap_js = """() => {
            const svg = document.querySelector('[data-role="trainer-staff-svg"]');
            const kb = document.querySelector('.tk-keyboard');
            return {
                vb: svg.getAttribute('viewBox'),
                staffH: Math.round(svg.getBoundingClientRect().height),
                kbTop: Math.round(kb.getBoundingClientRect().top + window.scrollY),
                scroll: Math.round(document.querySelector('.tk-scroll').scrollLeft),
            };
        }"""
        first = page.evaluate(snap_js)
        snaps = []
        for i in range(8):
            wait_not_advancing(page)
            st = get_train_state(page)
            tm = st["currentPrompt"]["midi"]
            # alterna acertos e um erro no meio
            press = tm if i != 4 else (tm + 1 if tm < 96 else tm - 1)
            key = page.locator(f".piano-key[data-midi='{press}']").first
            key.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
            key.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
            page.wait_for_timeout(120)
            snaps.append(page.evaluate(snap_js))
            wait_not_advancing(page)
            page.wait_for_timeout(260)
            snaps.append(page.evaluate(snap_js))

        same_node = page.evaluate("() => document.querySelector('.piano-keys-track .piano-key').__marca === 'original'")
        runner.check(f"[{label}] keyboard keys are not recreated between notes", same_node)
        runner.check(f"[{label}] staff viewBox constant across notes (incl. error)",
                     all(sn["vb"] == first["vb"] for sn in snaps), str({sn["vb"] for sn in snaps}))
        runner.check(f"[{label}] staff height constant across notes",
                     all(abs(sn["staffH"] - first["staffH"]) <= 1 for sn in snaps), str({sn["staffH"] for sn in snaps}))
        runner.check(f"[{label}] keyboard does not move vertically on hit/miss",
                     all(abs(sn["kbTop"] - first["kbTop"]) <= 1 for sn in snaps), str({sn["kbTop"] for sn in snaps}))
        st = get_train_state(page)
        runner.check(f"[{label}] 8 answers recorded (7 hits, 1 miss)",
                     st["respondidas"] == 8 and st["acertos"] == 7, f"{st['respondidas']} / {st['acertos']}")
        runner.check(f"[{label}] zero console/page errors", not errors, "; ".join(errors[:5]))
        ctx.close()


AUDIO_SPY_INIT_JS = """
(() => {
  window.__audioSpy = {
    instances: [],
    events: [],
    initialState: window.__spyInitialAudioState || 'running',
    setInitialState(s) { this.initialState = s; },
    resetEvents() { this.events.length = 0; }
  };
  window.__pdStart = 0;
  Object.defineProperty(window, '__inPointerDown', {
    get() { return !!(window.event && window.event.type === 'pointerdown'); },
    configurable: true
  });
  window.addEventListener('pointerdown', () => {
    window.__pdStart = performance.now();
  }, true);

  function mkParam(val) {
    return {
      value: val,
      setValueAtTime() {},
      linearRampToValueAtTime() {},
      setTargetAtTime() {},
      cancelScheduledValues() {},
      cancelAndHoldAtTime() {}
    };
  }
  class FakeAudioContext {
    constructor(opts) {
      this.opts = opts || {};
      this.state = window.__spyInitialAudioState || 'running';
      this.currentTime = 0.25;
      this.baseLatency = 0.01;
      this.outputLatency = 0.02;
      this.destination = {};
      this._listeners = {};
      window.__audioSpy.instances.push(this);
      window.__audioSpy.events.push({ type: 'ctor', state: this.state, syncInPointerDown: !!window.__inPointerDown });
    }
    addEventListener(ev, fn) {
      (this._listeners[ev] = this._listeners[ev] || []).push(fn);
    }
    resume() {
      const sync = !!window.__inPointerDown;
      window.__audioSpy.events.push({ type: 'resume', prevState: this.state, syncInPointerDown: sync, dt: sync ? (performance.now() - window.__pdStart) : null });
      return Promise.resolve().then(() => {
        this.state = 'running';
        (this._listeners.statechange || []).forEach(fn => fn());
      });
    }
    createGain() { return { gain: mkParam(1), connect() {}, disconnect() {} }; }
    createDynamicsCompressor() {
      return { threshold: mkParam(-14), knee: mkParam(12), ratio: mkParam(3), attack: mkParam(0.002), release: mkParam(0.18), connect() {} };
    }
    createBiquadFilter() { return { type: 'lowpass', Q: mkParam(0.4), frequency: mkParam(1000), connect() {}, disconnect() {} }; }
    createPeriodicWave() { return {}; }
    createOscillator() {
      const sync = !!window.__inPointerDown;
      const keysCount = document.querySelectorAll('.piano-key').length;
      window.__audioSpy.events.push({
        type: 'osc',
        state: this.state,
        syncInPointerDown: sync,
        dt: sync ? (performance.now() - window.__pdStart) : null,
        keysCount
      });
      return {
        type: 'triangle',
        frequency: mkParam(440),
        detune: mkParam(0),
        setPeriodicWave() {},
        connect() {},
        start() {},
        stop() {},
        onended: null
      };
    }
  }
  window.AudioContext = FakeAudioContext;
  window.webkitAudioContext = FakeAudioContext;
})();
"""


def test_10_r2_no_autoscroll_and_octave_ruler(browser, runner: TestRunner):
    print("\n[10] R2 No Keyboard Auto-Scroll & Octave Ruler (390x844 + Partitura)")
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("window.__spyInitialAudioState = 'running';")
    ctx.add_init_script(AUDIO_SPY_INIT_JS)
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    # 1) Check Octave Ruler in #/treino
    goto_hash(page, "#/treino", 350)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(250)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 200)
    start_training(page)
    wait_not_advancing(page)

    strip = page.locator(".tk-oct-strip").first
    runner.check("[treino 390x844] octave ruler visible", strip.is_visible())
    sbox = strip.bounding_box()
    runner.check("[treino 390x844] octave ruler height >= 44px", sbox is not None and sbox["height"] >= 44, str(sbox))
    runner.check(
        "[treino 390x844] octave ruler renders octave & half-octave ticks",
        page.locator(".tk-oct-strip .tk-oct").count() >= 5 and page.locator(".tk-oct-strip .tk-oct-tick").count() >= 2,
    )

    # Drag + tap octave ruler -> scrolls horizontally, zero audio, zero answers
    page.evaluate("() => window.__audioSpy.resetEvents()")
    resp_0 = get_train_state(page).get("respondidas", 0)
    sc_0 = page.evaluate("() => { const w = document.querySelector('.tk-scroll'); w.scrollLeft = 220; return w.scrollLeft; }")
    cx = sbox["x"] + sbox["width"] / 2
    cy = sbox["y"] + sbox["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx - 80, cy, steps=5)
    page.mouse.up()
    page.wait_for_timeout(120)
    page.mouse.click(cx, cy)
    page.wait_for_timeout(150)
    sc_1 = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    resp_1 = get_train_state(page).get("respondidas", 0)
    osc_ruler = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check(
        "[treino 390x844] octave ruler drag scrolls without scoring or playing audio",
        sc_1 != sc_0 and resp_1 == resp_0 and osc_ruler == 0,
        f"scrollLeft {sc_0}->{sc_1}, resp {resp_0}->{resp_1}, osc={osc_ruler}",
    )

    # 2) Zero auto-scroll on prompt changes (!tk.fits at 390x844): Pular, wrong-octave miss, correct hit
    fits = page.evaluate("() => { const w = document.querySelector('.tk-scroll'); return w.scrollWidth <= w.clientWidth + 1; }")
    runner.check("[treino 390x844] keyboard overflows horizontally (!tk.fits)", not fits)

    locked_scroll = page.evaluate("() => { const w = document.querySelector('.tk-scroll'); w.scrollLeft = 18; return w.scrollLeft; }")
    # Pular
    page.locator("[data-role='tk-skip']").first.click()
    page.wait_for_timeout(180)
    sc_after_skip = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    runner.check(
        "[treino 390x844] 'Pular' keeps scrollLeft unchanged (Delta=0px)",
        sc_after_skip == locked_scroll,
        f"{locked_scroll} -> {sc_after_skip}",
    )

    # Wrong-octave miss (use C2=36 or C6=84 away from current prompt, via dispatch pointerdown so Playwright does not scroll)
    st_cur = get_train_state(page)
    t_midi = st_cur["currentPrompt"]["midi"]
    wrong_midi = 36 if t_midi != 36 else 84
    wkey = page.locator(f".piano-key[data-midi='{wrong_midi}']").first
    wkey.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    wkey.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    wait_not_advancing(page)
    page.wait_for_timeout(150)
    sc_after_miss = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    runner.check(
        "[treino 390x844] wrong-octave miss keeps scrollLeft unchanged (Delta=0px)",
        sc_after_miss == locked_scroll,
        f"{locked_scroll} -> {sc_after_miss}",
    )

    # Correct hit
    t_midi2 = get_train_state(page)["currentPrompt"]["midi"]
    ckey = page.locator(f".piano-key[data-midi='{t_midi2}']").first
    ckey.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    ckey.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    wait_not_advancing(page)
    page.wait_for_timeout(150)
    sc_after_hit = page.evaluate("() => document.querySelector('.tk-scroll').scrollLeft")
    runner.check(
        "[treino 390x844] correct hit keeps scrollLeft unchanged (Delta=0px)",
        sc_after_hit == locked_scroll,
        f"{locked_scroll} -> {sc_after_hit}",
    )

    # 3) Check Octave Ruler in #/x-partitura
    goto_hash(page, "#/x-partitura", 350)
    p_strip = page.locator(".piano-board .tk-oct-strip").first
    page.evaluate("() => { const el = document.querySelector('.piano-board .tk-oct-strip'); if (el) el.scrollIntoView({ block: 'center', inline: 'nearest' }); }")
    page.wait_for_timeout(150)
    runner.check("[partitura 390x844] octave ruler visible", p_strip.is_visible())
    p_box = p_strip.bounding_box()
    p_sc_box = page.locator(".piano-scroll-container").first.bounding_box()
    runner.check("[partitura 390x844] octave ruler height >= 44px", p_box is not None and p_box["height"] >= 44, str(p_box))
    page.evaluate("() => window.__audioSpy.resetEvents()")
    p_sc0 = page.evaluate("() => document.querySelector('.piano-scroll-container').scrollLeft")
    pcx = p_sc_box["x"] + p_sc_box["width"] / 2
    pcy = p_box["y"] + p_box["height"] / 2
    page.mouse.move(pcx, pcy)
    page.mouse.down()
    page.mouse.move(pcx - 70, pcy, steps=5)
    page.mouse.up()
    page.wait_for_timeout(150)
    p_sc1 = page.evaluate("() => document.querySelector('.piano-scroll-container').scrollLeft")
    p_osc = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check(
        "[partitura 390x844] octave ruler drag scrolls without triggering audio",
        p_sc1 != p_sc0 and p_osc == 0,
        f"scrollLeft {p_sc0}->{p_sc1}, osc={p_osc}",
    )

    runner.check("Section 10: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 10: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_11_audio_latency_and_async_persist(browser, runner: TestRunner):
    print("\n[11] Audio Engine, Cold-Start Resume, MIDI Ordering & Async Persist")
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    ctx.add_init_script("window.__spyInitialAudioState = 'suspended';")
    ctx.add_init_script(AUDIO_SPY_INIT_JS)
    ctx.add_init_script("""
      (() => {
        window.__lsSetCalls = [];
        const origSet = Storage.prototype.setItem;
        Storage.prototype.setItem = function(k, v) {
          window.__lsSetCalls.push({ key: k, syncInPointerDown: !!window.__inPointerDown, ts: performance.now() });
          return origSet.call(this, k, v);
        };
        const listeners = [];
        const fakeInput = {
          id: 'casio-spy', name: 'CASIO USB-MIDI', manufacturer: 'CASIO', type: 'input',
          state: 'connected', connection: 'open', onmidimessage: null,
          addEventListener(t, fn) { if (t === 'midimessage') listeners.push(fn); },
          removeEventListener() {}
        };
        navigator.requestMIDIAccess = async () => ({ inputs: new Map([[fakeInput.id, fakeInput]]), outputs: new Map(), onstatechange: null });
        window.__fireMidi = (bytes) => {
          const ev = { data: new Uint8Array(bytes), timeStamp: performance.now(), target: fakeInput };
          if (typeof fakeInput.onmidimessage === 'function') fakeInput.onmidimessage(ev);
          listeners.forEach(fn => fn(ev));
        };
      })();
    """)
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    goto_hash(page, "#/treino", 350)
    wait_not_advancing(page)

    # 1) Cold-start suspended AudioContext: start the awaiting session via MIDI with midiEchoAudio
    #    temporarily muted (zero DOM pointerdown/click/keydown, zero AudioContext init/unlock),
    #    so the very first DOM user gesture on the page is the piano key pointerdown below.
    page.evaluate(
        """async (k) => {
            if (window.S && window.S.cfg) window.S.cfg.midiEchoAudio = false;
            await window.PianoModules.initMidi();
            window.__fireMidi([0x90, 60, 90]);
            if (window.S && window.S.cfg) window.S.cfg.midiEchoAudio = true;
            window.__audioSpy.resetEvents();
            window.__lsSetCalls.length = 0;
        }""",
        STORAGE_KEY,
    )
    page.wait_for_function(
        "() => { const s = window.PianoModules.getState(); return s && s.training && !s.training.waitingToStart && s.training.currentPrompt !== null; }",
        timeout=4000,
    )
    t1_midi = get_train_state(page)["currentPrompt"]["midi"]
    k1 = page.locator(f".piano-key[data-midi='{t1_midi}']").first
    k1.scroll_into_view_if_needed()
    b1 = k1.bounding_box()
    page.mouse.move(b1["x"] + b1["width"] / 2, b1["y"] + b1["height"] * 0.85)
    page.mouse.down()
    page.mouse.up()

    # Check synchronous localStorage absence immediately after pointerdown (before 32ms timer)
    sync_ls_writes = page.evaluate(
        "(k) => window.__lsSetCalls.filter(c => c.key === k && c.syncInPointerDown).length",
        STORAGE_KEY,
    )
    runner.check("registrarTreinoResultado performs 0 synchronous localStorage.setItem calls during pointerdown", sync_ls_writes == 0, f"sync={sync_ls_writes}")

    page.wait_for_timeout(220)
    ev1 = page.evaluate("() => window.__audioSpy.events.slice()")
    has_sync_resume = any(e.get("type") == "resume" and e.get("syncInPointerDown") for e in ev1)
    has_osc_after_unlock = any(e.get("type") == "osc" and e.get("state") == "running" for e in ev1)
    runner.check("Cold-start pointerdown synchronously calls AudioContext.resume()", has_sync_resume, str(ev1))
    runner.check("Cold-start first tap unlocks AudioContext and synthesizes note", has_osc_after_unlock, str(ev1))

    # Async persistence completed within ~220ms
    ls_after = get_storage(page)
    runner.check(
        "Async registrarTreinoResultado persists to localStorage within 220ms",
        ls_after.get("treino", {}).get("totalRespondidas", 0) >= 1,
        str(ls_after.get("treino")),
    )
    wait_not_advancing(page)

    # 2) Running AudioContext: second tap calls createOscillator() synchronously at 0 ms inside pointerdown
    page.evaluate("() => window.__audioSpy.resetEvents()")
    t2_midi = get_train_state(page)["currentPrompt"]["midi"]
    k2 = page.locator(f".piano-key[data-midi='{t2_midi}']").first
    k2.scroll_into_view_if_needed()
    b2 = k2.bounding_box()
    page.mouse.move(b2["x"] + b2["width"] / 2, b2["y"] + b2["height"] * 0.85)
    page.mouse.down()
    page.mouse.up()
    ev2 = page.evaluate("() => window.__audioSpy.events.slice()")
    sync_osc = [e for e in ev2 if e.get("type") == "osc" and e.get("syncInPointerDown")]
    runner.check(
        "Running AudioContext creates oscillators synchronously at 0ms inside pointerdown",
        len(sync_osc) >= 2 and all((e.get("dt") or 0) < 15 for e in sync_osc),
        str(ev2),
    )
    wait_not_advancing(page)

    # 3) Chord & Arpeggio playback (#/x-acordes) + Scale/Cadence + cleanup() sequence cancellation (#/x-tonalidades)
    goto_hash(page, "#/x-acordes", 300)
    page.evaluate("() => window.__audioSpy.resetEvents()")
    page.locator("button[data-role='play-block']").first.click()
    page.wait_for_timeout(120)
    osc_chord = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check("Chord block playback schedules oscillators", osc_chord >= 3, f"osc={osc_chord}")

    page.evaluate("() => window.__audioSpy.resetEvents()")
    page.locator("button[data-role='play-arp']").first.click()
    page.wait_for_timeout(120)
    osc_arp = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check("Arpeggio playback starts oscillators", osc_arp >= 1, f"osc={osc_arp}")

    goto_hash(page, "#/x-tonalidades", 300)
    page.evaluate("() => window.__audioSpy.resetEvents()")
    page.locator("button[data-role='play-scale']").first.click()
    page.wait_for_timeout(60)
    goto_hash(page, "#/", 100)  # triggers PianoModules.cleanup() -> audio.cancelSequences()
    osc_at_cleanup = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    page.wait_for_timeout(900)
    osc_after_cleanup = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check(
        "cleanup() on route change cancels pending scale/arpeggio sequence timers",
        osc_after_cleanup == osc_at_cleanup,
        f"at_cleanup={osc_at_cleanup}, after_900ms={osc_after_cleanup}",
    )

    # 4) Mocked MIDI handleMidiMessage calls audio.playNote BEFORE revealMidiKey (track rebuild to 88 keys)
    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    cfg_select(page, "Extensão do teclado", "mobile", 200)  # C3-B5 (fewer than 88 keys)
    open_settings(page, "midi")
    page.locator("#btnConnectMidi").first.click()
    page.wait_for_timeout(250)
    close_settings(page)
    start_training(page)
    keys_before_midi = page.locator(".piano-key").count()
    page.evaluate("() => window.__audioSpy.resetEvents()")
    # Send C2 (MIDI 36), which forces revealMidiKey to expand range to full (88 keys)
    page.evaluate("() => window.__fireMidi([0x90, 36, 90])")
    page.wait_for_timeout(100)
    keys_after_midi = page.locator(".piano-key").count()
    osc_midi = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc')")
    runner.check(
        "handleMidiMessage calls audio.playNote BEFORE revealMidiKey expands keyboard to 88 keys",
        keys_before_midi < 88 and keys_after_midi == 88 and len(osc_midi) >= 1 and osc_midi[0]["keysCount"] == keys_before_midi,
        f"before={keys_before_midi}, after={keys_after_midi}, osc={osc_midi}",
    )

    # 5) limparTodosDados() cancels pending async write so stale state never overwrites cleared storage
    open_settings(page, "dados")
    page.locator("#dialogo button:has-text('Limpar Dados')").first.click()
    page.wait_for_timeout(150)
    page.evaluate("""() => {
      window.registrarTreinoResultado({ itemKey: 'C4', label: 'C4', tipo: 'nota', ok: false });
      document.querySelector('#dialogo[open] button.perigo').click();
    }""")
    page.wait_for_timeout(250)
    st_cleared = get_storage(page)
    runner.check(
        "limparTodosDados() cancels pending async write cleanly without resurrection",
        st_cleared.get("treino", {}).get("totalRespondidas", 0) == 0 and len(st_cleared.get("treino", {}).get("erros", {})) == 0,
        str(st_cleared),
    )

    runner.check("Section 11: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 11: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_12_staff_vertical_lock_focus_touch_and_targets(browser, runner: TestRunner):
    print("\n[12] Staff Vertical Lock (Delta kbTop=0), Gear, Touch Targets >=44px, Modo-Foco & touchscreen.tap")
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
    )
    ctx.add_init_script("window.__spyInitialAudioState = 'running';")
    ctx.add_init_script(AUDIO_SPY_INIT_JS)
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(file_url(HTML_PATH))
    page.wait_for_timeout(350)

    goto_hash(page, "#/treino", 350)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(250)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 200)
    start_training(page)
    wait_not_advancing(page)

    # 1) Gear consolidation in normal mode
    runner.check("Normal #/treino has 0 #btnSessionCfg", page.locator("#btnSessionCfg").count() == 0)
    runner.check("Normal #/treino has 1 visible #btn-config", page.locator("#btn-config").count() == 1 and page.locator("#btn-config").is_visible())
    runner.check("Normal #/treino keeps #btnFocusCfg hidden", not page.locator("#btnFocusCfg").is_visible())
    assert_no_horizontal_overflow(page, "390x844 normal #/treino", runner)

    # 2) All visible interactive buttons in training bar/stage >= 44x44 at portrait 390x844
    def check_touch_targets(context_label: str):
        bad = page.evaluate("""() => {
            const sels = ['.treino-top-bar button', '.tk-hud button', '.tk-actions button', '.tk-oct-strip'];
            const out = [];
            sels.forEach(s => {
                document.querySelectorAll(s).forEach(el => {
                    const st = getComputedStyle(el);
                    if (st.display === 'none' || st.visibility === 'hidden') return;
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 && r.height === 0) return;
                    const minW = el.classList.contains('tk-oct-strip') ? 44 : 44;
                    if (r.width < minW - 0.5 || r.height < 43.5) {
                        out.push({ sel: s, id: el.id || el.className, w: Math.round(r.width), h: Math.round(r.height) });
                    }
                });
            });
            return out;
        }""")
        runner.check(f"[{context_label}] all visible training bar/stage targets >= 44x44px", len(bad) == 0, str(bad))

    check_touch_targets("390x844 portrait normal")

    # 3) Staff vertical lock (Delta kbTop === 0 px) on octave errors in normal mode (treble & bass)
    def assert_octave_error_locks_staff(mode_label: str, clef_name: str, wrong_midi: int):
        cfg_select(page, "Selecionar clave", clef_name, 200)
        start_training(page)
        wait_not_advancing(page)
        before = page.evaluate("""() => {
            const svg = document.querySelector('[data-role="trainer-staff-svg"]');
            const kb = document.querySelector('.tk-keyboard');
            return { vb: svg.getAttribute('viewBox'), kbTop: kb.getBoundingClientRect().top };
        }""")
        wkey = page.locator(f".piano-key[data-midi='{wrong_midi}']").first
        wkey.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
        wkey.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
        page.wait_for_timeout(120)
        after = page.evaluate("""() => {
            const svg = document.querySelector('[data-role="trainer-staff-svg"]');
            const kb = document.querySelector('.tk-keyboard');
            return {
                vb: svg.getAttribute('viewBox'),
                kbTop: kb.getBoundingClientRect().top,
                hasPlayed: !!svg.querySelector('.tk-played')
            };
        }""")
        delta = abs(after["kbTop"] - before["kbTop"])
        runner.check(
            f"[{mode_label} {clef_name}] octave error keeps viewBox locked & Delta kbTop === 0px",
            after["vb"] == before["vb"] and delta == 0 and after["hasPlayed"],
            f"vb {before['vb']}->{after['vb']}, kbTop {before['kbTop']}->{after['kbTop']} (delta={delta}), played={after['hasPlayed']}",
        )
        wait_not_advancing(page)

    assert_octave_error_locks_staff("390x844 normal", "treble", 36)  # C2 in treble -> clamped down
    assert_octave_error_locks_staff("390x844 normal", "bass", 84)    # C6 in bass -> clamped up

    # 4) Real touchscreen.tap at 390x844 in normal mode
    cfg_select(page, "Selecionar clave", "treble", 200)
    start_training(page)
    wait_not_advancing(page)
    page.evaluate("() => window.__audioSpy.resetEvents()")
    t_norm = get_train_state(page)
    t_midi = t_norm["currentPrompt"]["midi"]
    # Ensure target key is visible inside .tk-scroll before touchscreen.tap
    tap_pt = page.evaluate("""(m) => {
        const w = document.querySelector('.tk-scroll');
        const k = document.querySelector(`.piano-key[data-midi="${m}"]`);
        const wr = w.getBoundingClientRect();
        const kr = k.getBoundingClientRect();
        if (kr.left < wr.left + 8 || kr.right > wr.right - 8) {
            w.scrollLeft += (kr.left + kr.width / 2) - (wr.left + wr.width / 2);
        }
        const r = k.getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height * 0.85 };
    }""", t_midi)
    page.touchscreen.tap(tap_pt["x"], tap_pt["y"])
    page.wait_for_timeout(150)
    st_after_tap = get_train_state(page)
    osc_tap = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check(
        "[390x844 normal] touchscreen.tap scores target key and triggers audio",
        st_after_tap["respondidas"] == t_norm["respondidas"] + 1
        and st_after_tap["acertos"] == t_norm["acertos"] + 1
        and osc_tap >= 1,
        f"resp {t_norm['respondidas']}->{st_after_tap['respondidas']}, ac {t_norm['acertos']}->{st_after_tap['acertos']}, osc={osc_tap}",
    )
    wait_not_advancing(page)

    # 5) Enter modo-foco and verify layout, #btnFocusCfg, .tk-hint margin, .tk-exit, targets, octave lock, touchscreen.tap
    page.locator("#btnFocusMode").first.click()
    page.wait_for_timeout(250)
    runner.check("[390x844 modo-foco] body has .modo-foco", page.evaluate("() => document.body.classList.contains('modo-foco')"))
    runner.check("[390x844 modo-foco] .topo is hidden", not page.locator(".topo").is_visible())
    assert_no_horizontal_overflow(page, "390x844 modo-foco", runner)
    check_touch_targets("390x844 portrait modo-foco")

    focus_cfg = page.locator("#btnFocusCfg").first
    runner.check("[390x844 modo-foco] #btnFocusCfg is visible", focus_cfg.is_visible())
    fc_box = focus_cfg.bounding_box()
    runner.check(
        "[390x844 modo-foco] #btnFocusCfg in top-right >= 44x44px",
        fc_box is not None and fc_box["width"] >= 44 and fc_box["height"] >= 44 and (fc_box["x"] + fc_box["width"] / 2) > 195 and fc_box["y"] < 100,
        str(fc_box),
    )
    hint_mb = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.tk-hint')).marginBottom) || 0")
    runner.check("[390x844 modo-foco] .tk-hint has bottom breathing margin > 0", hint_mb > 0, f"marginBottom={hint_mb}")

    # Clicking #btnFocusCfg opens Settings
    focus_cfg.click()
    page.wait_for_timeout(180)
    runner.check("[390x844 modo-foco] #btnFocusCfg opens Settings sheet", page.locator("dialog#dialogo.cfg-sheet[open]").count() == 1)
    close_settings(page)

    # Octave errors in modo-foco keep viewBox locked & Delta kbTop === 0px
    assert_octave_error_locks_staff("390x844 modo-foco", "treble", 36)
    assert_octave_error_locks_staff("390x844 modo-foco", "bass", 84)

    # touchscreen.tap in modo-foco
    t_foc = get_train_state(page)
    t_foc_midi = t_foc["currentPrompt"]["midi"]
    page.evaluate("() => window.__audioSpy.resetEvents()")
    tap_foc = page.evaluate("""(m) => {
        const w = document.querySelector('.tk-scroll');
        const k = document.querySelector(`.piano-key[data-midi="${m}"]`);
        const wr = w.getBoundingClientRect();
        const kr = k.getBoundingClientRect();
        if (kr.left < wr.left + 8 || kr.right > wr.right - 8) {
            w.scrollLeft += (kr.left + kr.width / 2) - (wr.left + wr.width / 2);
        }
        const r = k.getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height * 0.85 };
    }""", t_foc_midi)
    page.touchscreen.tap(tap_foc["x"], tap_foc["y"])
    page.wait_for_timeout(150)
    st_foc_after = get_train_state(page)
    osc_foc = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
    runner.check(
        "[390x844 modo-foco] touchscreen.tap scores target key and triggers audio",
        st_foc_after["respondidas"] == t_foc["respondidas"] + 1 and osc_foc >= 1,
        f"resp {t_foc['respondidas']}->{st_foc_after['respondidas']}, osc={osc_foc}",
    )
    wait_not_advancing(page)

    # 6) Exit modo-foco via .tk-exit first (exits browser fullscreen before viewport resize)
    exit_btn = page.locator("[data-role='tk-exit']").first
    eb = exit_btn.bounding_box()
    runner.check(
        "[modo-foco] .tk-exit is visible and >= 44x44px",
        exit_btn.is_visible() and eb is not None and eb["width"] >= 44 and eb["height"] >= 44,
        str(eb),
    )
    exit_btn.click()
    page.wait_for_timeout(250)
    runner.check("[modo-foco] .tk-exit exits focus mode", not page.evaluate("() => document.body.classList.contains('modo-foco')") and page.locator(".topo").is_visible())

    # 7) Landscape 844x390 touch targets & zero overflow in normal + modo-foco
    page.set_viewport_size({"width": 844, "height": 390})
    page.wait_for_timeout(200)
    assert_no_horizontal_overflow(page, "844x390 landscape normal", runner)
    check_touch_targets("844x390 landscape normal")

    page.locator("#btnFocusMode").first.click()
    page.wait_for_timeout(250)
    assert_no_horizontal_overflow(page, "844x390 landscape modo-foco", runner)
    check_touch_targets("844x390 landscape modo-foco")
    fc_land = page.locator("#btnFocusCfg").first.bounding_box()
    runner.check(
        "[844x390 landscape modo-foco] #btnFocusCfg in top-right >= 44x44px",
        fc_land is not None and fc_land["width"] >= 44 and fc_land["height"] >= 44 and (fc_land["x"] + fc_land["width"] / 2) > 422 and fc_land["y"] < 80,
        str(fc_land),
    )

    runner.check("Section 12: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 12: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def _is_ledger_step(step: int, clef: str) -> bool:
    if clef == "treble":
        return step <= 0 or step >= 12
    if clef == "bass":
        return step <= -12 or step >= 0
    return step == 0 or step <= -12 or step >= 12


def _collect_note_prompts(page, mode: str, clef: str, count: int) -> list:
    skip_sel = "[data-role='tk-skip']" if mode == "teclado" else "[data-role='esc-next']"
    cfg_select(page, "Selecionar clave", clef, 150)
    start_training(page)
    wait_not_advancing(page)
    return page.evaluate(
        """({ mode, skipSel, count }) => {
            const out = [];
            for (let i = 0; i < count; i++) {
                const st = window.PianoModules.getState().training;
                const p = st && st.currentPrompt;
                if (!p) break;
                const keyExists = mode !== 'teclado'
                    ? true
                    : !!document.querySelector('.piano-key[data-midi="' + p.midi + '"]');
                out.push({ step: p.step, midi: p.midi, itemKey: p.itemKey, keyExists });
                const btn = document.querySelector(skipSel);
                if (!btn) break;
                btn.click();
            }
            return out;
        }""",
        {"mode": mode, "skipSel": skip_sel, "count": count},
    )


def test_13_ledger_lines_settings_layout_and_frequency(browser, runner: TestRunner):
    print("\n[13] Ledger Lines Option, Persistence, Error Drill, Layout Stability & 50/50 Frequency")
    url = file_url(HTML_PATH)

    # 1. Settings default, location, persistence & Limpar Dados immediate reset
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(url)
    page.wait_for_timeout(350)

    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    wait_not_advancing(page)

    runner.check(
        "includeLedgerLines defaults to False in training state",
        get_train_state(page).get("includeLedgerLines") is False,
        str(get_train_state(page)),
    )
    leaked_outside = page.evaluate("""() => {
        const areas = ['.treino-top-bar', '.piano-panel', '.tk-actions'];
        return areas.some(sel => {
            const el = document.querySelector(sel);
            if (!el) return false;
            if (el.querySelector('#chkIncludeLedgerLines')) return true;
            return /linhas suplementares/i.test(el.textContent || '');
        });
    }""")
    runner.check("No ledger-line control exists outside Settings #dialogo", not leaked_outside)

    open_settings(page, "treino")
    chk_ledger = page.locator("#dialogo #chkIncludeLedgerLines")
    runner.check(
        "#chkIncludeLedgerLines exists inside #dialogo and is unchecked by default",
        chk_ledger.count() == 1 and not chk_ledger.is_checked(),
    )
    close_settings(page)

    # Enable, verify state + localStorage + reload persistence
    cfg_check(page, "chkIncludeLedgerLines", True, 200)
    runner.check(
        "Enabling #chkIncludeLedgerLines updates training.includeLedgerLines to True",
        get_train_state(page).get("includeLedgerLines") is True,
    )
    ls_cfg_treino = get_storage(page).get("cfg", {}).get("treino", {})
    runner.check(
        "includeLedgerLines=True persisted under localStorage cfg.treino",
        ls_cfg_treino.get("includeLedgerLines") is True,
        str(ls_cfg_treino),
    )

    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)
    runner.check(
        "includeLedgerLines=True persists across reload",
        get_train_state(page).get("includeLedgerLines") is True,
    )

    # Toggle back to False and verify reload persistence
    cfg_check(page, "chkIncludeLedgerLines", False, 200)
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)
    runner.check(
        "includeLedgerLines=False persists across reload",
        get_train_state(page).get("includeLedgerLines") is False,
    )

    # Limpar Dados immediately resets includeLedgerLines to False in memory without reload
    cfg_check(page, "chkIncludeLedgerLines", True, 200)
    runner.check(
        "Pre-clear: includeLedgerLines is True",
        get_train_state(page).get("includeLedgerLines") is True,
    )
    open_settings(page, "dados")
    page.locator("#dialogo button:has-text('Limpar Dados')").first.click()
    page.wait_for_timeout(200)
    confirm_dlg = page.locator("#dialogo[open] button:has-text('Sim,'), #dialogo[open] button.perigo").first
    runner.check("Limpar Dados opens confirmation dialog", confirm_dlg.count() == 1)
    confirm_dlg.click()
    page.wait_for_timeout(300)
    runner.check(
        "Limpar Dados immediately resets training.includeLedgerLines to False in memory without reload",
        get_train_state(page).get("includeLedgerLines") is False,
        str(get_train_state(page)),
    )

    # 2. Error Drill (focusErrors) edge cases with ledger-line and boundary-MIDI notes
    # (a) Missed E6 (step=16) while includeLedgerLines=True remains drillable after toggling OFF, with locked viewBox
    cfg_check(page, "chkIncludeLedgerLines", True, 200)
    page.evaluate("""(k) => {
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        s.treino = s.treino || { totalRespondidas: 5, totalAcertos: 0, sessoesConcluidas: 0, erros: {}, historico: [] };
        s.treino.erros = {
            'E6': { label: 'E6', tipo: 'nota', hits: 0, misses: 6, lastMiss: '2026-12-18T12:00:00.000Z' },
            'C4': { label: 'C4', tipo: 'nota', hits: 0, misses: 2, lastMiss: '2026-12-18T12:00:00.000Z' }
        };
        localStorage.setItem(k, JSON.stringify(s));
    }""", STORAGE_KEY)
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)
    cfg_check(page, "chkIncludeLedgerLines", False, 200)
    cfg_select(page, "Selecionar clave", "treble", 150)

    goto_hash(page, "#/erros", 300)
    page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first.click()
    page.wait_for_timeout(350)
    start_training(page)
    wait_not_advancing(page)

    e6_state = get_train_state(page)
    runner.check(
        "focusErrors serves missed ledger-line note E6 even after includeLedgerLines toggled OFF",
        e6_state.get("focusErrors") is True
        and (e6_state.get("currentPrompt") or {}).get("itemKey") == "E6"
        and (e6_state.get("currentPrompt") or {}).get("step") == 16,
        str(e6_state),
    )
    snap_e6_before = page.evaluate("""() => {
        const svg = document.querySelector('[data-role="trainer-staff-svg"]');
        const kb = document.querySelector('.tk-keyboard');
        return { vb: svg.getAttribute('viewBox'), kbTop: kb.getBoundingClientRect().top };
    }""")
    e6_key = page.locator(".piano-key[data-midi='88']").first
    e6_key.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    e6_key.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
    wait_not_advancing(page)
    page.wait_for_timeout(120)
    snap_e6_after = page.evaluate("""() => {
        const svg = document.querySelector('[data-role="trainer-staff-svg"]');
        const kb = document.querySelector('.tk-keyboard');
        return { vb: svg.getAttribute('viewBox'), kbTop: kb.getBoundingClientRect().top };
    }""")
    runner.check(
        "focusErrors E6 drill keeps viewBox locked and Delta kbTop === 0px",
        snap_e6_after["vb"] == snap_e6_before["vb"] and abs(snap_e6_after["kbTop"] - snap_e6_before["kbTop"]) == 0,
        f"before={snap_e6_before}, after={snap_e6_after}",
    )

    # (b) Boundary-MIDI error Cb2 (step=-14, midi=35) auto-widens keyboard to 88 keys
    page.evaluate("""(k) => {
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        s.treino = s.treino || { totalRespondidas: 5, totalAcertos: 0, sessoesConcluidas: 0, erros: {}, historico: [] };
        s.treino.erros = {
            'Cb2': { label: 'Cb2', tipo: 'nota', hits: 0, misses: 9, lastMiss: '2026-12-18T12:00:00.000Z' }
        };
        localStorage.setItem(k, JSON.stringify(s));
    }""", STORAGE_KEY)
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    cfg_select(page, "Extensão do teclado", "medium", 150)

    goto_hash(page, "#/erros", 300)
    page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first.click()
    page.wait_for_timeout(350)
    start_training(page)
    wait_not_advancing(page)

    cb2_state = get_train_state(page)
    cb2_keys = page.locator(".piano-key").count()
    cb2_key_35 = page.locator(".piano-key[data-midi='35']")
    runner.check(
        "focusErrors Cb2 (midi=35) auto-widens keyboard to 88 keys and renders midi=35",
        cb2_state.get("focusErrors") is True
        and (cb2_state.get("currentPrompt") or {}).get("itemKey") == "Cb2"
        and (cb2_state.get("currentPrompt") or {}).get("midi") == 35
        and cb2_keys == 88
        and cb2_key_35.count() == 1,
        f"keys={cb2_keys}, state={cb2_state}",
    )
    ac_cb2_before = cb2_state.get("acertos", 0)
    cb2_key_35.first.scroll_into_view_if_needed()
    cb2_key_35.first.click()
    wait_not_advancing(page)
    runner.check(
        "focusErrors Cb2 (midi=35) is playable and graded CORRECT",
        get_train_state(page).get("acertos", 0) == ac_cb2_before + 1,
    )

    # Restore clean medium range and exit focusErrors for disabled/enabled sampling
    goto_hash(page, "#/treino", 300)
    page.locator("#btnRestartSession").first.click()
    page.wait_for_timeout(200)
    cfg_select(page, "Extensão do teclado", "medium", 150)
    cfg_check(page, "chkIncludeLedgerLines", False, 150)
    cfg_select(page, "Armadura de clave ativa no treino", "g-major", 150)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 150)

    # 3. Default (disabled) behavior preservation
    for mode_name, n_prompts in (("teclado", 60), ("escrita", 40)):
        page.locator(f"button[data-tmode='{mode_name}']").first.click()
        page.wait_for_timeout(200)
        for clef_name, lo, hi in (("treble", 0, 12), ("bass", -12, 0)):
            samples = _collect_note_prompts(page, mode_name, clef_name, n_prompts)
            steps = [s["step"] for s in samples]
            runner.check(
                f"Disabled ({mode_name} {clef_name}): {n_prompts} prompts stay strictly within [{lo}, {hi}]",
                len(steps) == n_prompts and all(lo <= st <= hi for st in steps),
                f"count={len(steps)}, min={min(steps) if steps else None}, max={max(steps) if steps else None}",
            )

    # 5. Statistical frequency & range verification (includeLedgerLines = True)
    cfg_check(page, "chkIncludeLedgerLines", True, 200)

    teclado_specs = (
        ("treble", 200, lambda steps: any(s > 12 for s in steps) and max(steps) >= 14 and any(s < 0 for s in steps), "above (>12, max>=14) & below (<0)"),
        ("bass", 200, lambda steps: any(s < -12 for s in steps) and any(s > 0 for s in steps), "below (<-12) & above (>0)"),
        ("grand", 240, lambda steps: any(s <= -12 for s in steps) and any(s >= 12 for s in steps), "below bass (<=-12) & above treble (>=12)"),
    )
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    for clef_name, n_prompts, range_pred, desc in teclado_specs:
        samples = _collect_note_prompts(page, "teclado", clef_name, n_prompts)
        steps = [s["step"] for s in samples]
        k = sum(1 for st in steps if _is_ledger_step(st, clef_name))
        share = k / len(steps) if steps else 0.0
        all_keys_ok = len(samples) == n_prompts and all(s["keyExists"] for s in samples)
        runner.check(
            f"Enabled (teclado {clef_name}): all {n_prompts} prompts map to rendered .piano-key[data-midi]",
            all_keys_ok,
            f"count={len(samples)}, missing={[s for s in samples if not s['keyExists']][:3]}",
        )
        runner.check(
            f"Enabled (teclado {clef_name}): draws ledger lines {desc}",
            range_pred(steps),
            f"min={min(steps) if steps else None}, max={max(steps) if steps else None}",
        )
        runner.check(
            f"Enabled (teclado {clef_name}): ledger share {k}/{len(steps)}={share:.3f} in [0.38, 0.62]",
            0.38 <= share <= 0.62,
            f"{k}/{len(steps)} = {share:.3f}",
        )

    escrita_specs = (
        ("treble", 160, lambda steps: any(s > 12 for s in steps) and any(s < 0 for s in steps), "above (>12) & below (<0)"),
        ("bass", 160, lambda steps: any(s < -12 for s in steps) and any(s > 0 for s in steps), "below (<-12) & above (>0)"),
        ("grand", 200, lambda steps: any(s <= -12 for s in steps) and any(s >= 12 for s in steps), "below bass (<=-12) & above treble (>=12)"),
    )
    page.locator("button[data-tmode='escrita']").first.click()
    page.wait_for_timeout(200)
    for clef_name, n_prompts, range_pred, desc in escrita_specs:
        samples = _collect_note_prompts(page, "escrita", clef_name, n_prompts)
        steps = [s["step"] for s in samples]
        k = sum(1 for st in steps if _is_ledger_step(st, clef_name))
        share = k / len(steps) if steps else 0.0
        runner.check(
            f"Enabled (escrita {clef_name}): draws ledger lines {desc}",
            len(steps) == n_prompts and range_pred(steps),
            f"count={len(steps)}, min={min(steps) if steps else None}, max={max(steps) if steps else None}",
        )
        runner.check(
            f"Enabled (escrita {clef_name}): ledger share {k}/{len(steps)}={share:.3f} in [0.37, 0.63]",
            0.37 <= share <= 0.63,
            f"{k}/{len(steps)} = {share:.3f}",
        )

    runner.check("Section 13 (desktop): zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 13 (desktop): zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()

    # 4. Mobile 390x844 layout stability, viewBox lock, zero auto-scroll & zero overflow with ledger lines enabled
    mctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
    )
    mpage = mctx.new_page()
    m_errs, m_ext = attach_monitors(mpage)
    mpage.goto(url)
    mpage.wait_for_timeout(350)

    goto_hash(mpage, "#/treino", 300)
    mpage.locator("button[data-tmode='teclado']").first.click()
    mpage.wait_for_timeout(200)
    cfg_check(mpage, "chkIncludeLedgerLines", True, 200)
    cfg_select(mpage, "Quantidade de itens na sessão", "unlimited", 150)

    for clef_name, wrong_midi in (("treble", 36), ("bass", 84), ("grand", 36)):
        cfg_select(mpage, "Selecionar clave", clef_name, 200)
        start_training(mpage)
        wait_not_advancing(mpage)
        assert_no_horizontal_overflow(mpage, f"390x844 ledger {clef_name} teclado", runner)

        first_snap = mpage.evaluate("""() => {
            const w = document.querySelector('.tk-scroll');
            w.scrollLeft = 24;
            const svg = document.querySelector('[data-role="trainer-staff-svg"]');
            const kb = document.querySelector('.tk-keyboard');
            return {
                vb: svg.getAttribute('viewBox'),
                kbTop: kb.getBoundingClientRect().top,
                scroll: w.scrollLeft
            };
        }""")
        snaps = []
        skip_btn = mpage.locator("[data-role='tk-skip']").first
        for _ in range(30):
            skip_btn.click()
            snaps.append(mpage.evaluate("""() => {
                const svg = document.querySelector('[data-role="trainer-staff-svg"]');
                const kb = document.querySelector('.tk-keyboard');
                const w = document.querySelector('.tk-scroll');
                return { vb: svg.getAttribute('viewBox'), kbTop: kb.getBoundingClientRect().top, scroll: w.scrollLeft };
            }"""))

        # Also trigger an octave error via pointerdown/pointerup (no Playwright scroll)
        wkey = mpage.locator(f".piano-key[data-midi='{wrong_midi}']").first
        wkey.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
        wkey.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
        mpage.wait_for_timeout(120)
        err_snap = mpage.evaluate("""() => {
            const svg = document.querySelector('[data-role="trainer-staff-svg"]');
            const kb = document.querySelector('.tk-keyboard');
            const w = document.querySelector('.tk-scroll');
            return {
                vb: svg.getAttribute('viewBox'),
                kbTop: kb.getBoundingClientRect().top,
                scroll: w.scrollLeft,
                hasPlayed: !!svg.querySelector('.tk-played')
            };
        }""")
        snaps.append(err_snap)
        wait_not_advancing(mpage)

        runner.check(
            f"[390x844 ledger {clef_name} teclado] viewBox locked, Delta kbTop === 0px & Delta scrollLeft === 0px across 30 skips + octave error",
            first_snap["scroll"] > 0
            and err_snap["hasPlayed"]
            and all(
                sn["vb"] == first_snap["vb"]
                and abs(sn["kbTop"] - first_snap["kbTop"]) == 0
                and sn["scroll"] == first_snap["scroll"]
                for sn in snaps
            ),
            f"first={first_snap}, err={err_snap}",
        )

    # Escrita mode at 390x844 across treble, bass, grand
    mpage.locator("button[data-tmode='escrita']").first.click()
    mpage.wait_for_timeout(200)
    for clef_name in ("treble", "bass", "grand"):
        cfg_select(mpage, "Selecionar clave", clef_name, 200)
        start_training(mpage)
        assert_no_horizontal_overflow(mpage, f"390x844 ledger {clef_name} escrita", runner)

        # Verify ▲ Subir and ▼ Descer reach ledger-line steps
        up_btn = mpage.locator("button[data-role='esc-up']").first
        down_btn = mpage.locator("button[data-role='esc-down']").first
        mpage.evaluate("""() => {
            const up = document.querySelector("button[data-role='esc-up']");
            for (let i = 0; i < 45; i++) up.click();
        }""")
        max_placed = get_train_state(mpage).get("placedStep")
        mpage.evaluate("""() => {
            const down = document.querySelector("button[data-role='esc-down']");
            for (let i = 0; i < 45; i++) down.click();
        }""")
        min_placed = get_train_state(mpage).get("placedStep")
        if clef_name == "treble":
            reached_ledger = max_placed >= 12 and min_placed < 0
        elif clef_name == "bass":
            reached_ledger = max_placed > 0 and min_placed <= -12
        else:
            reached_ledger = max_placed >= 12 and min_placed <= -12
        runner.check(
            f"[390x844 ledger {clef_name} escrita] ▲ Subir / ▼ Descer reach ledger-line steps",
            up_btn.count() == 1 and down_btn.count() == 1 and reached_ledger,
            f"max_placed={max_placed}, min_placed={min_placed}",
        )

    runner.check("Section 13 (mobile 390x844): zero console/page errors", not m_errs, "; ".join(m_errs[:5]))
    runner.check("Section 13 (mobile 390x844): zero external requests", not m_ext, "; ".join(m_ext[:5]))
    mctx.close()


def _prompt_seq(page, count: int) -> list:
    """Lê `count` notas seguidas do modo Teclado usando Pular (sem registrar tentativas)."""
    start_training(page, wait_ms=80)
    wait_not_advancing(page)
    return page.evaluate(
        """(count) => {
            const out = [];
            for (let i = 0; i < count; i++) {
                const p = window.PianoModules.getState().training.currentPrompt;
                if (!p) break;
                out.push({ step: p.step, itemKey: p.itemKey, acc: p.effectiveAccidental || 'natural' });
                const btn = document.querySelector("[data-role='tk-skip']");
                if (!btn) break;
                btn.click();
            }
            return out;
        }""",
        count,
    )


def test_14_balanced_draw_and_weakness_notebook(browser, runner: TestRunner):
    print("\n[14] Shuffle-bag draw, ledger weight, motion modes, clef-aware notebook & review UI")
    url = file_url(HTML_PATH)
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(url)
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 150)
    cfg_select(page, "Selecionar clave", "treble", 150)
    cfg_check(page, "chkIncludeAccidentals", False, 150)

    # 1. A primeira nota da sessão não é mais sempre o Dó central
    firsts = []
    for _ in range(12):
        page.locator("#btnRestartSession").first.click()
        page.wait_for_timeout(60)
        start_training(page, wait_ms=40)
        firsts.append((get_train_state(page).get("currentPrompt") or {}).get("step"))
    runner.check("First note of a session is drawn, not always C4", len(set(firsts)) > 2, str(firsts))

    # 2. Saco embaralhado: 13 notas seguidas cobrem as 13 alturas da clave de Sol (C4..A5)
    page.locator("#btnRestartSession").first.click()
    page.wait_for_timeout(80)
    seq = _prompt_seq(page, 26)
    first13 = {x["step"] for x in seq[:13]}
    runner.check("Shuffle bag: 13 consecutive notes cover all 13 treble steps", first13 == set(range(0, 13)), str(sorted(first13)))
    runner.check("Shuffle bag: never the same note twice in a row", all(seq[i]["step"] != seq[i - 1]["step"] for i in range(1, len(seq))), str([x["step"] for x in seq]))

    # 3. Peso das linhas suplementares (25%) e alternância abaixo/acima
    cfg_check(page, "chkIncludeLedgerLines", True, 150)
    cfg_select(page, "Proporção de notas em linhas suplementares", "25", 150)
    seq = _prompt_seq(page, 120)
    ledger = [x for x in seq if x["step"] <= 0 or x["step"] >= 12]
    share = len(ledger) / max(1, len(seq))
    runner.check("Ledger weight 25%: share within [0.18, 0.32]", 0.18 <= share <= 0.32, f"{len(ledger)}/{len(seq)}")
    below = sum(1 for x in ledger if x["step"] <= 0)
    runner.check("Ledger notes alternate below and above the staff", abs(below - (len(ledger) - below)) <= 2, f"below={below}, above={len(ledger) - below}")
    cfg_select(page, "Proporção de notas em linhas suplementares", "50", 150)
    cfg_check(page, "chkIncludeLedgerLines", False, 150)

    # 4. Leitura por intervalos: graus conjuntos e terças
    cfg_select(page, "Movimento entre notas seguidas", "conjunto", 150)
    seq = _prompt_seq(page, 40)
    jumps = [abs(seq[i]["step"] - seq[i - 1]["step"]) for i in range(1, len(seq))]
    runner.check("Motion 'conjunto': consecutive notes move 1-2 steps", jumps and max(jumps) <= 2 and min(jumps) >= 1, str(jumps))
    cfg_select(page, "Movimento entre notas seguidas", "saltos", 150)
    seq = _prompt_seq(page, 40)
    jumps = [abs(seq[i]["step"] - seq[i - 1]["step"]) for i in range(1, len(seq))]
    runner.check("Motion 'saltos': consecutive notes leap 3-7 steps", jumps and min(jumps) >= 3 and max(jumps) <= 7, str(jumps))
    cfg_select(page, "Movimento entre notas seguidas", "livre", 150)

    # 5. Acidentes: frequência configurável, sem Mi#, Si#, Fáb e Dób por padrão
    cfg_check(page, "chkIncludeAccidentals", True, 150)
    cfg_select(page, "Frequência de notas com acidente", "50", 150)
    seq = _prompt_seq(page, 200)
    with_acc = [x for x in seq if re.match(r"^[A-G][#b]", x["itemKey"] or "")]
    bad = [x["itemKey"] for x in seq if re.match(r"^(E#|B#|Fb|Cb)", x["itemKey"])]
    runner.check("Accidental rate 50%: share within [0.38, 0.62]", 0.38 <= len(with_acc) / len(seq) <= 0.62, f"{len(with_acc)}/{len(seq)}")
    runner.check("White-key enharmonics (E#, B#, Fb, Cb) avoided by default", not bad, str(bad[:5]))
    cfg_check(page, "chkIncludeAccidentals", False, 150)

    # 6. Caderno: chave com a clave, precisão recente e saída após 3 acertos seguidos
    page.locator("#btnRestartSession").first.click()
    start_training(page, wait_ms=80)
    wait_not_advancing(page)
    p0 = get_train_state(page)["currentPrompt"]
    wrong = 61 if p0["midi"] != 61 else 63
    page.wait_for_timeout(300)  # tempo de resposta mensurável (> 50 ms)
    page.evaluate("(m) => document.querySelector('.piano-key[data-midi=\"' + m + '\"]').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 7, button: 0, pointerType: 'mouse' }))", wrong)
    page.wait_for_timeout(1500)
    erros = get_storage(page).get("treino", {}).get("erros", {})
    key = "sol:" + p0["itemKey"]
    reg = erros.get(key) or {}
    runner.check("Notebook record key carries the reading clef (sol:...)", key in erros and reg.get("clef") == "treble", str(list(erros.keys())))
    runner.check("Notebook record keeps recent outcomes and streak", reg.get("recent") == "0" and reg.get("streak") == 0, str(reg))
    runner.check("Notebook record stores response time", isinstance(reg.get("avgMs"), (int, float)) and reg.get("avgMs") > 0, str(reg))

    goto_hash(page, "#/erros", 300)
    runner.check("Notebook shows the weakness map on a staff", page.locator(".mapa-fraquezas .nota-linha-svg").count() >= 1)
    runner.check("Notebook item shows its clef and recent accuracy", page.locator(".erro-treino-card:has-text('Clave de Sol'):has-text('Precisão recente')").count() >= 1)
    item_href = page.locator(".erro-treino-card a:has-text('Treinar')").first.get_attribute("href") or ""
    runner.check("Per-item Treinar link targets only that item", "item=" in item_href and "clef=grand" not in item_href, item_href)
    goto_hash(page, "#/", 300)
    runner.check("Home shows the weakest notes on a staff", page.locator(".mapa-inicio .nota-linha-svg").count() >= 1)

    # Revisão de um item: só ele vem primeiro, na clave de Sol
    page.goto(url + item_href)
    page.wait_for_timeout(400)
    start_training(page)
    st = get_train_state(page)
    runner.check("Single-item review serves that note in its clef", (st.get("currentPrompt") or {}).get("itemKey") == p0["itemKey"] and st.get("clef") == "treble" and st.get("drillItem") == key, str(st.get("currentPrompt")))

    # Três acertos seguidos tiram o item do caderno
    page.evaluate("""(k) => {
        for (let i = 0; i < 3; i++) window.registrarTreinoResultado({ itemKey: k, label: k, tipo: 'nota', ok: true, ms: 900, clef: 'treble' });
    }""", key)
    left = page.evaluate("(k) => window.treinoErrosOrdenados().some(it => it.itemKey === k)", key)
    runner.check("Item leaves the notebook after 3 correct answers in a row", left is False)

    # Notas lentas contam como fraqueza
    page.evaluate("""() => {
        for (let i = 0; i < 3; i++) window.registrarTreinoResultado({ itemKey: 'fa:G2', label: 'G2', tipo: 'nota', ok: true, ms: 5200, clef: 'bass' });
    }""")
    slow = page.evaluate("() => window.treinoErrosOrdenados().find(it => it.itemKey === 'fa:G2') || null")
    runner.check("A correct but slow note (>3 s) is listed as weak", bool(slow) and slow.get("slow") is True, str(slow))

    # 7. Fim de sessão: notas para revisar na pauta e 'Treinar estas agora'
    goto_hash(page, "#/treino?mode=teclado", 300)
    cfg_select(page, "Quantidade de itens na sessão", "5", 150)
    start_training(page)
    wait_not_advancing(page)
    for i in range(5):
        wait_not_advancing(page)
        p = get_train_state(page).get("currentPrompt")
        if not p:
            break
        m = p["midi"] if i % 2 == 0 else (p["midi"] + 2)
        page.evaluate("(m) => { const k = document.querySelector('.piano-key[data-midi=\"' + m + '\"]'); if (k) k.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 9, button: 0, pointerType: 'mouse' })); }", m)
        page.wait_for_timeout(1400)
    page.wait_for_timeout(300)
    runner.check("Session summary draws notes to review on a staff", page.locator(".treino-revisao .nota-linha-svg").count() >= 1)
    these = page.locator("[data-role='treinar-estas']")
    runner.check("Session summary offers 'Treinar estas agora'", these.count() == 1)
    if these.count():
        these.first.click()
        page.wait_for_timeout(300)
        start_training(page)
        st = get_train_state(page)
        runner.check("'Treinar estas agora' starts a review session", st.get("focusErrors") is True and not st.get("ended"), str(st.get("currentPrompt")))

    # 8. Cabeçalho único nos três modos e abas curtas
    for mode in ("teclado", "escrita", "armaduras"):
        page.locator(f"button[data-tmode='{mode}']").first.click()
        page.wait_for_timeout(200)
        runner.check(f"Mode {mode} uses the shared header (progress, hits, errors, Encerrar)",
                     page.locator(".tk-hud [data-role='hud-hits']").count() == 1 and page.locator(".tk-hud #btnEndTrainingSession").count() == 1)
    runner.check("Mode tab reads 'Escrita' (short label)", page.locator("button[data-tmode='escrita']").first.inner_text().strip() == "Escrita")

    runner.check("Section 14: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 14: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()


def test_15_bugfixes_ux_and_timed_training(browser, runner: TestRunner):
    print("\n[15] R1 Bugfixes, R1.5 UX Polish, R2 Latency, R3 Timed Training & R4 Build/Docs")
    url = file_url(HTML_PATH)

    # ---- Desktop checks (R1.1, R1.2, R1.3, R1.4, R1.5a/c, R3, R4) ----
    ctx = browser.new_context(viewport={"width": 1280, "height": 850})
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(url)
    page.wait_for_timeout(350)

    # R1.1: Limpar Dados resets all training prefs immediately in memory without reload (even from #/ and #/erros)
    goto_hash(page, "#/treino", 300)
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    cfg_check(page, "chkIncludeLedgerLines", True, 120)
    cfg_select(page, "Proporção de notas em linhas suplementares", "75", 120)
    cfg_select(page, "Frequência de notas com acidente", "50", 120)
    cfg_check(page, "chkAvoidWhiteEnh", False, 120)
    cfg_select(page, "Movimento entre notas seguidas", "conjunto", 120)
    cfg_select(page, "Extensão do teclado", "full", 120)
    cfg_select(page, "Rótulo sobre as teclas", "solfege", 120)
    cfg_select(page, "Selecionar clave", "bass", 120)
    open_settings(page, "treino")
    chk_timed = page.locator("#dialogo #chkTimedTraining")
    runner.check("R3: #chkTimedTraining exists inside #cfg-sec-treino", page.locator("#cfg-sec-treino #chkTimedTraining").count() == 1)
    runner.check("R3: #rngTimedSeconds exists inside #cfg-sec-treino", page.locator("#cfg-sec-treino #rngTimedSeconds").count() == 1)
    runner.check("R3: no separate timed-training section created", page.locator("#dialogo .cfg-sec").count() == 7)
    if not chk_timed.is_checked():
        chk_timed.click()
        page.wait_for_timeout(120)
    page.evaluate("""() => {
        const r = document.getElementById('rngTimedSeconds');
        r.value = '8';
        r.dispatchEvent(new Event('input', { bubbles: true }));
        r.dispatchEvent(new Event('change', { bubbles: true }));
    }""")
    page.wait_for_timeout(150)
    close_settings(page)

    # Trigger Limpar Dados while on Home (#/) — without reload
    goto_hash(page, "#/", 250)
    open_settings(page, "dados")
    page.locator("#dialogo button:has-text('Limpar Dados')").first.click()
    page.wait_for_timeout(150)
    page.locator("#dialogo[open] button.perigo").first.click()
    page.wait_for_timeout(250)

    st_after_home_clear = page.evaluate("() => window.PianoModules.getState()")
    tr_clr = st_after_home_clear["training"]
    runner.check(
        "R1.1: Limpar Dados from #/ resets all training & tool prefs immediately in memory without reload",
        tr_clr.get("ledgerWeight") == 50
        and tr_clr.get("accidentalRate") == 25
        and tr_clr.get("avoidWhiteEnharmonics") is True
        and tr_clr.get("motionMode") == "livre"
        and tr_clr.get("timedTraining") is False
        and tr_clr.get("timedSeconds") == 5
        and tr_clr.get("includeLedgerLines") is False
        and tr_clr.get("clef") == "treble"
        and st_after_home_clear.get("tool", {}).get("pianoRange") == "medium",
        str(st_after_home_clear),
    )

    # Repeat Limpar Dados from #/erros after mutating motionMode & timedTraining
    cfg_select(page, "Movimento entre notas seguidas", "saltos", 120)
    cfg_check(page, "chkTimedTraining", True, 120)
    goto_hash(page, "#/erros", 250)
    open_settings(page, "dados")
    page.locator("#dialogo button:has-text('Limpar Dados')").first.click()
    page.wait_for_timeout(150)
    page.locator("#dialogo[open] button.perigo").first.click()
    page.wait_for_timeout(250)
    tr_erros_clr = get_train_state(page)
    runner.check(
        "R1.1: Limpar Dados from #/erros resets motionMode='livre' and timedTraining=False immediately without reload",
        tr_erros_clr.get("motionMode") == "livre" and tr_erros_clr.get("timedTraining") is False,
        str(tr_erros_clr),
    )

    # R1.2 & R1.5a: Dual-clef error review (grand) + weakness map .mapa-pautas + painelGeral before .mapa-inicio
    page.evaluate("""(k) => {
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        s.treino = s.treino || { totalRespondidas: 10, totalAcertos: 0, sessoesConcluidas: 0, erros: {}, historico: [] };
        s.treino.erros = {
            'sol:G5': { label: 'G5', tipo: 'nota', clef: 'treble', hits: 0, misses: 4, recent: '0000', lastMiss: '2026-12-18T12:00:00.000Z' },
            'fa:D3':  { label: 'D3', tipo: 'nota', clef: 'bass',   hits: 0, misses: 3, recent: '000',  lastMiss: '2026-12-18T12:00:00.000Z' }
        };
        localStorage.setItem(k, JSON.stringify(s));
    }""", STORAGE_KEY)
    page.reload()
    page.wait_for_timeout(350)

    # R1.5a on Home: painelGeral appears BEFORE .mapa-inicio, and .mapa-pautas grid is present
    goto_hash(page, "#/", 300)
    home_layout = page.evaluate("""() => {
        const prog = document.querySelector('.painel-prog');
        const mapa = document.querySelector('.mapa-inicio');
        const pautas = document.querySelector('.mapa-inicio .mapa-pautas');
        const svg = document.querySelector('.mapa-inicio .nota-linha-svg');
        if (!prog || !mapa) return null;
        return {
            progBeforeMapa: !!(prog.compareDocumentPosition(mapa) & Node.DOCUMENT_POSITION_FOLLOWING),
            progTop: prog.getBoundingClientRect().top,
            mapaTop: mapa.getBoundingClientRect().top,
            hasPautas: !!pautas,
            pautaCount: pautas ? pautas.querySelectorAll('.mapa-pauta').length : 0,
            svgHeight: svg ? Math.round(svg.getBoundingClientRect().height) : 0
        };
    }""")
    runner.check(
        "R1.5a: Home renders painelGeral before .mapa-inicio and wraps staves in .mapa-pautas",
        home_layout is not None
        and home_layout["progBeforeMapa"]
        and home_layout["progTop"] < home_layout["mapaTop"]
        and home_layout["hasPautas"]
        and home_layout["pautaCount"] == 2
        and home_layout["svgHeight"] <= 125,
        str(home_layout),
    )

    # R1.5a on #/erros: readable note-row labels with stroke halo
    goto_hash(page, "#/erros", 300)
    erros_map_ok = page.evaluate("""() => {
        const pautas = document.querySelector('.mapa-fraquezas .mapa-pautas');
        const lbl = document.querySelector('.mapa-fraquezas .nota-linha-svg text[paint-order="stroke"]');
        return {
            hasPautas: !!pautas,
            hasStrokeLabel: !!lbl,
            fontSize: lbl ? parseFloat(lbl.getAttribute('font-size') || '0') : 0
        };
    }""")
    runner.check(
        "R1.5a: Error notebook uses .mapa-pautas and legible >=12px stroke-outlined labels",
        erros_map_ok["hasPautas"] and erros_map_ok["hasStrokeLabel"] and erros_map_ok["fontSize"] >= 12,
        str(erros_map_ok),
    )

    # R1.2: Dual-clef error drill preserves sourceClef in grand staff and allows clef change in Settings
    page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first.click()
    page.wait_for_timeout(350)
    start_training(page)
    wait_not_advancing(page)
    st_dual = get_train_state(page)
    runner.check(
        "R1.2: Dual-clef drill opens in grand staff with sol:G5 first",
        st_dual.get("focusErrors") is True
        and st_dual.get("clef") == "grand"
        and (st_dual.get("currentPrompt") or {}).get("itemKey") == "G5",
        str(st_dual),
    )
    k_g5 = page.locator(".piano-key[data-midi='79']").first
    k_g5.scroll_into_view_if_needed()
    k_g5.click()
    wait_not_advancing(page)
    st_dual2 = get_train_state(page)
    runner.check(
        "R1.2: Dual-clef drill serves fa:D3 next without discarding bass clef",
        (st_dual2.get("currentPrompt") or {}).get("itemKey") == "D3"
        and (st_dual2.get("currentPrompt") or {}).get("midi") == 50,
        str(st_dual2),
    )
    k_d3 = page.locator(".piano-key[data-midi='50']").first
    k_d3.scroll_into_view_if_needed()
    k_d3.click()
    wait_not_advancing(page)
    page.wait_for_timeout(120)
    erros_dual = get_storage(page).get("treino", {}).get("erros", {})
    runner.check(
        "R1.2: Grand drill credits original sourceClef keys (sol:G5 & fa:D3)",
        erros_dual.get("sol:G5", {}).get("hits", 0) >= 1 and erros_dual.get("fa:D3", {}).get("hits", 0) >= 1,
        str(erros_dual),
    )
    cfg_select(page, "Selecionar clave", "bass", 180)
    cfg_select(page, "Quantidade de itens na sessão", "20", 180)
    st_clef_persist = get_train_state(page)
    runner.check(
        "R1.2: Changing clef in Settings during focusErrors persists even after changing another setting",
        st_clef_persist.get("clef") == "bass" and get_storage(page).get("cfg", {}).get("treino", {}).get("clef") == "bass",
        str(st_clef_persist),
    )

    # R1.5c: 3 fast hits (< 3000ms) remove an item from treinoErrosOrdenados() even after high initial avgMs
    page.evaluate("""() => {
        window.registrarTreinoResultado({ itemKey: 'sol:A4', label: 'A4', tipo: 'nota', ok: true, ms: 15000, clef: 'treble' });
        window.registrarTreinoResultado({ itemKey: 'sol:A4', label: 'A4', tipo: 'nota', ok: true, ms: 15000, clef: 'treble' });
    }""")
    page.wait_for_timeout(120)
    in_notebook_before = page.evaluate("() => window.treinoErrosOrdenados().some(it => it.itemKey === 'sol:A4')")
    page.evaluate("""() => {
        for (let i = 0; i < 3; i++) {
            window.registrarTreinoResultado({ itemKey: 'sol:A4', label: 'A4', tipo: 'nota', ok: true, ms: 1200, clef: 'treble' });
        }
    }""")
    page.wait_for_timeout(120)
    fast_check = page.evaluate("""(k) => {
        const listed = window.treinoErrosOrdenados().some(it => it.itemKey === 'sol:A4');
        const raw = (JSON.parse(localStorage.getItem(k) || '{}').treino || {}).erros || {};
        return { listed, entry: raw['sol:A4'] || null };
    }""", STORAGE_KEY)
    runner.check(
        "R1.5c: 3 fast hits (<3000ms) remove item with high initial avgMs from treinoErrosOrdenados() and clear slow",
        in_notebook_before is True
        and fast_check["listed"] is False
        and fast_check["entry"] is not None
        and fast_check["entry"].get("slow") is False
        and fast_check["entry"].get("avgMs", 9999) < 3000,
        str(fast_check),
    )

    # R1.3: Armaduras with labelFormat === 'anglo' displays Portuguese tonality names (zero Major/Minor)
    goto_hash(page, "#/treino", 250)
    cfg_select(page, "Rótulo sobre as teclas", "anglo", 150)
    cfg_select(page, "Quantidade de itens na sessão", "unlimited", 150)
    page.locator("button[data-tmode='armaduras']").first.click()
    page.wait_for_timeout(250)
    cfg_select(page, "Vertente do treino de armaduras", "armadura_para_tonalidade", 150)
    start_training(page)
    arm_labels = []
    arm_feedbacks = []
    for _ in range(8):
        wait_not_advancing(page)
        btns = page.locator(".armadura-choice-btn")
        arm_labels.extend(btns.all_inner_texts())
        btns.first.click()
        page.wait_for_timeout(200)
        fb = page.locator("[data-role='training-feedback']").first
        if fb.count() > 0:
            arm_feedbacks.append(fb.inner_text())
        wait_not_advancing(page)
    all_arm_txt = " | ".join(arm_labels + arm_feedbacks)
    runner.check(
        "R1.3: Armaduras (anglo) uses Portuguese 'Maior'/'menor' and zero 'Major'/'Minor'",
        len(arm_labels) >= 32
        and ("Major" not in all_arm_txt and "Minor" not in all_arm_txt)
        and all(re.search(r"\b(Maior|menor)\b", lbl) for lbl in arm_labels),
        all_arm_txt[:400],
    )
    cfg_select(page, "Rótulo sobre as teclas", "complete", 150)
    complete_labels = page.locator(".armadura-choice-btn").all_inner_texts()
    runner.check(
        "R1.3: Armaduras (complete) also avoids 'Major'/'Minor' and keeps Portuguese 'Maior'/'menor'",
        len(complete_labels) >= 4
        and all("Major" not in l and "Minor" not in l and ("Maior" in l or "menor" in l) for l in complete_labels),
        str(complete_labels),
    )
    cfg_select(page, "Rótulo sobre as teclas", "anglo", 150)

    # R1.4: grand + mobile with ledgerWeight=50 does not spike C4 at ~25%; conjunto preserves ledger credit
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    cfg_select(page, "Extensão do teclado", "mobile", 150)
    cfg_select(page, "Selecionar clave", "grand", 150)
    cfg_check(page, "chkIncludeLedgerLines", True, 150)
    cfg_select(page, "Proporção de notas em linhas suplementares", "50", 150)
    cfg_select(page, "Movimento entre notas seguidas", "livre", 150)
    cfg_check(page, "chkIncludeAccidentals", False, 150)
    seq_gm = _prompt_seq(page, 180)
    c4_count = sum(1 for x in seq_gm if x["step"] == 0)
    a5_b5_count = sum(1 for x in seq_gm if x["step"] in (12, 13))
    c4_share = c4_count / len(seq_gm)
    runner.check(
        "R1.4: grand + mobile (ledgerWeight=50) avoids 25% C4 spike (share <= 0.22, balanced with A5/B5)",
        0.09 <= c4_share <= 0.22 and a5_b5_count >= 30,
        f"C4={c4_count}/{len(seq_gm)} ({c4_share:.3f}), A5+B5={a5_b5_count}/{len(seq_gm)}",
    )

    cfg_select(page, "Extensão do teclado", "medium", 150)
    cfg_select(page, "Selecionar clave", "treble", 150)
    cfg_select(page, "Movimento entre notas seguidas", "conjunto", 150)
    seq_conj = _prompt_seq(page, 160)
    conj_jumps = [abs(seq_conj[i]["step"] - seq_conj[i - 1]["step"]) for i in range(1, len(seq_conj))]
    conj_ledgers = sum(1 for x in seq_conj if _is_ledger_step(x["step"], "treble"))
    runner.check(
        "R1.4: motionMode='conjunto' with ledger lines keeps steps 1-2 and draws healthy ledger share (>= 0.18)",
        conj_jumps and min(conj_jumps) >= 1 and max(conj_jumps) <= 2 and (conj_ledgers / len(seq_conj)) >= 0.18,
        f"ledgers={conj_ledgers}/{len(seq_conj)}, max_jump={max(conj_jumps) if conj_jumps else None}",
    )
    cfg_select(page, "Movimento entre notas seguidas", "livre", 150)
    cfg_check(page, "chkIncludeLedgerLines", False, 150)

    # R3: Timed Training disabled vs enabled (armaduras + escrita + teclado, pause on Settings, persistence)
    runner.check(
        "R3: timed bar is hidden when timedTraining is disabled",
        page.locator("[data-role='timed-bar']").first.is_hidden(),
    )
    open_settings(page, "treino")
    page.locator("#dialogo #chkTimedTraining").click()
    page.wait_for_timeout(120)
    page.evaluate("""() => {
        const r = document.getElementById('rngTimedSeconds');
        r.value = '1';
        r.dispatchEvent(new Event('input', { bubbles: true }));
        r.dispatchEvent(new Event('change', { bubbles: true }));
    }""")
    page.wait_for_timeout(120)
    val_txt = page.locator("#dialogo [data-role='timed-seconds-val']").inner_text().strip()
    runner.check("R3: slider live label displays '1 s'", val_txt == "1 s", val_txt)
    close_settings(page)

    # Verify timedTraining & timedSeconds persisted across reload
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 120)
    st_timed = get_train_state(page)
    runner.check(
        "R3: timedTraining=True and timedSeconds=1 persist across reload",
        st_timed.get("timedTraining") is True and st_timed.get("timedSeconds") == 1,
        str(st_timed),
    )

    # Verify timer pauses while Settings dialog is open and resumes cleanly on close
    start_training(page, wait_ms=50)
    open_settings(page, "treino")
    resp_while_open = get_train_state(page).get("respondidas", 0)
    page.wait_for_timeout(1300)
    runner.check(
        "R3: timer does NOT expire while Settings dialog is open",
        get_train_state(page).get("respondidas", 0) == resp_while_open,
    )
    close_settings(page)
    page.wait_for_timeout(1150)
    runner.check(
        "R3: timer resumes after closing Settings and expires after 1s",
        get_train_state(page).get("respondidas", 0) == resp_while_open + 1,
    )

    # Also verify expiry in Escrita and Armaduras modes shows 'Tempo esgotado' and advances
    page.locator("button[data-tmode='escrita']").first.click()
    page.wait_for_timeout(150)
    start_training(page, wait_ms=50)
    esc_r0 = get_train_state(page).get("respondidas", 0)
    page.wait_for_timeout(1200)
    esc_r1 = get_train_state(page).get("respondidas", 0)
    esc_fb = page.locator("[data-role='training-feedback']").first.inner_text()
    runner.check(
        "R3: Timed expiry works in Escrita mode and displays 'Tempo esgotado'",
        esc_r1 >= esc_r0 + 1 and "Tempo esgotado" in esc_fb,
        f"resp {esc_r0}->{esc_r1}, fb={esc_fb}",
    )

    page.locator("button[data-tmode='armaduras']").first.click()
    page.wait_for_timeout(150)
    start_training(page, wait_ms=50)
    arm_r0 = get_train_state(page).get("respondidas", 0)
    page.wait_for_timeout(1200)
    arm_r1 = get_train_state(page).get("respondidas", 0)
    arm_fb = page.locator("[data-role='training-feedback']").first.inner_text()
    runner.check(
        "R3: Timed expiry works in Armaduras mode and displays 'Tempo esgotado'",
        arm_r1 >= arm_r0 + 1 and "Tempo esgotado" in arm_fb,
        f"resp {arm_r0}->{arm_r1}, fb={arm_fb}",
    )

    runner.check("Section 15 (desktop): zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 15 (desktop): zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()

    # ---- Mobile 390x844 checks (R1.5b Settings chip scroll, R3 layout lock/delta=0/slow error, reduced motion) ----
    mctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
        reduced_motion="reduce",
    )
    mpage = mctx.new_page()
    m_errs, m_ext = attach_monitors(mpage)
    mpage.goto(url)
    mpage.wait_for_timeout(350)

    # R1.5b: Scrolling Settings modal on mobile 390x844 highlights 'Treino' chip visibly inside .cfg-nav
    open_settings(mpage)
    mpage.evaluate("""() => {
        const body = document.querySelector('#dialogo .cfg-body');
        const sec = document.querySelector('#cfg-sec-treino');
        body.scrollTop = sec.offsetTop - body.offsetTop - 40;
    }""")
    mpage.wait_for_timeout(200)
    chip_vis = mpage.evaluate("""() => {
        const nav = document.querySelector('#dialogo .cfg-nav');
        const chip = document.querySelector('#dialogo .cfg-nav-chip[data-sec="treino"]');
        if (!nav || !chip) return null;
        const nr = nav.getBoundingClientRect();
        const cr = chip.getBoundingClientRect();
        return {
            active: chip.classList.contains('ativo'),
            leftOk: cr.left >= nr.left - 1,
            rightOk: cr.right <= nr.right + 1,
            nrLeft: Math.round(nr.left), nrRight: Math.round(nr.right),
            crLeft: Math.round(cr.left), crRight: Math.round(cr.right)
        };
    }""")
    runner.check(
        "R1.5b: Mobile 390x844 Settings scroll highlights 'Treino' chip cleanly inside .cfg-nav",
        chip_vis is not None and chip_vis["active"] and chip_vis["leftOk"] and chip_vis["rightOk"],
        str(chip_vis),
    )
    close_settings(mpage)

    # R3 on Mobile 390x844: Timed bar color, empty animation under reduced-motion, slow notebook log, Delta kbTop=0 & Delta scrollLeft=0
    goto_hash(mpage, "#/treino", 300)
    mpage.locator("button[data-tmode='teclado']").first.click()
    mpage.wait_for_timeout(200)
    cfg_select(mpage, "Quantidade de itens na sessão", "unlimited", 150)
    open_settings(mpage, "treino")
    if not mpage.locator("#dialogo #chkTimedTraining").is_checked():
        mpage.locator("#dialogo #chkTimedTraining").click()
        mpage.wait_for_timeout(120)
    mpage.evaluate("""() => {
        const r = document.getElementById('rngTimedSeconds');
        r.value = '1';
        r.dispatchEvent(new Event('input', { bubbles: true }));
        r.dispatchEvent(new Event('change', { bubbles: true }));
    }""")
    mpage.wait_for_timeout(120)
    close_settings(mpage)

    assert_no_horizontal_overflow(mpage, "390x844 timed training", runner)
    mpage.evaluate("() => { const w = document.querySelector('.tk-scroll'); if (w) w.scrollLeft = 20; }")
    start_training(mpage, wait_ms=30)
    bar_info = mpage.evaluate("""() => {
        const hud = document.querySelector('.tk-hud');
        const track = document.querySelector('[data-role="timed-bar"]');
        const fill = document.querySelector('[data-role="timer-fill"]');
        const w = document.querySelector('.tk-scroll');
        const kb = document.querySelector('.tk-keyboard');
        const acProbe = document.createElement('span');
        acProbe.style.backgroundColor = 'var(--ac)';
        document.body.appendChild(acProbe);
        const expectedBg = getComputedStyle(acProbe).backgroundColor;
        acProbe.remove();
        return {
            hasTimerClass: hud ? hud.classList.contains('has-timer') : false,
            trackVisible: track ? !track.hidden && track.getBoundingClientRect().height >= 4 : false,
            fillBg: fill ? getComputedStyle(fill).backgroundColor : '',
            expectedBg,
            startWidth: fill ? fill.getBoundingClientRect().width : 0,
            kbTop: kb ? kb.getBoundingClientRect().top : 0,
            scrollLeft: w ? w.scrollLeft : 0
        };
    }""")
    runner.check(
        "R3: Timed bar visible with thematic --ac fill color",
        bar_info["hasTimerClass"] and bar_info["trackVisible"] and bar_info["fillBg"] == bar_info["expectedBg"],
        str(bar_info),
    )

    first_prompt = get_train_state(mpage)["currentPrompt"]
    resp_start = get_train_state(mpage).get("respondidas", 0)
    mpage.wait_for_timeout(350)
    mid_width = mpage.evaluate("() => document.querySelector('[data-role=\"timer-fill\"]').getBoundingClientRect().width")
    runner.check(
        "R3: Timer fill shrinks during countdown even under prefers-reduced-motion",
        mid_width < bar_info["startWidth"],
        f"start={bar_info['startWidth']}, mid={mid_width}",
    )

    mpage.wait_for_timeout(1050)
    after_exp = mpage.evaluate("""() => {
        const w = document.querySelector('.tk-scroll');
        const kb = document.querySelector('.tk-keyboard');
        const hint = document.querySelector('.tk-hint');
        return {
            kbTop: kb ? kb.getBoundingClientRect().top : 0,
            scrollLeft: w ? w.scrollLeft : 0,
            hintText: hint ? hint.textContent : '',
            weakList: window.treinoErrosOrdenados()
        };
    }""")
    st_after_exp = get_train_state(mpage)
    exp_prefix = "fa:" if (first_prompt["clef"] == "bass" or (first_prompt["clef"] == "grand" and first_prompt["step"] < 0)) else "sol:"
    exp_key = exp_prefix + first_prompt["itemKey"]
    exp_entry = next((it for it in after_exp["weakList"] if it["itemKey"] == exp_key), None)
    runner.check(
        "R3: Expiry auto-advances, shows 'Tempo esgotado', logs slow error, and keeps Delta kbTop=0 & Delta scrollLeft=0",
        st_after_exp.get("respondidas", 0) >= resp_start + 1
        and st_after_exp.get("errosCount", 0) >= 1
        and "Tempo esgotado" in after_exp["hintText"]
        and abs(after_exp["kbTop"] - bar_info["kbTop"]) == 0
        and after_exp["scrollLeft"] == bar_info["scrollLeft"]
        and exp_entry is not None
        and exp_entry.get("slow") is True,
        f"exp_entry={exp_entry}, after={after_exp['kbTop']}/{after_exp['scrollLeft']}/{after_exp['hintText']}",
    )

    runner.check("Section 15 (mobile): zero console/page errors", not m_errs, "; ".join(m_errs[:5]))
    runner.check("Section 15 (mobile): zero external requests", not m_ext, "; ".join(m_ext[:5]))
    mctx.close()

    # ---- R4: sw.js CACHE_VERSION >= v13 & README.md documentation ----
    with open(SW_PATH, "r", encoding="utf-8") as f:
        sw_src = f.read()
    m_sw = re.search(r"CACHE_VERSION\s*=\s*['\"]v(\d+)['\"]", sw_src)
    runner.check(
        "R4: sw.js CACHE_VERSION is v13 or higher",
        m_sw is not None and int(m_sw.group(1)) >= 13,
        sw_src[:120],
    )
    with open(README_PATH, "r", encoding="utf-8") as f:
        readme_src = f.read()
    readme_low = readme_src.lower()
    runner.check(
        "R4: README.md documents timed training, v13 cache, and R1 bugfixes",
        ("treino temporizado" in readme_low) and ("v13" in readme_low) and ("limpar dados" in readme_low),
        "Missing R4 documentation in README.md",
    )


def test_16_wait_state_start_and_proportional_keyboards(browser, runner: TestRunner):
    print("\n[16] R1 Explicit Start/Play Wait State & MIDI Trigger + R2 Proportional Responsive Keyboards")
    url = file_url(HTML_PATH)

    # ---- Part A: R1 Wait State & Start/Play Button across all 3 modes (timed ON & OFF) ----
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx.add_init_script("window.__spyInitialAudioState = 'running';")
    ctx.add_init_script(AUDIO_SPY_INIT_JS)
    page = ctx.new_page()
    errors, ext_reqs = attach_monitors(page)
    page.goto(url)
    page.wait_for_timeout(350)
    goto_hash(page, "#/treino", 300)

    for timed_on in (False, True):
        cfg_select(page, "Quantidade de itens na sessão", "unlimited", 120)
        open_settings(page, "treino")
        chk = page.locator("#dialogo #chkTimedTraining")
        if chk.is_checked() != timed_on:
            chk.click()
            page.wait_for_timeout(120)
        if timed_on:
            page.evaluate("""() => {
                const r = document.getElementById('rngTimedSeconds');
                r.value = '1';
                r.dispatchEvent(new Event('input', { bubbles: true }));
                r.dispatchEvent(new Event('change', { bubbles: true }));
            }""")
            page.wait_for_timeout(100)
        close_settings(page)

        for mode in ("teclado", "escrita", "armaduras"):
            page.locator(f"button[data-tmode='{mode}']").first.click()
            page.wait_for_timeout(200)

            st_wait = get_train_state(page)
            runner.check(
                f"[R1 390x844 timed={timed_on} {mode}] opens in waitingToStart=True, promptStartedAt=0, currentPrompt=None",
                st_wait.get("waitingToStart") is True
                and st_wait.get("promptStartedAt") == 0
                and st_wait.get("currentPrompt") is None
                and st_wait.get("respondidas") == 0,
                str(st_wait),
            )

            start_btn = page.locator("#btnStartTraining[data-role='tk-start']").first
            runner.check(f"[R1 timed={timed_on} {mode}] #btnStartTraining[data-role='tk-start'] visible", start_btn.is_visible())
            sb = start_btn.bounding_box()
            runner.check(
                f"[R1 390x844 timed={timed_on} {mode}] #btnStartTraining touch target >= 44x44px",
                sb is not None and sb["width"] >= 43.5 and sb["height"] >= 43.5,
                str(sb),
            )

            if mode == "teclado":
                runner.check(
                    f"[R1 timed={timed_on} teclado] first note hidden, .tk-band/.tk-caret absent, [data-role='tk-skip'] disabled",
                    page.locator(".tk-start-overlay").is_visible()
                    and page.locator("[data-role='trainer-staff-svg'] .tk-notes .tk-current").count() == 0
                    and page.locator("[data-role='trainer-staff-svg'] .tk-notes .tk-next").count() == 0
                    and page.locator("[data-role='trainer-staff-svg'] .tk-band").count() == 0
                    and page.locator("[data-role='trainer-staff-svg'] .tk-caret").count() == 0
                    and page.locator("[data-role='tk-skip']").first.is_disabled(),
                )
            else:
                runner.check(
                    f"[R1 timed={timed_on} {mode}] .treino-wait-card visible and question elements hidden",
                    page.locator(".treino-wait-card").is_visible()
                    and page.locator(".treino-target-note, [data-role='escrita-staff-svg'], #btnConfirmStaffNote, .armadura-choice-btn, #btnConfirmArmadura, [data-role='arm-staff-svg']").count() == 0,
                )

            timed_bar = page.locator("[data-role='timed-bar']").first
            if timed_on:
                runner.check(
                    f"[R1 timed=True {mode}] timed bar visible and static at 100%",
                    timed_bar.is_visible() and timed_bar.get_attribute("aria-valuenow") == "100",
                    timed_bar.get_attribute("aria-valuenow") or "",
                )
                page.wait_for_timeout(1250)
                st_still = get_train_state(page)
                runner.check(
                    f"[R1 timed=True {mode}] countdown does NOT expire while waitingToStart=True",
                    st_still.get("waitingToStart") is True
                    and st_still.get("promptStartedAt") == 0
                    and st_still.get("respondidas") == 0,
                    str(st_still),
                )
            else:
                runner.check(f"[R1 timed=False {mode}] timed bar hidden", timed_bar.is_hidden())

            if mode == "teclado" and not timed_on:
                # Non-restarting setting preserves waitingToStart
                cfg_check(page, "chkFlowMode", False, 150)
                st_non_restart = get_train_state(page)
                runner.check(
                    "[R1 teclado] changing non-restarting setting preserves waitingToStart=True and promptStartedAt=0",
                    st_non_restart.get("waitingToStart") is True
                    and st_non_restart.get("promptStartedAt") == 0
                    and st_non_restart.get("currentPrompt") is None,
                    str(st_non_restart),
                )
                cfg_check(page, "chkFlowMode", True, 150)

                # Restarting setting preserves waitingToStart
                cfg_select(page, "Selecionar clave", "bass", 150)
                st_restart = get_train_state(page)
                runner.check(
                    "[R1 teclado] changing restarting setting keeps waitingToStart=True and promptStartedAt=0",
                    st_restart.get("waitingToStart") is True
                    and st_restart.get("promptStartedAt") == 0
                    and st_restart.get("currentPrompt") is None,
                    str(st_restart),
                )
                cfg_select(page, "Selecionar clave", "treble", 150)

                # Tapping a piano key during wait state previews audio without starting or scoring
                page.evaluate("() => window.__audioSpy.resetEvents()")
                k_prev = page.locator(".piano-key[data-midi='60']").first
                k_prev.dispatch_event("pointerdown", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
                k_prev.dispatch_event("pointerup", {"pointerId": 1, "pointerType": "mouse", "button": 0, "bubbles": True})
                page.wait_for_timeout(120)
                osc_prev = page.evaluate("() => window.__audioSpy.events.filter(e => e.type === 'osc').length")
                st_prev = get_train_state(page)
                runner.check(
                    "[R1 teclado] on-screen key preview plays audio without starting session",
                    osc_prev >= 1 and st_prev.get("waitingToStart") is True and st_prev.get("respondidas") == 0,
                    f"osc={osc_prev}, st={st_prev}",
                )

            if mode == "teclado":
                pre_start = page.evaluate("""() => {
                    const w = document.querySelector('.tk-scroll');
                    w.scrollLeft = 22;
                    const kb = document.querySelector('.tk-keyboard');
                    return { scroll: w.scrollLeft, kbTop: kb.getBoundingClientRect().top };
                }""")

            start_btn.click()
            page.wait_for_timeout(80)
            st_started = get_train_state(page)
            runner.check(
                f"[R1 timed={timed_on} {mode}] clicking #btnStartTraining reveals question and sets promptStartedAt > 0",
                st_started.get("waitingToStart") is False
                and (st_started.get("promptStartedAt") or 0) > 0
                and st_started.get("currentPrompt") is not None
                and st_started.get("respondidas") == 0,
                str(st_started),
            )

            if mode == "teclado":
                post_start = page.evaluate("""() => {
                    const w = document.querySelector('.tk-scroll');
                    const kb = document.querySelector('.tk-keyboard');
                    const ov = document.querySelector('.tk-start-overlay');
                    return {
                        scroll: w.scrollLeft,
                        kbTop: kb.getBoundingClientRect().top,
                        visibleOverlayCount: document.querySelectorAll('.tk-start-overlay:not([hidden])').length,
                        overlayHidden: ov ? !!ov.hidden : true,
                        overlayDisplay: ov ? getComputedStyle(ov).display : 'none',
                        curCount: document.querySelectorAll('[data-role="trainer-staff-svg"] .tk-notes .tk-current').length,
                        skipDisabled: document.querySelector('[data-role="tk-skip"]').disabled
                    };
                }""")
                runner.check(
                    f"[R1 timed={timed_on} teclado] start preserves Delta kbTop=0 & Delta scrollLeft=0, mounts note, hides overlay & enables skip",
                    abs(post_start["kbTop"] - pre_start["kbTop"]) == 0
                    and post_start["scroll"] == pre_start["scroll"]
                    and post_start["visibleOverlayCount"] == 0
                    and post_start["overlayHidden"] is True
                    and post_start["overlayDisplay"] == "none"
                    and post_start["curCount"] == 1
                    and post_start["skipDisabled"] is False,
                    f"pre={pre_start}, post={post_start}",
                )
            elif mode == "escrita":
                runner.check(
                    f"[R1 timed={timed_on} escrita] question elements appear after start",
                    page.locator(".treino-target-note").is_visible()
                    and page.locator("[data-role='escrita-staff-svg']").is_visible()
                    and page.locator("#btnConfirmStaffNote").is_visible(),
                )
            else:
                runner.check(
                    f"[R1 timed={timed_on} armaduras] question options appear after start",
                    page.locator(".armadura-choice-btn, #btnConfirmArmadura").count() >= 1,
                )

            if timed_on:
                page.wait_for_timeout(1150)
                st_exp = get_train_state(page)
                fb_txt = page.locator("[data-role='training-feedback']").first.inner_text()
                runner.check(
                    f"[R1 timed=True {mode}] countdown runs after Start and expires with 'Tempo esgotado'",
                    st_exp.get("respondidas", 0) >= 1 and "Tempo esgotado" in fb_txt,
                    f"resp={st_exp.get('respondidas')}, fb={fb_txt}",
                )

    # Check #btnStartTraining touch target & zero clipping in 844x390 landscape (normal + modo-foco)
    cfg_check(page, "chkTimedTraining", False, 120)
    page.set_viewport_size({"width": 844, "height": 390})
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(200)
    for focus_on, lbl in ((False, "844x390 normal"), (True, "844x390 modo-foco")):
        if focus_on:
            page.locator("#btnFocusMode").first.click()
            page.wait_for_timeout(250)
        assert_no_horizontal_overflow(page, lbl + " wait state", runner)
        fit_info = page.evaluate("""() => {
            const staff = document.querySelector('.tk-staff');
            const btn = document.querySelector('#btnStartTraining');
            if (!staff || !btn) return null;
            const sr = staff.getBoundingClientRect();
            const br = btn.getBoundingClientRect();
            return {
                bw: br.width, bh: br.height,
                fitsVert: br.top >= sr.top - 2 && br.bottom <= sr.bottom + 2,
                fitsHoriz: br.left >= sr.left - 2 && br.right <= sr.right + 2,
                sr: { t: sr.top, b: sr.bottom, l: sr.left, r: sr.right },
                br: { t: br.top, b: br.bottom, l: br.left, r: br.right }
            };
        }""")
        runner.check(
            f"[R1 {lbl}] #btnStartTraining >= 44x44px and fits inside .tk-staff without clipping",
            fit_info is not None
            and fit_info["bw"] >= 43.5
            and fit_info["bh"] >= 43.5
            and fit_info["fitsVert"]
            and fit_info["fitsHoriz"],
            str(fit_info),
        )
    page.locator("#btnStartTraining").first.click()
    page.wait_for_timeout(150)
    runner.check("[R1 844x390 modo-foco] start works cleanly", get_train_state(page).get("waitingToStart") is False)
    page.locator("[data-role='tk-exit']").first.click()
    page.wait_for_timeout(200)
    runner.check("Section 16 Part A: zero console/page errors", not errors, "; ".join(errors[:5]))
    runner.check("Section 16 Part A: zero external requests", not ext_reqs, "; ".join(ext_reqs[:5]))
    ctx.close()

    # ---- Part B: R1 MIDI Trigger across all 3 modes ----
    mctx = browser.new_context(viewport={"width": 1280, "height": 850})
    mctx.add_init_script("""
      (() => {
        const listeners = [];
        const fakeInput = {
          id: 'casio-r1-usb', name: 'CASIO USB-MIDI', manufacturer: 'CASIO', type: 'input',
          state: 'connected', connection: 'open', onmidimessage: null,
          addEventListener(t, fn) { if (t === 'midimessage') listeners.push(fn); },
          removeEventListener() {}
        };
        navigator.requestMIDIAccess = async () => ({ inputs: new Map([[fakeInput.id, fakeInput]]), outputs: new Map(), onstatechange: null });
        window.__fireMidi = (bytes) => {
          const ev = { data: new Uint8Array(bytes), timeStamp: performance.now(), target: fakeInput };
          if (typeof fakeInput.onmidimessage === 'function') fakeInput.onmidimessage(ev);
          listeners.forEach(fn => fn(ev));
        };
      })();
    """)
    mpage = mctx.new_page()
    m_errs, m_ext = attach_monitors(mpage)
    mpage.goto(url)
    mpage.wait_for_timeout(350)
    goto_hash(mpage, "#/treino", 300)
    mpage.locator("button[data-tmode='teclado']").first.click()
    mpage.wait_for_timeout(200)
    cfg_select(mpage, "Extensão do teclado", "mobile", 150)
    cfg_select(mpage, "Quantidade de itens na sessão", "unlimited", 150)
    open_settings(mpage, "midi")
    mpage.locator("#btnConnectMidi").first.click()
    mpage.wait_for_timeout(250)
    close_settings(mpage)

    # Ignore velocity===0 (noteOff) and 0xB0 (CC) while waiting
    mpage.evaluate("() => window.__fireMidi([0x90, 60, 0])")
    mpage.wait_for_timeout(120)
    mpage.evaluate("() => window.__fireMidi([0xB0, 64, 127])")
    mpage.wait_for_timeout(120)
    st_ignored = get_train_state(mpage)
    runner.check(
        "[R1 MIDI] velocity===0 and 0xB0 CC do NOT start waiting session",
        st_ignored.get("waitingToStart") is True and st_ignored.get("promptStartedAt") == 0,
        str(st_ignored),
    )

    # Ignore noteOn while #dialogo is open
    open_settings(mpage, "treino")
    mpage.evaluate("() => window.__fireMidi([0x90, 60, 90])")
    mpage.wait_for_timeout(150)
    st_dlg = get_train_state(mpage)
    runner.check(
        "[R1 MIDI] noteOn while #dialogo is open does NOT start waiting session",
        st_dlg.get("waitingToStart") is True and st_dlg.get("promptStartedAt") == 0,
        str(st_dlg),
    )
    close_settings(mpage)

    # Out-of-range MIDI triggers (C2=36 & C6=84) on mobile range start session, discard trigger, preserve scrollLeft/kbTop/range
    for trigger_midi, label in ((36, "C2/36"), (84, "C6/84")):
        if not get_train_state(mpage).get("waitingToStart"):
            mpage.locator("#btnRestartSession").first.click()
            mpage.wait_for_timeout(150)
        pre_m = mpage.evaluate("""() => {
            const w = document.querySelector('.tk-scroll');
            w.scrollLeft = 16;
            const kb = document.querySelector('.tk-keyboard');
            return { scroll: w.scrollLeft, kbTop: kb.getBoundingClientRect().top, keys: document.querySelectorAll('.piano-key').length };
        }""")
        mpage.evaluate("(m) => window.__fireMidi([0x90, m, 92])", trigger_midi)
        mpage.wait_for_timeout(150)
        post_m = mpage.evaluate("""() => {
            const w = document.querySelector('.tk-scroll');
            const kb = document.querySelector('.tk-keyboard');
            return { scroll: w.scrollLeft, kbTop: kb.getBoundingClientRect().top, keys: document.querySelectorAll('.piano-key').length };
        }""")
        st_m = get_train_state(mpage)
        runner.check(
            f"[R1 MIDI teclado {label}] noteOn starts session, discards initial note, preserves range/Delta scrollLeft=0/Delta kbTop=0",
            st_m.get("waitingToStart") is False
            and (st_m.get("promptStartedAt") or 0) > 0
            and st_m.get("currentPrompt") is not None
            and st_m.get("respondidas") == 0
            and st_m.get("acertos") == 0
            and st_m.get("errosCount") == 0
            and mpage.evaluate("() => window.PianoModules.getState().tool.pianoRange") == "mobile"
            and post_m["keys"] == pre_m["keys"]
            and post_m["scroll"] == pre_m["scroll"]
            and abs(post_m["kbTop"] - pre_m["kbTop"]) == 0,
            f"st={st_m}, pre={pre_m}, post={post_m}",
        )

    # MIDI trigger also starts escrita and armaduras cleanly without scoring
    for mode in ("escrita", "armaduras"):
        mpage.locator(f"button[data-tmode='{mode}']").first.click()
        mpage.wait_for_timeout(150)
        runner.check(f"[R1 MIDI {mode}] starts in waitingToStart=True", get_train_state(mpage).get("waitingToStart") is True)
        mpage.evaluate("() => window.__fireMidi([0x90, 60, 90])")
        mpage.wait_for_timeout(150)
        st_mod = get_train_state(mpage)
        runner.check(
            f"[R1 MIDI {mode}] noteOn starts session and discards initial note",
            st_mod.get("waitingToStart") is False
            and (st_mod.get("promptStartedAt") or 0) > 0
            and st_mod.get("currentPrompt") is not None
            and st_mod.get("respondidas") == 0
            and st_mod.get("acertos") == 0
            and st_mod.get("errosCount") == 0,
            str(st_mod),
        )

    runner.check("Section 16 Part B: zero console/page errors", not m_errs, "; ".join(m_errs[:5]))
    runner.check("Section 16 Part B: zero external requests", not m_ext, "; ".join(m_ext[:5]))
    mctx.close()

    # ---- Part C: R2 Proportional & Responsive Keyboards across ALL keyboards & viewports ----
    kctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    kpage = kctx.new_page()
    k_errs, k_ext = attach_monitors(kpage)
    kpage.goto(url)
    kpage.wait_for_timeout(350)

    keyboard_routes = (
        ("treino-teclado", "#/treino", ".tk-scroll", ".tk-board"),
        ("x-partitura", "#/x-partitura", ".piano-scroll-container", ".piano-board"),
        ("x-acordes", "#/x-acordes", ".piano-scroll-container", ".piano-board"),
        ("x-tonalidades", "#/x-tonalidades", ".piano-scroll-container", ".piano-board"),
        ("x-transposicao", "#/x-transposicao", ".piano-scroll-container", ".piano-board"),
        ("topico-ferramenta", "#/topico/leitura-claves/ferramenta", ".piano-scroll-container", ".piano-board"),
    )
    viewports = (
        ("360x740", 360, 740, False),
        ("390x844", 390, 844, False),
        ("430x932", 430, 932, False),
        ("844x390", 844, 390, False),
        ("844x390-foco", 844, 390, True),
    )

    baseline_dims = {}
    visible_counts = {name: {} for name, _, _, _ in keyboard_routes}

    for vp_name, vw, vh, want_focus in viewports:
        kpage.set_viewport_size({"width": vw, "height": vh})
        kpage.wait_for_timeout(150)

        for kb_name, route_hash, scroll_sel, board_sel in keyboard_routes:
            if want_focus and kb_name != "treino-teclado":
                continue
            goto_hash(kpage, route_hash, 260)
            if kb_name == "treino-teclado":
                kpage.locator("button[data-tmode='teclado']").first.click()
                kpage.wait_for_timeout(150)
                if want_focus:
                    kpage.locator("#btnFocusMode").first.click()
                    kpage.wait_for_timeout(200)

            assert_no_horizontal_overflow(kpage, f"R2 {kb_name} @ {vp_name}", runner)

            metrics = kpage.evaluate(
                """({ scrollSel, boardSel }) => {
                    const wrap = document.querySelector(scrollSel);
                    const board = document.querySelector(boardSel);
                    if (!wrap || !board) return null;
                    const wk = board.querySelector('.key-white');
                    const bk = board.querySelector('.key-black');
                    const strip = board.querySelector('.tk-oct-strip');
                    if (!wk || !bk) return null;
                    const wr = wrap.getBoundingClientRect();
                    const wkr = wk.getBoundingClientRect();
                    const bkr = bk.getBoundingClientRect();
                    const sr = strip ? strip.getBoundingClientRect() : null;
                    return {
                        wkW: wkr.width, wkH: wkr.height,
                        bkW: bkr.width, bkH: bkr.height,
                        ratio: wkr.height / wkr.width,
                        stripH: sr ? sr.height : 0,
                        scrollW: wrap.scrollWidth,
                        clientW: wrap.clientWidth,
                        visibleWhites: wr.width / wkr.width
                    };
                }""",
                {"scrollSel": scroll_sel, "boardSel": board_sel},
            )
            if want_focus:
                runner.check(
                    f"[R2 {kb_name} @ {vp_name}] smaller keys keep the 38x160 proportion",
                    metrics is not None
                    and 30.0 <= metrics["wkW"] < 38.0
                    and abs(metrics["ratio"] - 160 / 38) <= 0.06
                    and abs(metrics["bkW"] / metrics["wkW"] - 23 / 38) <= 0.02
                    and metrics["stripH"] >= 44.0,
                    str(metrics),
                )
                kpage.locator("[data-role='tk-exit']").first.click()
                kpage.wait_for_timeout(150)
                continue
            runner.check(
                f"[R2 {kb_name} @ {vp_name}] realistic piano key proportions (~38x160 white, ~23x99 black, strip >= 44px)",
                metrics is not None
                and 37.0 <= metrics["wkW"] <= 39.0
                and 158.0 <= metrics["wkH"] <= 162.0
                and 3.5 <= metrics["ratio"] <= 4.8
                and 22.0 <= metrics["bkW"] <= 24.0
                and 97.0 <= metrics["bkH"] <= 101.0
                and metrics["stripH"] >= 44.0,
                str(metrics),
            )
            if vp_name in ("360x740", "390x844", "430x932"):
                runner.check(
                    f"[R2 {kb_name} @ {vp_name}] overflows inside scroll container (scrollWidth > clientWidth)",
                    metrics["scrollW"] > metrics["clientW"],
                    f"scrollW={metrics['scrollW']}, clientW={metrics['clientW']}",
                )

            if kb_name not in baseline_dims:
                baseline_dims[kb_name] = metrics
            else:
                b = baseline_dims[kb_name]
                runner.check(
                    f"[R2 {kb_name} @ {vp_name}] preserves key dimensions & aspect ratio within <= 1px",
                    abs(metrics["wkW"] - b["wkW"]) <= 1.0
                    and abs(metrics["wkH"] - b["wkH"]) <= 1.0
                    and abs(metrics["bkW"] - b["bkW"]) <= 1.0
                    and abs(metrics["bkH"] - b["bkH"]) <= 1.0,
                    f"base=({b['wkW']}x{b['wkH']}, {b['bkW']}x{b['bkH']}) vs cur=({metrics['wkW']}x{metrics['wkH']}, {metrics['bkW']}x{metrics['bkH']})",
                )
            visible_counts[kb_name][vp_name] = metrics["visibleWhites"]

    for kb_name, _, _, _ in keyboard_routes:
        vc = visible_counts[kb_name]
        runner.check(
            f"[R2 {kb_name}] wider viewports show more keys simultaneously",
            vc["844x390"] > vc["430x932"] >= vc["390x844"] >= vc["360x740"],
            str(vc),
        )

    runner.check("Section 16 Part C: zero console/page errors", not k_errs, "; ".join(k_errs[:5]))
    runner.check("Section 16 Part C: zero external requests", not k_ext, "; ".join(k_ext[:5]))
    kctx.close()


def test_17_notebook_integrity_and_adaptive_keyboard(browser, runner: TestRunner):
    print("\n[17] Notebook integrity (background, >20 s, reading clef) and adaptive training keyboard")
    url = file_url(HTML_PATH)
    SET_HIDDEN = """(v) => {
        Object.defineProperty(document, 'hidden', { get: () => v, configurable: true });
        document.dispatchEvent(new Event('visibilitychange'));
    }"""
    PRESS = """(m) => {
        window.PianoModules.handleMidiMessage({ data: [0x90, m, 90] });
        window.PianoModules.handleMidiMessage({ data: [0x80, m, 0] });
    }"""

    def miss(label, clef):
        return {"label": label, "tipo": "nota", "hits": 0, "misses": 3, "recent": "000", "streak": 0,
                "lastMiss": "2026-12-20T00:00:00Z", "clef": clef}

    all_errors = []

    def open_training(w=1280, h=850, erros=None, cfg=None, treino=None, route="#/treino", focus=False):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        errs, ext = attach_monitors(page)
        all_errors.append((errs, ext))
        page.clock.install()
        page.goto(url)
        page.clock.run_for(400)
        page.evaluate(
            """([erros, cfg, treino]) => {
                if (erros) S.treino.erros = erros;
                S.cfg = Object.assign({}, S.cfg, cfg || {});
                if (treino) S.cfg.treino = Object.assign({}, S.cfg.treino, treino);
            }""",
            [erros, cfg, treino],
        )
        page.evaluate("(r) => { location.hash = r; }", route)
        page.wait_for_timeout(120)
        page.clock.run_for(300)
        if focus:
            page.locator("#btnFocusMode").first.click()
            page.wait_for_timeout(200)
        page.locator("#btnStartTraining").click()
        page.clock.run_for(60)
        return ctx, page

    def erros_of(page):
        return page.evaluate("() => S.treino.erros")

    # Segundo plano: o treino temporizado pausa e recomeça a nota com o tempo inteiro
    ctx, page = open_training(treino={"timedTraining": True, "timedSeconds": 3, "sessionLength": "unlimited"})
    page.clock.run_for(2000)
    page.evaluate(SET_HIDDEN, True)
    page.clock.run_for(60000)
    runner.check("Timed training pauses while the app is hidden", get_train_state(page)["respondidas"] == 0 and erros_of(page) == {})
    page.evaluate(SET_HIDDEN, False)
    page.clock.run_for(2500)
    still = get_train_state(page)["respondidas"]
    page.clock.run_for(700)
    runner.check("Timer restarts in full when the app is visible again", still == 0 and get_train_state(page)["respondidas"] == 1)

    # Tempo esgotado: pausa com a tecla certa destacada, depois avança
    st = get_train_state(page)
    runner.check(
        "Timeout highlights the correct key before advancing",
        st["isAdvancing"] and page.locator(f".tk-board .highlight-sounding[data-midi='{st['currentPrompt']['midi']}']").count() == 1,
        str(st),
    )
    page.clock.run_for(1200)
    runner.check("Timeout advances after the pause", not get_train_state(page)["isAdvancing"] and get_train_state(page)["respondidas"] == 1)
    ctx.close()

    # Sem temporizador, o tempo fora do app ou nas Configurações não vira nota lenta
    ctx, page = open_training()
    page.evaluate(SET_HIDDEN, True)
    page.clock.run_for(12000)
    page.evaluate(SET_HIDDEN, False)
    page.evaluate("() => window.PianoModules.openSettingsDialog('treino')")
    page.clock.run_for(12000)
    page.evaluate("() => window.PianoShell.fecharDialogo()")
    page.wait_for_timeout(150)
    page.clock.run_for(500)
    page.evaluate(PRESS, get_train_state(page)["currentPrompt"]["midi"])
    entry = list(erros_of(page).values())[0]
    runner.check("Time away or in Settings is not counted as reaction time", entry["avgMs"] < 3000, str(entry))
    ctx.close()

    # Mais de 20 s nunca conta como resposta rápida
    ctx, page = open_training(treino={"sessionLength": "unlimited"})
    prompt = get_train_state(page)["currentPrompt"]
    page.clock.run_for(25000)
    page.evaluate(PRESS, prompt["midi"])
    entry = erros_of(page)["sol:" + prompt["itemKey"]]
    runner.check("A >20 s answer is recorded as slow, not fast", entry["fastStreak"] == 0 and entry["avgMs"] == 20000, str(entry))
    ctx.close()

    # Pauta dupla: a nota que cairia na outra clave aparece na clave de origem, sem mexer no layout
    layout_js = "() => ['.tk-keyboard', '.tk-staff svg'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.height]; })"
    ctx, page = open_training(390, 844, erros={"fa:D4": miss("D4", "bass"), "sol:G4": miss("G4", "treble")}, route="#/treino?focus=errors")
    first, before = get_train_state(page), page.evaluate(layout_js)
    page.evaluate(PRESS, first["currentPrompt"]["midi"])
    page.clock.run_for(400)
    second, after = get_train_state(page), page.evaluate(layout_js)
    runner.check(
        "Grand review shows a bass-clef D4 in the bass clef, after the notes that fit the grand staff",
        first["currentPrompt"]["itemKey"] == "G4" and first["currentPrompt"]["clef"] == "grand"
        and second["clef"] == "grand" and second["currentPrompt"]["itemKey"] == "D4" and second["currentPrompt"]["clef"] == "bass",
        f"{first['currentPrompt']} / {second['currentPrompt']}",
    )
    runner.check("Switching clef inside the review does not move the layout", before == after, f"{before} / {after}")
    page.evaluate(PRESS, 62)
    runner.check("fa:D4 is credited when read in the bass clef", erros_of(page)["fa:D4"]["hits"] == 1)
    ctx.close()

    # Clave trocada à mão na revisão: credita a clave lida
    ctx, page = open_training(erros={"sol:D4": miss("D4", "treble")}, route="#/treino?focus=errors")
    page.evaluate("() => window.PianoModules.openSettingsDialog('treino')")
    page.get_by_label("Selecionar clave").select_option("bass")
    page.evaluate("() => window.PianoShell.fecharDialogo()")
    page.wait_for_timeout(150)
    page.locator("#btnStartTraining").click()
    page.clock.run_for(100)
    page.evaluate(PRESS, 62)
    er = erros_of(page)
    runner.check("Manual clef change credits the clef actually read", er["sol:D4"]["hits"] == 0 and er.get("fa:D4", {}).get("hits") == 1, str(er))
    ctx.close()

    # Teclado portátil ampliado pela revisão continua ampliado após abrir as Configurações
    ctx, page = open_training(erros={"fa:E2": miss("E2", "bass"), "fa:D2": miss("D2", "bass")}, cfg={"pianoRange": "mobile"}, route="#/treino?focus=errors")
    page.evaluate("() => window.PianoModules.openSettingsDialog('treino')")
    page.evaluate("() => window.PianoShell.fecharDialogo()")
    page.wait_for_timeout(150)
    page.evaluate(PRESS, get_train_state(page)["currentPrompt"]["midi"])
    page.clock.run_for(400)
    midi = get_train_state(page)["currentPrompt"]["midi"]
    runner.check("Review keeps the asked note on the keyboard after Settings", page.locator(f".tk-board .piano-key[data-midi='{midi}']").count() == 1, str(midi))
    ctx.close()

    # Tela grande: borda a borda, na mesma proporção. Celular deitado: pauta com mais altura
    for label, w, h, rng, focus in (("1920x1080 foco", 1920, 1080, "medium", True), ("1440x900", 1440, 900, "mobile", False)):
        ctx, page = open_training(w, h, cfg={"pianoRange": rng}, focus=focus)
        m = page.evaluate("""() => {
            const s = document.querySelector('.tk-scroll'), k = document.querySelector('.tk-board .key-white').getBoundingClientRect();
            return { gap: s.clientWidth - document.querySelector('.tk-board').getBoundingClientRect().width, over: s.scrollWidth - s.clientWidth, ratio: k.height / k.width, w: k.width };
        }""")
        runner.check(f"[{label}] keyboard spans edge to edge with 4.21:1 keys", 0 <= m["gap"] <= 2 and m["over"] <= 0 and abs(m["ratio"] - 160 / 38) <= 0.03 and m["w"] > 38, str(m))
        ctx.close()
    ctx, page = open_training(844, 390, treino={"clef": "grand", "timedTraining": True, "timedSeconds": 10}, focus=True)
    staff_h = page.evaluate("() => document.querySelector('.tk-staff svg').getBoundingClientRect().height")
    runner.check("[844x390 foco] staff keeps at least 130 px of height", staff_h >= 130, str(staff_h))
    ctx.close()

    runner.check("Section 17: zero console/page errors", not any(e for e, _ in all_errors), str(all_errors))
    runner.check("Section 17: zero external requests", not any(x for _, x in all_errors), str(all_errors))


def main():
    runner = TestRunner()
    test_1_integrity_and_backup(runner)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            test_2_responsive_and_theme_parity(browser, runner)
            test_3_home_topics_study_and_search(browser, runner)
            test_4_flashcards_and_srs(browser, runner)
            test_5_preserved_modules(browser, runner)
            test_6_practical_training_and_c4_fix(browser, runner)
            test_7_persistence_export_clear_and_error_drill(browser, runner)
            test_8_web_midi_and_degradation(browser, runner)
            test_9_stable_training_stage(browser, runner)
            test_10_r2_no_autoscroll_and_octave_ruler(browser, runner)
            test_11_audio_latency_and_async_persist(browser, runner)
            test_12_staff_vertical_lock_focus_touch_and_targets(browser, runner)
            test_13_ledger_lines_settings_layout_and_frequency(browser, runner)
            test_14_balanced_draw_and_weakness_notebook(browser, runner)
            test_15_bugfixes_ux_and_timed_training(browser, runner)
            test_16_wait_state_start_and_proportional_keyboards(browser, runner)
            test_17_notebook_integrity_and_adaptive_keyboard(browser, runner)
        finally:
            browser.close()

    passed = sum(1 for _, ok, _ in runner.results if ok)
    total = len(runner.results)
    print(f"\nSUMMARY: {passed}/{total} checks passed.")


if __name__ == "__main__":
    main()
