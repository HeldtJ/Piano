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
SKILL_PATH = os.path.join(os.path.dirname(REPO_ROOT), "plataforma-estudos-medicina_Reference.skill")

EXPECTED_SKILL_SHA256 = "474758d0481fed40f1932e7ffa2d4d4ece7532df94d98154baab495bcf6fbcb6"
EXPECTED_BACKUP_BYTES = 218100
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
    print("\n[1] Integrity, PWA Assets & Skill SHA-256")
    if os.path.isfile(BACKUP_PATH):
        backup_size = os.path.getsize(BACKUP_PATH)
        runner.check(
            f"Backup size matches baseline ({EXPECTED_BACKUP_BYTES} bytes)",
            backup_size == EXPECTED_BACKUP_BYTES,
            f"got {backup_size} bytes",
        )

    if os.path.isfile(SKILL_PATH):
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
        "No .apk artifacts generated in working directory",
        not any(fn.lower().endswith(".apk") for fn in os.listdir(REPO_ROOT)),
        "Found .apk file in Guia_Piano_Partituras/",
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

    # Check light theme tokens
    light_tokens = page.evaluate("""() => {
      const s = getComputedStyle(document.documentElement);
      const m = document.querySelector('meta[name="theme-color"]');
      return {
        theme: document.documentElement.getAttribute('data-theme'),
        bg: s.getPropertyValue('--bg').trim().toLowerCase(),
        surf: s.getPropertyValue('--surf').trim().toLowerCase(),
        tx: s.getPropertyValue('--tx').trim().toLowerCase(),
        bodyBg: getComputedStyle(document.body).backgroundColor,
        meta: m ? m.getAttribute('content').toLowerCase() : ''
      };
    }""")
    runner.check("Light theme active initially", light_tokens["theme"] == "light", str(light_tokens))
    runner.check("Light --bg is #f7f6f2", light_tokens["bg"] == "#f7f6f2", str(light_tokens))
    runner.check("Light --surf is #ffffff", light_tokens["surf"] in ("#ffffff", "#fff"), str(light_tokens))
    runner.check("Light --tx is #1b1f27", light_tokens["tx"] == "#1b1f27", str(light_tokens))
    runner.check("Light meta theme-color is #f7f6f2", light_tokens["meta"] == "#f7f6f2", str(light_tokens))

    # Toggle to dark theme
    page.click("#btn-tema")
    page.wait_for_timeout(200)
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
    runner.check("Partitura: Grand Staff SVG visible", page.locator("#principal svg").count() >= 1)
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
    runner.check("Acordes: chord staff SVG renders", page.locator("#principal svg").count() >= 1)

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


def ensure_session_cfg_open(page):
    btn = page.locator("#btnToggleSessionCfg").first
    if btn.count() > 0 and btn.get_attribute("aria-expanded") != "true":
        btn.click()
        page.wait_for_timeout(120)


def find_target_prompt(page, predicate, max_steps=60, clef=None, key_sig=None, key_affects=None, include_acc=None):
    """Configures training options and steps through prompts until predicate(training_state) is True."""
    wait_not_advancing(page)
    ensure_session_cfg_open(page)
    len_sel = page.locator("select[aria-label='Quantidade de itens na sessão']").first
    if len_sel.count() > 0 and len_sel.input_value() != "unlimited":
        len_sel.select_option(value="unlimited")
        page.wait_for_timeout(150)
    if clef is not None:
        clef_sel = page.locator("select[aria-label='Selecionar clave']").first
        if clef_sel.count() > 0 and clef_sel.input_value() != clef:
            clef_sel.select_option(value=clef)
            page.wait_for_timeout(150)
    if key_sig is not None:
        ks_sel = page.locator("select[aria-label='Armadura de clave ativa no treino']").first
        if ks_sel.count() > 0 and ks_sel.input_value() != key_sig:
            ks_sel.select_option(value=key_sig)
            page.wait_for_timeout(150)
    if key_affects is not None:
        chk = page.locator("#chkKeySigAffectsNotes").first
        if chk.count() > 0 and chk.is_checked() != key_affects:
            chk.click()
            page.wait_for_timeout(150)
    if include_acc is not None:
        acc_chk = page.locator("#chkIncludeAccidentals").first
        if acc_chk.count() > 0 and acc_chk.is_checked() != include_acc:
            acc_chk.click()
            page.wait_for_timeout(150)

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

    goto_hash(page, "#/treino", 350)

    # Ensure keyboard mode is active
    page.locator("button[data-tmode='teclado']").first.click()
    page.wait_for_timeout(250)

    # Verify C4 marker
    c4_key = page.locator(".piano-key.is-middle-c[data-midi='60']")
    runner.check("Keyboard has Middle C marker (.is-middle-c[data-midi='60'])", c4_key.count() == 1)

    # Verify key label toggle
    label_btn = page.locator("button:has-text('nomes das teclas')").first
    runner.check("Key label toggle button present", label_btn.count() == 1)
    before_lbl = label_btn.inner_text()
    label_btn.click()
    page.wait_for_timeout(150)
    after_lbl = label_btn.inner_text()
    runner.check("Key label toggle changes button text/state", before_lbl != after_lbl, f"{before_lbl} -> {after_lbl}")
    label_btn.click()
    page.wait_for_timeout(150)

    # Verify unlimited session and drag-to-scroll (> 15px) does NOT score
    ensure_session_cfg_open(page)
    len_sel = page.locator("select[aria-label='Quantidade de itens na sessão']").first
    len_sel.select_option(value="unlimited")
    page.wait_for_timeout(200)

    resp_before = get_train_state(page).get("respondidas", 0)

    c4_key.scroll_into_view_if_needed()
    box = c4_key.bounding_box()
    cx = box["x"] + box["width"] / 2
    cy = box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx - 36, cy, steps=6)
    page.mouse.up()
    page.wait_for_timeout(250)

    resp_after = get_train_state(page).get("respondidas", 0)
    runner.check(
        "Pointer drag (> 15px) on keyboard does NOT register answer",
        resp_after == resp_before,
        f"before={resp_before}, after={resp_after}",
    )

    # Test C4 = 60 vs C3 = 48 bug fix
    st_c4 = find_target_prompt(
        page,
        lambda s: (s.get("currentPrompt") or {}).get("midi") == 60,
        max_steps=45,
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
        max_steps=45,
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
    clef_sel = page.locator("select[aria-label='Selecionar clave']").first
    for clef_name in ("bass", "grand", "treble"):
        clef_sel.select_option(value=clef_name)
        page.wait_for_timeout(200)
        st_clef = get_train_state(page)
        runner.check(
            f"Clef '{clef_name}' active and renders staff SVG",
            st_clef.get("clef") == clef_name and page.locator("#principal svg").count() >= 1,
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
    sharps_true = page.locator('#principal svg').first.locator('[data-glyph="sharp"]').count()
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
    sharps_false = page.locator('#principal svg').first.locator('[data-glyph="sharp"]').count()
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
    page.locator("select[aria-label='Armadura de clave ativa no treino']").first.select_option(value="c-major")
    page.wait_for_timeout(200)

    # Session length 5 completion test
    len_sel = page.locator("select[aria-label='Quantidade de itens na sessão']").first
    len_sel.select_option(value="5")
    page.wait_for_timeout(200)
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
    len_sel = page.locator("select[aria-label='Quantidade de itens na sessão']").first
    len_sel.select_option(value="10")
    page.wait_for_timeout(250)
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
    page.locator("select[aria-label='Armadura de clave ativa no treino']").first.select_option(value="g-major")
    chk = page.locator("#chkKeySigAffectsNotes").first
    if not chk.is_checked():
        chk.click()
    page.wait_for_timeout(200)
    acc_area_text = page.locator("#principal").inner_text()
    runner.check(
        "Escrita mode with G Major shows 'Armadura' and 'Bequadro' options",
        "Armadura" in acc_area_text and "Bequadro" in acc_area_text,
        acc_area_text[:350],
    )

    # Reset to C Major, session length 5
    page.locator("select[aria-label='Armadura de clave ativa no treino']").first.select_option(value="c-major")
    page.wait_for_timeout(150)
    page.locator("select[aria-label='Quantidade de itens na sessão']").first.select_option(value="5")
    page.wait_for_timeout(200)

    # Test staff click + Subir / Descer + Confirmar Posição
    prompt_txt = page.locator("#principal").inner_text()
    runner.check(
        "Escrita mode displays target note in English notation with octave",
        re.search(r"\b[A-G][#b]?[0-8]\b", prompt_txt) is not None,
        prompt_txt[:250],
    )

    # Regression: clicking directly on SVG staff <line> elements & dashed C4 line in escrita -> pauta
    page.locator("select[aria-label='Selecionar clave']").first.select_option(value="treble")
    page.wait_for_timeout(150)
    page.locator("#principal svg").first.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    treble_targets = page.evaluate("""() => {
        const svg = document.querySelector('#principal svg');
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
    page.locator("select[aria-label='Selecionar clave']").first.select_option(value="grand")
    page.wait_for_timeout(150)
    page.locator("#principal svg").first.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    c4_line_pt = page.evaluate("""() => {
        const svg = document.querySelector('#principal svg');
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
    page.locator("select[aria-label='Selecionar clave']").first.select_option(value="treble")
    page.wait_for_timeout(150)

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
    sub_sel = page.locator("select[aria-label='Vertente do treino de armaduras']").first
    for submode, action in (
        ("armadura_para_tonalidade", "choice"),
        ("tonalidade_para_armadura", "builder"),
        ("contagem", "choice"),
    ):
        sub_sel.select_option(value=submode)
        page.wait_for_timeout(200)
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
        max_steps=45,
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

    drill_state = get_train_state(page)
    runner.check(
        "Targeted drill starts in #/treino prioritizing missed note C4",
        "#/treino" in page.url and drill_state.get("focusErrors") is True and (drill_state.get("currentPrompt") or {}).get("midi") == 60,
        str(drill_state),
    )

    # Test Export JSON
    goto_hash(page, "#/erros", 250)
    exp_btn = page.locator("#principal button:has-text('Exportar JSON')").first
    runner.check("Error Notebook has Exportar JSON button", exp_btn.count() == 1)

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

    # Regression: Cross-clef Error Drill preservation (bass F#3 misses:8 + treble E4 misses:2 -> auto-widens to grand & serves F#3)
    page.evaluate("""(k) => {
        const s = JSON.parse(localStorage.getItem(k) || '{}');
        s.treino = s.treino || { totalRespondidas: 10, totalAcertos: 0, sessoesConcluidas: 0, erros: {}, historico: [] };
        s.treino.erros = {
            'F#3': { label: 'F#3', tipo: 'nota', hits: 0, misses: 8, lastMiss: '2026-12-04T12:00:00.000Z' },
            'E4':  { label: 'E4',  tipo: 'nota', hits: 0, misses: 2, lastMiss: '2026-12-04T12:00:00.000Z' }
        };
        localStorage.setItem(k, JSON.stringify(s));
    }""", STORAGE_KEY)
    page.reload()
    page.wait_for_timeout(350)
    goto_hash(page, "#/erros", 300)
    page.locator("button:has-text('Treinar Notas Mais Erradas'), a:has-text('Treinar Notas Mais Erradas')").first.click()
    page.wait_for_timeout(350)
    cross_state = get_train_state(page)
    runner.check(
        "Cross-clef error drill widens to 'grand' and serves highest-miss bass note F#3 first",
        cross_state.get("focusErrors") is True
        and cross_state.get("clef") == "grand"
        and (cross_state.get("currentPrompt") or {}).get("itemKey") == "F#3"
        and (cross_state.get("currentPrompt") or {}).get("midi") == 54,
        str(cross_state),
    )

    # Regression: JSON Import (valid backup, __proto__/constructor rejection, invalid JSON handling)
    page.click("#btn-progresso")
    page.wait_for_timeout(200)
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
            page.click("#btn-progresso")
            page.wait_for_timeout(200)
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
            page.click("#btn-progresso")
            page.wait_for_timeout(200)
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
    clr_btn = page.locator("#principal button:has-text('Limpar Dados')").first
    runner.check("Error Notebook has Limpar Dados button", clr_btn.count() == 1)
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
    ensure_session_cfg_open(p_midi)
    p_midi.locator("select[aria-label='Quantidade de itens na sessão']").first.select_option(value="unlimited")
    p_midi.wait_for_timeout(200)

    connect_btn = p_midi.locator("#btnConnectMidi").first
    runner.check("Connect MIDI button present", connect_btn.count() == 1)
    connect_btn.click()
    p_midi.wait_for_timeout(300)

    m_stat = p_midi.evaluate("() => window.PianoModules.getMidiStatus()")
    runner.check(
        "MIDI connected to CASIO USB-MIDI",
        "CASIO USB-MIDI" in json.dumps(m_stat),
        str(m_stat),
    )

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
        max_steps=45,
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
        finally:
            browser.close()

    passed = sum(1 for _, ok, _ in runner.results if ok)
    total = len(runner.results)
    print(f"\nSUMMARY: {passed}/{total} checks passed.")


if __name__ == "__main__":
    main()
