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
const OUTPUT = path.join(ROOT, 'artifacts', 'story-atlas', 'viewer');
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

  const child = spawn('py', ['-3.13', '-B', path.join(ROOT, 'src', 'Metadata', 'story_viewer.py'), '--no-open'], {
    cwd: ROOT,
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

    // 2. WOTR Quest Macro-Map (ArueshalaeQ3_WhatYouDreamOf_Quest)
    await page.locator('.link-row:has-text("ArueshalaeQ3_WhatYouDreamOf_Quest")').click();
    await page.waitForSelector('.macro-svg .macro-node');
    await shot('wotr-quest-map');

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
    await shot('wotr-dialog-graph');

    await page.getByRole('button', { name: 'Линейный скрипт' }).click();
    await page.waitForSelector('.script-view .script-card');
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
      await page.setInputFiles('#saveInputA', POS_ZKS);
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
      }
      await page.click('#saveResetAll');
    }

    // 6. Full-screen RPG Reactivity Explorer
    await page.click('#navReactivity');
    await page.waitForSelector('.bar-row');
    await shot('wotr-reactivity');

    // 7. Global Search (RU) & Switch to Kingmaker (Quest Macro-Map + Dialog + EN search)
    await page.fill('#searchInput', 'Камелия');
    await page.press('#searchInput', 'Enter');
    await page.waitForSelector('.search-card');

    await page.click('#gameKM');
    await page.waitForSelector('.overview-grid .stat-box');
    await page.locator('.link-row:has-text("SeedsOfLife")').click();
    await page.waitForSelector('.macro-svg .macro-node');
    await shot('km-quest-map');

    await page.fill('#searchInput', 'Oleg');
    await page.press('#searchInput', 'Enter');
    await page.waitForSelector('.search-card');

    assert.deepEqual(pageErrors, [], `Page errors: ${pageErrors.join('\n')}`);
    assert.deepEqual(consoleErrors, [], `Console errors: ${consoleErrors.join('\n')}`);

    // 8. Clean shutdown via Quit button
    await page.click('#quitBtn');
    await page.waitForSelector('text=Сеанс Сюжетного Атласа завершён');
    const timer = setTimeout(() => child.kill(), 8000);
    try {
      const [code] = await ended;
      assert.equal(code, 0);
    } finally {
      clearTimeout(timer);
    }

    console.log('PASS StoryAtlasViewerTests.cjs (WotR + KM, macro-map, dialog graph, inspector, hooks, reactivity, 2-save .zks diff, 0 errors)');
  } finally {
    if (child.exitCode === null) child.kill();
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
