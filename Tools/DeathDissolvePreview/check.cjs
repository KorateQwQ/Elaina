'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const output = path.resolve(__dirname, '../../.vissandbox/death-dissolve-preview');
fs.mkdirSync(output, {recursive: true});

async function check(browser, width, height, scale, embedded) {
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: scale});
  const problems = [];
  page.on('pageerror', error => problems.push(error.message));
  page.on('requestfailed', request => problems.push(request.url()));
  if (!embedded && width === 1366) {
    // 本地 file: 页面可直接播放。像素回读需同源，拦截测试专用地址，不开启服务器。
    const source = path.resolve(__dirname, '..');
    await page.route('http://preview.test/**', route => {
      const file = path.join(source, new URL(route.request().url()).pathname);
      assert.ok(file.startsWith(source + path.sep));
      return route.fulfill({path: file});
    });
    await page.goto('http://preview.test/DeathDissolvePreview/index.html');
  } else {
    await page.goto(pathToFileURL(embedded || path.join(__dirname, 'index.html')).href);
  }
  const root = (embedded ? page.frameLocator('iframe') : page).locator('#elaina-dusk');
  const film = root.locator('canvas');
  const input = root.locator('input');
  const seek = tick => input.evaluate((el, tick) => {
    el.value = tick;
    el.dispatchEvent(new Event('input'));
  }, tick);
  const snapshot = () => film.evaluate(canvas => canvas.toDataURL());
  const phase = () => root.locator('[data-phase]').innerText();
  const click = selector => root.locator(selector).click();
  await root.locator('[data-phase]').waitFor({timeout: 8000});
  const prefix = `${embedded ? 'inline' : 'page'}-${width}-${scale}`;
  await seek(170);
  const layout = await root.evaluate(el => {
    const doc = el.ownerDocument;
    const bounds = el.getBoundingClientRect();
    const clipped = [...el.querySelectorAll('button, canvas, input')].some(child => {
      const r = child.getBoundingClientRect();
      return r.left < bounds.left - 1 || r.right > bounds.right + 1 || r.bottom > bounds.bottom + 1;
    });
    return {width: bounds.width, height: bounds.height, clipped, overflow: doc.documentElement.scrollWidth - doc.documentElement.clientWidth};
  });
  console.log(prefix, layout);
  assert.ok(!layout.clipped && layout.overflow < 2);
  await root.screenshot({path: path.join(output, `${prefix}.png`)});
  if (width === 1366 || (embedded && width > 700)) {
    for (const scene of ['ground', 'air']) {
      await click(`[data-scene="${scene}"]`);
      await seek(119);
      assert.equal(await phase(), scene === 'air' ? '击飞与坠落' : '已落地');
      await click('[data-start]');
      assert.equal(await phase(), scene === 'air' ? '下坠中消融' : '身体消融');
      assert.equal(await input.inputValue(), '120');
      const first = await snapshot();
      await seek(152);
      assert.equal(await phase(), scene === 'air' ? '下坠中消融' : '身体消融');
      await seek(153);
      assert.equal(await phase(), '身体消融');
      await seek(210);
      assert.equal(await phase(), '粉蝶飘散');
      await seek(371);
      assert.equal(await phase(), '消散完毕');
      await seek(120);
      assert.equal(await snapshot(), first, '回拖必须重现同一帧');
      const frames = await root.evaluate(el => {
        const input = el.querySelector('input');
        const canvas = el.querySelector('canvas');
        const c = canvas.getContext('2d');
        const result = [];
        for (let tick = 0; tick <= Number(input.max); tick++) {
          input.value = tick;
          input.dispatchEvent(new Event('input'));
          const pixels = c.getImageData(0, 0, canvas.width, canvas.height).data;
          let pink = 0, top = canvas.height, bottom = 0, visible = 0, clipped = false;
          for (let i = 0; i < pixels.length; i += 4) {
            const r = pixels[i], g = pixels[i + 1], b = pixels[i + 2];
            if (r > 231 && b > 145 && b - g > 25 && g < 197) {
              pink++;
              const y = Math.floor(i / 4 / canvas.width);
              top = Math.min(y, top);
              bottom = Math.max(y, bottom);
            }
            if (r > 220 && g > 220 && b > 220 && i / 4 / canvas.width > canvas.height * .56) visible++;
            if (r > 210 && g > 210 && b > 210 && i < canvas.width * 4) clipped = true;
          }
          result.push({tick, pink, top, bottom, visible, clipped});
        }
        return result;
      });
      console.log(scene, '首次粉色', frames.find(f => f.pink > 0), '粉蝶距上边界', Math.min(...frames.map(f => f.top)));
      assert.equal(frames.find(f => f.pink > 0).tick, 120);
      assert.ok(frames.every(f => f.top > 0 && !f.clipped));
      assert.ok(frames[185].pink > 100 && frames[255].pink > 20);
      assert.ok(frames.slice(-7).every(f => f.pink === 0 && f.visible === 0));
      if (!embedded) {
        for (const tick of [0, 15, 19, 38, 105, 119, 120, 133, 145, 152, 153, 159, 175, 196, 210, 225, 248, 284, 328, 350, 366]) {
          await seek(tick);
          await film.screenshot({path: path.join(output, `${scene}-${tick}.png`)});
        }
      }
    }
    await click('[data-slow]');
    await click('[data-replay]');
    await page.waitForTimeout(500);
    const slow = Number(await input.inputValue());
    assert.ok(slow > 7 && slow < 25, `半速 ${slow}`);
    await click('[data-slow]');
    await page.waitForTimeout(500);
    assert.ok(Number(await input.inputValue()) - slow > 22, '恢复正常速度');
    await click('[data-play]');
    const frozen = await input.inputValue();
    await page.waitForTimeout(130);
    assert.equal(await input.inputValue(), frozen);
  }
  assert.deepEqual(problems, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({headless: true, channel: 'chrome'});
  const embedded = process.argv[2];
  const sizes = embedded ? [[768, 760, 1], [352, 680, 1]] :
    [[1920, 1080, 1], [1366, 768, 1], [1491, 782, 1.25], [1920, 1080, 2], [320, 640, 1]];
  for (const [w, h, dpr] of sizes) await check(browser, w, h, dpr, embedded);
  await browser.close();
})();
