// NODE_PATH 指向已安装 playwright 的 node_modules；可传旧版 HTML 复现停顿。
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, reducedMotion: 'reduce' });
  page.on('pageerror', error => { throw error; });
  await page.goto(pathToFileURL(process.argv[2] || path.join(__dirname, 'index.html')).href);
  const { frames, cover, debris } = await page.evaluate(() => {
    const seek = document.querySelector('#seek');
    const gl = document.querySelector('canvas').getContext('webgl2');
    const { cut, hit, crush } = spireTiming;
    const frames = [], cover = [];
    let frameIndex = -1;
    const jump = i => {
      frameIndex = i;
      seek.value = i;
      seek.dispatchEvent(new Event('input'));
    };
    // 跟踪真正提交给 GPU 的冰片实例。同一出生种子的投影长度可变，角度和宽高比不可变。
    const upload = gl.bufferSubData.bind(gl), seen = new Map(), tiles = new Set();
    const debris = { count: 0, rotated: 0, flipped: 0, minBlur: 1, rays: 0, deviation: 0, reversals: 0 };
    const paths = new Map();
    gl.bufferSubData = (target, offset, batch, start, length) => {
      upload(target, offset, batch, start, length);
      const pass = gl.getParameter(gl.CURRENT_PROGRAM);
      if (gl.getUniformLocation(pass, 'flakeTex') === null) return;
      const [cx, cy] = gl.getUniform(pass, gl.getUniformLocation(pass, 'lightOrigin'));
      for (let k = start; k < start + length; k += 9) {
        if (batch[k + 5] !== 2) continue;
        const x = batch[k], y = batch[k + 1], r = batch[k + 3], angle = batch[k + 4];
        const key = batch[k + 6], aspect = batch[k + 2] / r;
        tiles.add(Math.floor(key * 24));
        if (!seen.has(key)) seen.set(key, {
          x: Math.abs(x - cx), y: Math.abs(y - cy), angle, aspect, initial: r,
          start: frameIndex, radius: 0, focus: 0
        });
        const birth = seen.get(key);
        if (angle !== birth.angle) debris.rotated++;
        if (Math.abs(aspect - birth.aspect) > 1e-5) debris.flipped++;
        // 脱离画面震动测位移。保留失焦前的起飞段，否则会漏掉先抛起再折返的轨迹。
        if (frameIndex >= hit * 60) {
          if (!paths.has(key)) paths.set(key, []);
          paths.get(key).push([x - cx, y - cy, batch[k + 8]]);
        }
        // 只统计中心还在画内的尺寸，排除已经越过镜头、仅软边仍在画内的帧。
        if (Math.abs(x) <= 800 && y >= 0 && y <= 800 && r > birth.radius) {
          birth.radius = r;
          birth.peak = frameIndex;
          birth.focus = batch[k + 8];
        }
      }
    };
    // 从冰塔穿云开始读实际合成 pass，不把镜头的震动误作山体自身的运动。
    document.querySelectorAll('nav button')[1].click();
    for (let i = +seek.value; i / 60 < cut; i++) {
      jump(i);
      const pass = gl.getParameter(gl.CURRENT_PROGRAM);
      const read = name => gl.getUniform(pass, gl.getUniformLocation(pass, name));
      const [x, y, depth, angle] = read('tower');
      const [pitch, spin] = read('lens');
      const frame = { i, depth, angle, pitch, spin, blur: read('blur'), drop: read('drop') };
      const center = gl.getUniformLocation(pass, 'opticalCenter');
      if (center !== null) {
        const [cx, cy] = gl.getUniform(pass, center);
        frame.cx = cx;
        frame.cy = cy;
        frame.transverse = (x - cx) * Math.cos(angle) - (y - cy) * Math.sin(angle);
      }
      frames.push(frame);
    }
    // 染红山体后方的背景，在冰山深度绘制之后、任何粒子或全屏滤镜之前检查漏色。
    const draw = gl.drawArrays.bind(gl), pixels = new Uint8Array(gl.canvas.width * gl.canvas.height * 4);
    let coverage;
    gl.drawArrays = (mode, first, count) => {
      draw(mode, first, count);
      if (!gl.getParameter(gl.FRAMEBUFFER_BINDING)) return;
      if (!gl.isEnabled(gl.DEPTH_TEST)) {
        gl.clearColor(1, 0, 0, 1);
        gl.clear(gl.COLOR_BUFFER_BIT);
        return;
      }
      gl.readPixels(0, 0, gl.canvas.width, gl.canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
      let red = 0;
      for (let k = 0; k < pixels.length; k += 4) {
        if (pixels[k] === 255 && !pixels[k + 1] && !pixels[k + 2]) red++;
      }
      coverage = 1 - red * 4 / pixels.length;
    };
    for (let i = Math.floor((cut - .16) * 60); i <= Math.floor((cut + .23) * 60); i++) {
      coverage = 0;
      jump(i);
      cover.push({ i, time: i / 60 - cut, coverage });
    }
    gl.drawArrays = draw;
    for (let i = Math.ceil((cut + .23) * 60); i / 60 < hit + crush; i++) {
      jump(i);
      if (i / 60 >= hit + .16 && i / 60 <= hit + crush - .2) {
        const pass = gl.getParameter(gl.CURRENT_PROGRAM);
        debris.minBlur = Math.min(debris.minBlur, gl.getUniform(pass, gl.getUniformLocation(pass, 'blur')));
      }
    }
    const landed = [...seen.values()].filter(piece => piece.start >= hit * 60);
    debris.strays = landed.filter(piece => piece.x > 355 || piece.y > 105).length;
    debris.flybys = landed.filter(piece => piece.radius > 42).sort((a, b) => a.peak - b.peak);
    for (const path of paths.values()) {
      // 只检查有近景失焦的主片、跟随碎片和迎面小片。地面碎屑本来就该下落。
      if (path.length < 3 || !path.some(([, , blur]) => blur > 0)) continue;
      const [x0, y0] = path[0], [x1, y1] = path.at(-1);
      const dx = x1 - x0, dy = y1 - y0, length = Math.hypot(dx, dy);
      if (!length) throw new Error('近景冰片原路折返或静止');
      debris.rays++;
      let previous = 0;
      for (const [x, y] of path) {
        const distance = ((x - x0) * dx + (y - y0) * dy) / length;
        const offset = Math.abs((x - x0) * dy - (y - y0) * dx) / length;
        debris.deviation = Math.max(debris.deviation, offset);
        if (distance < previous - .01) debris.reversals++;
        previous = distance;
      }
    }
    debris.count = seen.size;
    debris.tiles = tiles.size;
    if (gl.getError() !== gl.NO_ERROR) throw new Error('WebGL 采样失败');
    return { frames, cover, debris };
  });
  await browser.close();
  assert.ok(frames.length >= 60);
  for (const [i, frame] of frames.entries()) {
    const at = `第 ${frame.i} 帧`;
    for (const key of ['angle', 'pitch', 'spin']) assert.equal(frame[key], frames[0][key], `${at} 视角改变`);
    if (i) {
      assert.ok(frame.depth < frames[i - 1].depth, `${at} 推进停止`);
      assert.ok(frame.drop > frames[i - 1].drop, `${at} 云层停止`);
    }
  }
  for (const [i, frame] of frames.entries()) {
    const at = `第 ${frame.i} 帧`;
    assert.ok(frame.blur > .01, `${at} 径向模糊中断`);
    assert.ok(Number.isFinite(frame.transverse), `${at} 缺少独立的镜头偏移`);
    if (i < 11) continue;
    const window = frames.slice(i - 11, i + 1);
    const span = key => {
      const values = window.map(f => f[key]);
      return Math.max(...values) - Math.min(...values);
    };
    assert.ok(Math.hypot(span('cx'), span('cy')) > 12, `${at} 前 0.2 秒镜头过静`);
    assert.ok(span('transverse') > 5, `${at} 前 0.2 秒山体缺少独立震颤`);
  }
  console.log(`空中段 ${frames.length} 帧：视角固定，持续逼近、模糊、震屏及山体震颤通过。`);
  for (const { i, time, coverage } of cover) {
    if (Math.abs(time) <= .05) assert.equal(coverage, 1, `切镜第 ${i} 帧冰壁没有完整遮住背景`);
  }
  assert.ok(cover[0].coverage < .9 && cover.at(-1).coverage === 0, '冰山未从入镜连续运动至出镜');
  assert.ok(cover.filter(f => f.time > 0 && f.coverage > 0 && f.coverage < 1).length >= 3, '冰壁突然消失');
  console.log(`切镜前后冰山本体完全遮挡 ${cover.filter(f => f.coverage === 1).length} 帧。`);
  assert.equal(debris.tiles, 24, '图集分帧未覆盖');
  assert.equal(debris.rotated, 0, '冰片发生平面旋转');
  assert.equal(debris.flipped, 0, '冰片发生翻转或拉伸');
  assert.equal(debris.strays, 0, '存在未从冰柱底部崩出的碎片');
  assert.ok(debris.rays > 200, '没有覆盖足够的近景跟随碎片');
  assert.ok(debris.deviation < .01, `贴镜轨迹偏离直线 ${debris.deviation.toFixed(3)} 像素`);
  assert.equal(debris.reversals, 0, '贴镜冰片中途折返');
  console.log(`近景 ${debris.rays} 条直线轨迹，最大偏移 ${debris.deviation.toFixed(5)} 像素，无折返。`);
  const passes = debris.flybys;
  assert.equal(passes.length, 9, '应有九次明显掠镜，其余碎屑保持小尺寸');
  for (const piece of passes) {
    assert.ok(piece.x < 145 && piece.y < 65 && piece.initial < 18, `第 ${piece.start} 帧近景片未从接触点起飞`);
    assert.ok(piece.radius > 115 && piece.radius < 320 && piece.focus > .9, `第 ${piece.peak} 帧贴镜缩放或失焦异常`);
    assert.ok(piece.peak - piece.start >= 10, '碎片突然出现在镜头前');
  }
  const gaps = passes.slice(1).map((piece, i) => piece.peak - passes[i].peak);
  assert.ok(gaps.every((gap, i) => gap > 0 && (!i || gap <= gaps[i-1] + 1)), '实际掠镜节奏未逐步加快');
  assert.ok(gaps[0] >= 10 && gaps.at(-1) <= 5, '首尾掠镜频率反差不足');
  assert.ok(debris.minBlur >= .07, '碾压期间径向模糊中断');
  console.log(`碎冰 ${debris.count} 组，${debris.tiles} 种轮廓，无旋转或翻面。贴镜峰值间隔：${gaps.join('、')} 帧。`);
})();
