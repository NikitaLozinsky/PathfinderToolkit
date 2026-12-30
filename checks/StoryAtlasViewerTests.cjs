/* End-to-end Playwright UI test for Pathfinder Story Atlas web viewer (25.4.1).
 * Saves evidence screenshots into artifacts/story-atlas/viewer/ (gitignored).
 */
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { once } = require('node:events');

const ROOT = path.resolve(__dirname, '..');
const OUTPUT = process.env.PFKIT_ATLAS_TEST_OUTPUT || path.join(ROOT, 'artifacts', 'story-atlas', 'viewer');
const POS_ZKS = path.join(ROOT, 'artifacts', 'saves', '29AD2F392CD77793697AAEE8A69BBB693DB59F79EBEB885A61260A4D53F42C3B.zks');
const NEG_ZKS = path.join(ROOT, 'artifacts', 'saves', '482EE5F09A48D53259EF7BCC1BFEEFB8E3D6FD6A72FEC5EB6E53B134BE4AE0A4.zks');
const KM_ZKS = path.join(ROOT, 'artifacts', 'kingmaker', 'saves', '05D0322500EA849B043C59A66E9A506B06E4EA5EB2F26021D4C5C4289B5DBD11.zks');

fs.mkdirSync(OUTPUT, { recursive: true });

async function run() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(20000);

  const pageErrors = [];
  const consoleErrors = [];
  page.on('pageerror', (e) => pageErrors.push(e.stack || String(e)));
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });

  const profile = fs.mkdtempSync(path.join(OUTPUT, "profile-"));
  const child = spawn('py', ['-3.13', '-B', path.join(ROOT, 'src', 'Metadata', 'story_viewer.py'), '--no-open'], {
    cwd: ROOT,
    windowsHide: true,
    env: { ...process.env, LOCALAPPDATA: profile },
  });
  child.stderr.pipe(process.stderr);
  const ended = once(child, 'exit');

  try {
    const url = await Promise.race([
      once(child.stdout, 'data').then(([buf]) => buf.toString('utf-8').trim()),
      ended.then(() => { throw new Error('story_viewer.py exited before printing URL'); }),
    ]);
    assert.ok(url.startsWith('http://127.0.0.1:') && url.endsWith('/'), `Unexpected URL: ${url}`);

    // Security checks: invalid Origin -> 403, invalid route -> 404
    const badOrigin = await page.request.post(url + 'api', {
      headers: { Origin: 'https://evil.example' },
      data: { action: 'status' },
    });
    assert.equal(badOrigin.status(), 403);
    const badRoute = await page.request.get(url.replace(/[^/]+\/$/, 'wrong-token/'));
    assert.equal(badRoute.status(), 404);

    const shot = (name) => page.screenshot({ path: path.join(OUTPUT, `${name}.png`) });

    // 1. Open WOTR overview & verify static dump badge
    await page.goto(url);
    await page.waitForSelector('.overview-grid .stat-box');
    const statusText = await page.textContent('#statusBadge');
    assert.ok(statusText.includes('WOTR') && statusText.includes('стат. дамп'), statusText);

    const language = async (locale) => {
      const saved = page.waitForResponse((res) => res.url() === url + 'api'
        && res.request().postDataJSON()?.action === 'ui_language');
      await page.click('#lang' + locale.toUpperCase());
      assert.deepEqual(await (await saved).json(), { ok: true, data: locale });
      assert.equal(await page.getAttribute('html', 'lang'), locale);
    };
    assert.equal(await page.getAttribute('html', 'data-theme'), 'dark');
    assert.equal(await page.isVisible('#searchBadge'), false);
    await shot('overview-ru');
    await page.fill('#treeFilter', 'Пролог');
    await page.click('.act-node summary');
    await page.click('.act-node .cat-btn:has-text("Диалоги")');
    await page.waitForSelector('.act-node .tree-item');
    await language('en');
    assert.equal(await page.inputValue('#treeFilter'), 'Пролог');
    await page.waitForSelector('.act-node[open] .tree-item');
    assert.match(await page.textContent('.act-node .cat-btn.active'), /Dialogues/);
    await page.click('.act-node summary');
    assert.ok((await page.textContent('.featured-cols')).includes('What Do You Dream Of?'));
    await page.fill('#treeFilter', '');
    await shot('overview-en');
    await page.setViewportSize({ width: 412, height: 915 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await shot('narrow-en');
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.click('.prefs-menu summary');
    await shot('appearance-en');
    await page.keyboard.press('Escape');
    assert.equal(await page.isVisible('#themeToggle'), false);
    await page.click('.prefs-menu summary');
    await page.click('#themeToggle');
    assert.equal(await page.getAttribute('html', 'data-theme'), 'light');
    await page.reload();
    await page.waitForSelector('.overview-grid .stat-box');
    assert.equal(await page.getAttribute('html', 'data-theme'), 'dark');
    assert.ok((await page.title()).includes('Story Atlas'));
    assert.equal(await page.getAttribute('#langEN', 'aria-pressed'), 'true');
    await language('ru');

    // 2. WOTR Quest Macro-Map (ArueshalaeQ3_WhatYouDreamOf_Quest)
    await page.locator('.link-row:has-text("ArueshalaeQ3_WhatYouDreamOf_Quest")').click();
    await page.waitForSelector('.macro-svg .macro-node');
    await shot('wotr-quest-map');
    await page.click('.macro-toolbar [title="Увеличить плитки"]');
    const canvas = page.locator('.macro-canvas');
    const scroll = await canvas.evaluate((node) => {
      node.scrollTo(64, 90);
      return [node.scrollLeft, node.scrollTop];
    });
    assert.ok(scroll[0] > 0, 'Quest map must pan');
    await language('en');
    await page.waitForSelector('.macro-svg .macro-node');
    assert.deepEqual(await canvas.evaluate((node) => [node.scrollLeft, node.scrollTop]), scroll);
    await language('ru');
    await page.waitForSelector('.macro-svg .macro-node');

    // 3. WOTR Dialog Branch Graph (MeetCamelia): 0 overlaps, loops, #0/#1 First, Linear Script
    await page.click('#navHome');
    await page.waitForSelector('.link-row:has-text("MeetCamelia")');
    await page.locator('.link-row:has-text("MeetCamelia")').click();
    await page.waitForSelector('.dg-svg .dg-node');

    const mcCheck = await page.evaluate(() => {
      const boxes = [...document.querySelectorAll('.dg-node .dg-card-bg')].map((r) => r.getBoundingClientRect());
      let overlaps = 0;
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          if (a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1) overlaps++;
        }
      }
      const loops = document.querySelectorAll('.dg-edge.is-loop').length;
      const labels = [...document.querySelectorAll('.dg-edge-label')].map((t) => t.textContent);
      return { count: boxes.length, overlaps, loops, labels };
    });
    assert.equal(mcCheck.count, 22);
    assert.equal(mcCheck.overlaps, 0);
    assert.ok(mcCheck.loops >= 1, 'Expected loop back-edge in MeetCamelia');
    assert.ok(mcCheck.labels.includes('#0 First') && mcCheck.labels.includes('#1 First'), mcCheck.labels);
    const fits = await page.evaluate(() => {
      const view = document.querySelector('.dg-viewport').getBoundingClientRect();
      return [...document.querySelectorAll('.dg-node .dg-card-bg')].every((el) => {
        const b = el.getBoundingClientRect();
        return b.left >= view.left && b.right <= view.right && b.top >= view.top && b.bottom <= view.bottom;
      });
    });
    assert.ok(fits, 'Fit should include the entire small graph');
    await shot('wotr-dialog-graph');

    await page.getByRole('button', { name: 'Линейный скрипт' }).click();
    await page.waitForSelector('.script-view .script-card');
    await language('en');
    await page.waitForSelector('.script-view .script-card');
    assert.equal(await page.getByRole('button', { name: 'Script', exact: true }).getAttribute('aria-pressed'), 'true');
    await language('ru');
    await page.getByRole('button', { name: 'Граф', exact: true }).click();
    await page.waitForSelector('.dg-svg .dg-node');

    // 4. Dialogue_Arueshalae_Main: Answer_0218 AST, Impact, Raw JSON, Mod Hooks, Reactivity filter
    await page.click('#navHome');
    await page.locator('.link-row:has-text("Dialogue_Arueshalae_Main")').click();
    await page.waitForSelector('.dg-svg .dg-node');
    await page.fill('.dg-search-input', 'Answer_0218');
    await page.press('.dg-search-input', 'Enter');
    await page.waitForSelector('.insp-node-name:has-text("Answer_0218")');
    const inspText = await page.textContent('.dg-inspector');
    assert.ok(inspText.includes('PlayerIsAeon') && inspText.includes('NOT') && inspText.includes('OR'), inspText);

    await page.getByRole('tab', { name: 'Последствия' }).click();
    await page.waitForSelector('.insp-impact-row');
    await page.getByRole('tab', { name: 'Сырой JSON' }).click();
    await page.waitForSelector('.raw-json');
    const before = await page.getAttribute('.dg-pan-group', 'transform');
    const raw = await page.textContent('.raw-json');
    await language('en');
    await page.waitForSelector('.raw-json');
    assert.equal(await page.textContent('.raw-json'), raw);
    assert.equal(await page.getAttribute('.dg-pan-group', 'transform'), before);
    assert.equal(await page.inputValue('.dg-search-input'), 'Answer_0218');
    assert.equal(await page.getByRole('tab', { name: 'Raw JSON' }).getAttribute('aria-selected'), 'true');
    await page.getByRole('tab', { name: 'Node & conditions' }).click();
    await page.waitForSelector('.insp-node-name:has-text("Answer_0218")');
    await shot('wotr-inspector-en');
    await language('ru');
    await page.getByRole('tab', { name: 'Узел и условия' }).click();

    // Toggle Mod Injection Hooks & select AnswersList_0003
    await page.locator('button:has-text("Точки врезки")').click();
    await page.waitForSelector('.dg-hook-pill');
    await page.fill('.dg-search-input', 'AnswersList_0003');
    await page.press('.dg-search-input', 'Enter');
    await page.waitForSelector('.insp-hook-card');
    await shot('wotr-inspector-hooks');

    // 5. .zks Save Overlay & Two-Save Comparison (Stage 05 paired saves) + Cross-Game Warning
    if (fs.existsSync(POS_ZKS) && fs.existsSync(NEG_ZKS)) {
      const file = page.waitForEvent('filechooser');
      await page.press('#saveDropA', 'Enter');
      await (await file).setFiles(POS_ZKS);
      await page.waitForFunction(() => document.querySelector('#saveLabelA').textContent.includes('WOTR'));
      await page.fill('.dg-search-input', 'Answer_0237');
      await page.press('.dg-search-input', 'Enter');
      await page.waitForSelector('.insp-save-card.sv-available');

      await page.setInputFiles('#saveInputB', NEG_ZKS);
      await page.waitForFunction(() => document.querySelector('#saveLabelB').textContent.includes('WOTR'));
      await page.fill('.dg-search-input', 'Answer_0237');
      await page.press('.dg-search-input', 'Enter');
      await page.waitForSelector('.insp-save-card.sv-blocked');
      const blockedText = await page.textContent('.insp-save-card');
      assert.ok(blockedText.includes('− закрылось') && blockedText.includes('ArueshalaeRomance_Active'), blockedText);
      await shot('wotr-save-diff');
      await language('en');
      const translated = await page.textContent('.insp-save-card.sv-blocked');
      assert.ok(translated.includes('− locked') && translated.includes('ArueshalaeRomance_Active'), translated);
      await shot('wotr-save-diff-en');
      await language('ru');

      await page.click('#saveSwap');
      await page.fill('.dg-search-input', 'Answer_0237');
      await page.press('.dg-search-input', 'Enter');
      await page.waitForSelector('.insp-save-card.sv-available');
      const openedText = await page.textContent('.insp-save-card');
      assert.ok(openedText.includes('+ открылось'), openedText);

      if (fs.existsSync(KM_ZKS)) {
        await page.setInputFiles('#saveInputA', KM_ZKS);
        await page.waitForSelector('#saveWarn:not([hidden])');
        const warnText = await page.textContent('#saveWarn');
        assert.ok(warnText.includes('Сохранение другой игры'), warnText);
        await language('en');
        assert.match(await page.textContent('#saveWarn'), /another game/);
        await page.getByRole('button', { name: 'Dismiss warning' }).click();
        assert.equal(await page.isVisible('#saveWarn'), false);
        await language('ru');
      }
      await page.click('#saveDiffBtn');
      await page.waitForSelector('.two-col .link-row');
      const key = await page.locator('.two-col .link-row .title').first().textContent();
      await language('en');
      assert.match(await page.textContent('.page-title'), /Changes/);
      assert.equal(await page.locator('.two-col .link-row .title').first().textContent(), key);
      assert.ok(await page.locator('.save-changes .link-row').evaluateAll(
        (rows) => rows.every((row) => row.scrollWidth <= row.clientWidth)
      ), 'Long GUIDs must not displace action badges');
      await shot('wotr-changes-en');
      await language('ru');
      await page.click('#saveResetAll');
      assert.match(await page.textContent('.panel-card'), /Загрузите оба сохранения/);
    }

    // 6. Full-screen RPG Reactivity Explorer
    await page.click('#navReactivity');
    await page.waitForSelector('.bar-row');
    await shot('wotr-reactivity');
    await page.fill('.react-controls input', 'PlayerIsAeon');
    await language('en');
    assert.equal(await page.inputValue('.react-controls input'), 'PlayerIsAeon');
    await page.press('.react-controls input', 'Enter');
    await page.waitForSelector('.bar-row');
    await language('ru');
    assert.equal(await page.inputValue('.react-controls input'), 'PlayerIsAeon');

    // 7. Global Search (RU) & Switch to Kingmaker (Quest Macro-Map + Dialog + EN search)
    await page.fill('#searchInput', 'Камелия');
    await page.press('#searchInput', 'Enter');
    await page.waitForSelector('.search-card');

    await language('en');
    assert.equal(await page.inputValue('#searchInput'), 'Камелия');
    await page.waitForSelector('.search-card');
    await page.click('#gameKM');
    await page.waitForSelector('.overview-grid .stat-box');
    assert.equal(await page.isVisible('#searchBadge'), false);
    await page.locator('.link-row:has-text("SeedsOfLife")').click();
    await page.waitForSelector('.macro-svg .macro-node');
    await shot('km-quest-map');

    await page.click('#navBack');
    await page.waitForSelector('.overview-grid .stat-box');
    await page.click('#navBack');
    await page.waitForSelector('.bar-row');
    assert.equal(await page.getAttribute('#gameWOTR', 'aria-pressed'), 'true');
    await page.click('#navForward');
    await page.waitForSelector('.overview-grid .stat-box');
    assert.equal(await page.getAttribute('#gameKM', 'aria-pressed'), 'true');
    await page.fill('#searchInput', 'Oleg');
    await page.press('#searchInput', 'Enter');
    await page.waitForSelector('.search-card');

    await language('ru');

    // A failed preferences write should keep the new locale for the current tab and explain the error.
    const rejectPreference = async (route) => {
      if (route.request().postDataJSON()?.action === 'ui_language') {
        await route.fulfill({ json: { ok: false, error: 'error', message: 'read only' } });
      } else {
        await route.continue();
      }
    };
    await page.route(url + 'api', rejectPreference);
    await page.click('#langEN');
    await page.waitForSelector('#toast:has-text("Could not save the language")');
    assert.equal(await page.getAttribute('html', 'lang'), 'en');
    assert.equal(fs.readFileSync(path.join(profile, 'PathfinderToolkit', 'ui-language.txt'), 'ascii'), 'ru');
    await page.unroute(url + 'api', rejectPreference);
    await language('ru');
    assert.deepEqual(pageErrors, [], `Page errors: ${pageErrors.join('\n')}`);
    assert.deepEqual(consoleErrors, [], `Console errors: ${consoleErrors.join('\n')}`);

    // 8. Clean shutdown via Quit button
    await page.click('#quitBtn');
    await page.waitForSelector('text=Сеанс Сюжетного Атласа завершён');
    await page.keyboard.press('/');
    assert.deepEqual(pageErrors, [], 'Closed tabs must not react to Atlas shortcuts');
    const timer = setTimeout(() => child.kill(), 8000);
    try {
      const [code] = await ended;
      assert.equal(code, 0);
    } finally {
      clearTimeout(timer);
    }

    console.log('PASS StoryAtlasViewerTests.cjs (RU/EN, startup theme, state preservation, WotR + KM, macro-map, dialog graph, inspector, hooks, reactivity, 2-save .zks diff, 0 errors)');
  } finally {
    if (child.exitCode === null) child.kill();
    await browser.close();
    assert.equal(path.dirname(fs.realpathSync(profile)), fs.realpathSync(OUTPUT));
    fs.rmSync(profile, { recursive: true, force: true });
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
