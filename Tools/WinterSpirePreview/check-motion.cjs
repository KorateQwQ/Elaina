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
  const { frames, cover, debris, landscape } = await page.evaluate(() => {
    const seek = document.querySelector('#seek');
    const gl = document.querySelector('canvas').getContext('webgl2');
    const { cut, hit, crush, passTail, plunge, tail } = spireTiming;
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
    const groupTiles = new Set(), groups = new Map();
    debris.instances = 0;
    debris.pieces = 0;
    debris.opening = { singles: [0, 0], groups: [0, 0] };
    // 塔底左右分别计数。九片组按所含轮廓计，排除透明度很低或已经失焦的冰片。
    const base = new Map(), sizes = [[], []];
    const paths = new Map(), airborne = new Map();
    let trackingAir = false;
    gl.bufferSubData = (target, offset, batch, start, length) => {
      upload(target, offset, batch, start, length);
      const pass = gl.getParameter(gl.CURRENT_PROGRAM);
      if (gl.getUniformLocation(pass, 'flakeTex') === null) return;
      const [cx, cy] = gl.getUniform(pass, gl.getUniformLocation(pass, 'lightOrigin'));
      for (let k = start; k < start + length; k += 9) {
        const type = batch[k + 5];
        if (type !== 2 && type !== 8) continue;
        const x = batch[k], y = batch[k + 1], r = batch[k + 3], angle = batch[k + 4];
        const key = batch[k + 6], aspect = batch[k + 2] / r;
        // 空中 lightOrigin 是塔尖。用相对坐标消掉震屏，再检查背离塔尖的运动。
        if (trackingAir && type === 2 && Math.abs(x) <= 800 && y >= 0 && y <= 800) {
          if (!airborne.has(key)) airborne.set(key, []);
          airborne.get(key).push({ i: frameIndex, x: x - cx, y: y - cy });
        }
        if (frameIndex >= hit * 60) {
          debris.instances++;
          debris.pieces += type === 8 ? 9 : 1;
          if (Math.abs(x - cx) < 380 && y >= cy - 225 && y <= cy && batch[k + 7] > .45 && batch[k + 8] === 0) {
            if (!base.has(frameIndex)) base.set(frameIndex, [0, 0]);
            base.get(frameIndex)[x < cx ? 0 : 1] += type === 8 ? 9 : 1;
            if (type === 2) sizes[frameIndex < (hit + .4) * 60 ? 0 : 1].push(r);
          }
          if (!(type === 8 ? groups : seen).has(key)) {
            const dx = x - cx, dy = y - cy;
            if (Math.abs(dx) > 355 || Math.abs(dy) > 105) {
              throw new Error(`第 ${frameIndex} 帧${type === 8 ? '九片组' : '单片'}超出塔底，偏移 (${dx.toFixed(1)}, ${dy.toFixed(1)})`);
            }
            // 触地后 0.1 秒内记录两侧的出生点，排除从中心飞到两侧的旧片。
            if (frameIndex <= hit * 60 + 6 && Math.abs(dx) > 200) {
              const sides = type === 8 ? debris.opening.groups : debris.opening.singles;
              sides[dx < 0 ? 0 : 1]++;
            }
          }
        }
        if (type === 8) {
          if (frameIndex < hit * 60 || batch[k + 8] !== 0) throw new Error('九片组进入空中或掠镜层');
          groupTiles.add(Math.floor(key * 6));
          if (!groups.has(key)) groups.set(key, { angle, aspect });
          const birth = groups.get(key);
          if (angle !== birth.angle || Math.abs(aspect - birth.aspect) > 1e-5) throw new Error('九片组发生旋转或拉伸');
          continue;
        }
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
    trackingAir = true;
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
    trackingAir = false;
    // 至少连续 0.1 秒留在画内。分别检查全程净位移和崩开后最后三帧间隔的方向。
    const drift = debris.drift = { tracks: 0, rising: 0, retreating: 0, lifted: 0 };
    const axis = frames[0].angle;
    for (const path of airborne.values()) {
      const first = path[0], last = path.at(-1);
      if (path.length < 7 || last.i - first.i !== path.length - 1) continue;
      drift.tracks++;
      const previous = path.at(-4);
      if (last.y < previous.y) drift.rising++;
      if (last.y < first.y) drift.lifted++;
      const back = (first.x - last.x) * Math.sin(axis) + (first.y - last.y) * Math.cos(axis);
      if (back > 12 * (last.i - first.i)) drift.retreating++;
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
    // 恢复正常背景，直接读最终合成。冰壁挡住了背景也可能仍有冰纹或辉光。
    for (const frame of cover) {
      if (frame.time < -.06 || frame.time > .08) continue;
      jump(frame.i);
      gl.readPixels(0, 0, gl.canvas.width, gl.canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
      let brightest = 0;
      for (let k = 0; k < pixels.length; k += 4) {
        brightest = Math.max(brightest, pixels[k], pixels[k + 1], pixels[k + 2]);
      }
      frame.brightest = brightest;
    }
    for (let i = Math.ceil((cut + .23) * 60); i / 60 < hit + crush; i++) {
      jump(i);
      if (i / 60 >= hit + .16 && i / 60 <= hit + crush - .2) {
        const pass = gl.getParameter(gl.CURRENT_PROGRAM);
        debris.minBlur = Math.min(debris.minBlur, gl.getUniform(pass, gl.getUniformLocation(pass, 'blur')));
      }
    }
    const landed = [...seen.values()].filter(piece => piece.start >= hit * 60);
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
    debris.groupTiles = groupTiles.size;
    debris.peakSide = Math.max(...[...base.values()].flat());
    debris.median = sizes.map(list => list.sort((a,b) => a-b)[Math.floor(list.length / 2)]);
    // 跳帧读取真实画面，不把复查时重画的粒子计入上面的整段统计。
    gl.bufferSubData = upload;
    const { width, height } = gl.canvas;
    const read = (t, rows) => {
      jump(Math.round(t * 60));
      const rgb = new Uint8Array(width * rows * 4);
      gl.readPixels(0, 0, width, rows, gl.RGBA, gl.UNSIGNED_BYTE, rgb);
      return rgb;
    };
    const difference = (a, b) => {
      let sum = 0;
      for (let k = 0; k < a.length; k += 4) {
        for (let c = 0; c < 3; c++) sum += Math.abs(a[k + c] - b[k + c]);
      }
      return sum * 4 / (3 * a.length);
    };
    // 比较冰壁刚退去和塔尖入画前的下三成画面，允许少量飞冰掠过。
    const rows = Math.floor(.3 * height), firstIce = read(cut + passTail, rows);
    const lastIce = read(hit - plunge - .03, rows);
    let blue = 0;
    for (let k = 0; k < firstIce.length; k += 4) blue += firstIce[k + 2] - firstIce[k];
    const end = hit + crush, start = read(0, height);
    const landscape = {
      iceChange: difference(firstIce, lastIce), blue: blue / (width * rows),
      remnants: difference(start, read(end + .65, height)),
      returned: difference(start, read(end + tail, height)),
      replay: difference(firstIce, read(cut + passTail, rows))
    };
    if (gl.getError() !== gl.NO_ERROR) throw new Error('WebGL 采样失败');
    return { frames, cover, debris, landscape };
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
  const { tracks, lifted, rising, retreating } = debris.drift;
  console.log(`穿云碎冰连续轨迹 ${tracks} 条，其中 ${retreating} 条快速退向塔后，${lifted} 条净上移，${rising} 条离场前上升。`);
  assert.ok(tracks >= 500, '穿云时可持续跟踪的碎冰过少');
  assert.ok(retreating >= .95 * tracks, '逆风没有沿塔轴带走碎片');
  assert.ok(lifted >= .9 * tracks && rising >= .95 * tracks, '下缘碎冰未被风卷起');
  for (const { i, time, coverage } of cover) {
    if (Math.abs(time) <= .05) assert.equal(coverage, 1, `切镜第 ${i} 帧冰壁没有完整遮住背景`);
  }
  assert.ok(cover[0].coverage < .9 && cover.at(-1).coverage === 0, '冰山未从入镜连续运动至出镜');
  assert.ok(cover.filter(f => f.time > 0 && f.coverage > 0 && f.coverage < 1).length >= 3, '冰壁突然消失');
  const blackout = cover.filter(f => f.brightest !== undefined);
  assert.ok(blackout.length >= 8, '未覆盖贴镜黑场');
  for (const frame of blackout) {
    assert.equal(frame.coverage, 1, `第 ${frame.i} 帧贴镜时冰壁未铺满画面`);
    assert.equal(frame.brightest, 0, `第 ${frame.i} 帧贴镜时仍可见亮色`);
  }
  console.log(`切镜前后冰山本体完全遮挡 ${cover.filter(f => f.coverage === 1).length} 帧，连续 ${blackout.length} 帧全黑。`);
  assert.ok(landscape.iceChange < 8 && landscape.blue > 90, '冰壁退去时冰面尚未铺满');
  assert.ok(landscape.returned < 9, '白屏后未恢复开场环境');
  assert.ok(landscape.remnants > landscape.returned + 4 && landscape.remnants < 30, '战场上的雪雾没有正常消散');
  assert.ok(landscape.replay < .1, '拖动进度条后冰面改变');
  console.log('冰面完整、白屏后回到原景、余雪消散和回放检查通过。');
  console.log(`触地至白屏前累计提交 ${debris.instances} 个碎冰实例，包含 ${debris.pieces} 片，覆盖 ${debris.groupTiles} 种九片组。`);
  assert.equal(debris.groupTiles, 6, '九片组图集分帧未覆盖');
  // 首波和持续碾压分别验证单片尺寸，同时限制单侧堆叠，避免靠堆小片补密度。
  console.log(`塔底首波与后续单片半长中位数为 ${debris.median.map(r => r.toFixed(1)).join('、')}，单侧峰值 ${debris.peakSide} 片。`);
  assert.ok(debris.median.every(r => r >= 16 && r <= 30), '塔底主片过小或过大');
  assert.ok(debris.peakSide <= 75, '塔底单侧碎冰过度堆叠');
  assert.ok(debris.instances < 12000 && debris.pieces < 20000, '碾压段碎冰过密');
  assert.equal(debris.tiles, 24, '图集分帧未覆盖');
  assert.equal(debris.rotated, 0, '冰片发生平面旋转');
  assert.equal(debris.flipped, 0, '冰片发生翻转或拉伸');
  const { singles, groups } = debris.opening;
  console.log(`首波距爆心横向超过 200 的左右两侧分别有 ${singles.join('、')} 个单片和 ${groups.join('、')} 个九片组。`);
  assert.ok(singles.every(n => n >= 5) && groups.every(n => n >= 1), '首波单片或九片组过于集中，未覆盖接触面两侧');
  assert.ok(debris.rays >= 80 && debris.rays <= 150, '近景跟随碎片过少或过密');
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
