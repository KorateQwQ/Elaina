// 用实际 file:// 页面和媒体时钟检查；Chrome 静音启动，不向系统扬声器播放。
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true,
    args: ['--mute-audio', '--autoplay-policy=user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, offline: true });
  page.on('pageerror', error => { throw error; });
  await page.goto(pathToFileURL(process.argv[2] || path.join(__dirname, 'index.html')).href);
  const audio = page.locator('#soundtrack');
  assert.equal(await audio.count(), 1);
  await page.waitForFunction(() => document.querySelector('audio').readyState >= 2 && +document.querySelector('#now').textContent > 0);
  const info = await audio.evaluate(a => [a.currentSrc.startsWith('data:audio/wav;base64,'), a.duration, a.paused]);
  assert.deepEqual(info, [true, 11.35, true]);
  const checkTrack = async music => {
    await page.waitForFunction(() => {
      const a=document.querySelector('audio');return a.readyState>=2 && !a.seeking;
    });
    assert.deepEqual(await audio.evaluate(a => [a.duration, a.currentSrc === document.querySelector('#score-mix').textContent,
      document.querySelector('#music').getAttribute('aria-pressed')]), [11.35, music, String(music)]);
  };
  await checkTrack(true);
  // 实际解码内嵌混音。黑场要有逐渐消散的残响，不能靠插入数字静音制造反差。
  const levels = await audio.evaluate(async a => {
    const ctx = new OfflineAudioContext(2, 1, 48000);
    const wav = await (await fetch(a.currentSrc)).arrayBuffer();
    const track = await ctx.decodeAudioData(wav);
    const left = track.getChannelData(0), right = track.getChannelData(1);
    const db = (from, to, attacks=false) => {
      const start = Math.round(from*track.sampleRate), end = Math.round(to*track.sampleRate);
      // 二阶差分突出短促的高频起音，减少持续低频碾压对节奏检查的影响。
      const sample = (x,i) => attacks ? x[i+1]-2*x[i]+x[i-1] : x[i];
      let sum=0;
      for(let i=start; i<end; i++)sum+=sample(left,i)**2+sample(right,i)**2;
      return 10*Math.log10(sum/(2*(end-start)));
    };
    const windows = Array.from({length:79}, (_,i) => db(5.34+i*.01,5.37+i*.01));
    // 前五拍的六连音：比较落键处与两侧半格的能量，而不是只数四次爆冰。
    const attack = t => db(t-.001,t+.014,true);
    const pulses = Array.from({length:30}, (_,i) => 6.15+(i+1)*60/130/6);
    const audible = pulses.filter(t => attack(t) > (attack(t-.035)+attack(t+.036))/2 + 1.2);
    return {quietest: Math.min(...windows), opening: db(0,1.2), climb: db(2.5,3.9),
      flight: db(3.9,5.3), release: db(5.43,5.51), hush: db(5.62,5.75),
      pickup: db(5.77,5.91), before: db(5.77,6.14), hit: db(6.15,6.55), attacks: audible.length,
      answer: db(9.75,10.15), after: db(10.42,10.7), swell: db(10.96,11.08), end: db(11.29,11.35)};
  });
  assert.ok(levels.opening + 6 < levels.climb && levels.climb + 2 < levels.flight, '开场未逐步增强');
  assert.ok(levels.quietest > -53 && levels.hush < -37 && levels.release > levels.hush + 5,
    `黑场未渐弱至残响或有断音：${levels.hush.toFixed(1)} / ${levels.quietest.toFixed(1)} dB RMS`);
  assert.ok(levels.pickup > levels.hush + 13, '缺少触地前的钢琴弱起');
  assert.ok(levels.hit > levels.flight + 4 && levels.hit > levels.before + 8, '触地齐奏不突出');
  assert.ok(levels.attacks >= 17, `齐奏中六连音起音不足：${levels.attacks}/30`);
  assert.ok(levels.answer > -34 && levels.swell > levels.after + 6 && levels.end < -50, '尾句或泛音回升缺失');

  const sync = async () => {
    await page.waitForFunction(() => {
      const a = document.querySelector('audio');
      return !a.paused && !a.seeking && Math.abs(a.currentTime - Number(document.querySelector('#now').textContent)) < .04;
    });
  };
  const seek = frame => page.locator('#seek').evaluate((el, n) => {
    el.value = n; el.dispatchEvent(new Event('input'));
  }, frame);
  await page.click('#sound');
  await sync();
  assert.ok(await audio.evaluate(a => !a.muted && a.currentTime < 1));
  await page.keyboard.press('m');
  assert.ok(await audio.evaluate(a => a.muted && !a.paused));
  await page.click('#sound');
  await page.locator('nav button').nth(3).click();
  await sync();
  assert.ok(await audio.evaluate(a => !a.muted && a.currentTime >= 6.14 && a.currentTime < 7));

  await seek(369);
  await page.click('#music');
  await checkTrack(false);
  assert.ok(await audio.evaluate(a => a.paused && Math.abs(a.currentTime - 6.15) < .001));
  await page.keyboard.press('ArrowRight');
  assert.ok(await audio.evaluate(a => a.paused && Math.abs(a.currentTime - 370/60) < .001));
  await page.keyboard.press('ArrowLeft');
  await page.keyboard.press('Space');
  await sync();
  for (const rate of ['.25', '.5', '.75', '1', '1.5', '2']) {
    await page.selectOption('#speed', rate);
    assert.equal(await audio.evaluate(a => a.playbackRate), +rate);
    await sync();
    if(rate==='.5'){
      const before = await audio.evaluate(a=>a.currentTime);
      await page.keyboard.press('b');
      await checkTrack(true);
      await sync();
      assert.ok(await audio.evaluate((a,t)=>a.playbackRate===.5 && Math.abs(a.currentTime-t)<.6, before));
    }
  }
  // 模拟切到后台再回来，不让测试窗口抢焦点。
  const hidden = value => page.evaluate(flag => {
    if (flag) Object.defineProperty(document, 'hidden', { configurable: true, value: true });
    else delete document.hidden;
    document.dispatchEvent(new Event('visibilitychange'));
  }, value);
  await hidden(true);
  assert.ok(await audio.evaluate(a => a.paused));
  await hidden(false);
  await sync();
  await page.click('#replay');
  await sync();
  assert.ok(await audio.evaluate(a => a.currentTime < 1 && !a.muted));

  await seek(665);
  await page.click('#play');
  await page.waitForFunction(() => document.querySelector('audio').currentTime < 1);
  await sync();
  await page.click('#loop');
  await seek(665);
  await page.click('#play');
  await page.waitForFunction(() => document.querySelector('audio').ended && document.querySelector('#now').textContent === '11.35');
  assert.equal(await page.locator('#play').getAttribute('aria-label'), '播放');
  // 在启动完成前连续暂停、重播和跳帧，最后只能停在指定帧。
  await page.evaluate(() => {
    for (const id of ['play', 'play', 'replay', 'next']) document.getElementById(id).click();
  });
  await page.waitForFunction(() => document.querySelector('audio').paused);
  assert.ok(await audio.evaluate(a => Math.abs(a.currentTime - 1/60) < .001));
  assert.equal(await page.locator('#error').textContent(), '');
  await browser.close();
  console.log('冰塔音效：离线内嵌、有声重播、配乐切换、静音、分镜、逐帧、变速、切后台、循环及停止通过。');
})();
