'use strict';

const deathFilm = (() => {
  const fps = 60, start = 2 * fps, gone = start + 90, end = start + 252;
  const W = 432, H = 240, floor = 188, zoom = 2;
  const { cell, wings, FlapSpeed, SizeMin, SizeMax } = deathAssets;
  const { sin, cos, PI, floor: int, round, min, max } = Math;
  const clamp = x => max(0, min(1, x));
  const mix = (a, b, t) => a + (b - a) * t;
  function smooth(t) { t = clamp(t); return t * t * (3 - 2 * t); }
  function random(i) {
    i = Math.imul(i ^ (i >>> 16), 0x7feb352d);
    i = Math.imul(i ^ (i >>> 15), 0x846ca68b);
    return ((i ^ (i >>> 16)) >>> 0) / 4294967296;
  }

  function surface(w, h, options) {
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    return canvas.getContext('2d', options);
  }

  // 每幅姿势独立排序，同一腰点坐标的噪声保持不动。进度只取决于死亡年龄。
  function readFrames(image) {
    const sheet = surface(cell, image.height, {willReadFrequently: true});
    sheet.drawImage(image, 0, 0);
    return Array.from({length: image.height / cell}, (_, id) => {
      const src = sheet.getImageData(0, id * cell, cell, cell);
      const pixels = [];
      for (let i = 0; i < cell * cell; i++) {
        const p = 4 * i;
        if (!src.data[p + 3]) continue;
        const x = i % cell - cell / 2, y = int(i / cell) - cell / 2;
        const edge = -x + .19 * y + 2.6 * sin(y * .49 + x * .32) + 1.8 * sin(x * .64 - y * .31)
                   + 4.1 * (random(i) - .5) + 3 * (random(int(i / 2)) - .5);
        pixels.push({p, x, y, edge});
      }
      pixels.sort((a, b) => a.edge - b.edge);
      pixels.forEach((pixel, i) => {
        pixel.tick = start + int(i / pixels.length * (gone - start));
      });
      return {src, pixels};
    });
  }

  // 与平地共用动作与消融时间。高空镜头跟着腰点下落，到地面时转为固定构图。
  function prepare(scene, frames) {
    const {path, impact} = deathAssets[scene];
    const [lastX, lastY] = path.at(-1);
    const poses = Array.from({length: end + 1}, (_, tick) => {
      const [wx, wy, id] = path[min(tick, path.length - 1)];
      const x = round(W / 2 + .39 * (wx - lastX));
      const launch = min(0, wy - path[0][1]);
      const y = scene === 'air' ? round(mix(123 + launch, floor + lastY * zoom, smooth((tick - impact + 52) / 52)))
                                : floor + wy * zoom + round(24 * smooth(-launch / 46));
      const groundY = y - wy * zoom;
      return {x, y, wy, groundY, frame: frames[id],
        skyX: round(-96 - (wx - lastX) * .2), skyY: -112 + round(min(110, (lastY - wy) * .062)),
        grassX: round(-96 - min(90, (wx - lastX) * .91))};
    });

    // 已经离身的像素沿发射时的速度继续运动，逐渐脱离下坠气流。缓存累计位移以支持任意跳帧。
    const wake = [];
    const motes = [];
    for (let tick = start; tick < gone; tick++) {
      const pose = poses[tick], row = wake[tick] = [0];
      for (let t = tick + 1; t <= max(tick, impact); t++) {
        const step = (poses[t].wy - poses[t - 1].wy) * zoom;
        row.push(max(-76 * zoom, row.at(-1) - step * (1 - Math.exp(-(t - tick) / 125))));
      }
      for (const pixel of pose.frame.pixels) {
        if (pixel.tick !== tick) continue;
        const seed = (tick - start) * 17083 + pixel.p;
        const r = n => random(seed + n);
        const lift = r(1), life = 13 + lift ** 2 * 79 + r(2) * 13;
        motes.push({tick, life, x: (pixel.x + .5) * zoom, y: (pixel.y + .5) * zoom,
          drift: (r(3) - .43) * (13 + lift * 68) + pixel.x * .49,
          rise: 4 + lift * lift * (44 + 65 * r(4)) + r(5) * 10,
          wobble: 2 + 8 * r(6), phi: r(7) * 2 * PI, size: .7 + 1.52 * r(8),
          shine: r(9), tint: r(10), curl: 4 + r(11) * 5});
      }
    }

    // 出生帧、终点位移、寿命、飞行摆幅和相对翼展。窄轮廓上逐只放飞，避免挤成一团。
    const wingDrift = .28;
    const flights = [
      [ 0,   79, -119, 122,  8, .80], [10,  -34, -146, 123, 10, .95],
      [23,  119,  -67, 124, 12, .68], [35, -120, -109, 125, 10, .85],
      [45,   49, -136, 127, 12, .88], [56,  -77,  -69, 115, 11, .95],
      [67,   99, -104, 116, 12, .62], [75,  -32, -129, 127,  7, .73],
      [86,   58, -131, 145, 12, 1.04]
    ].map(([offset, dx, dy, life, sway, size], i) => {
      const tick = start + offset;
      const candidates = poses[tick].frame.pixels.filter(p => p.tick === tick);
      const source = candidates.reduce((a, b) => a.y <= b.y ? a : b);
      const y = (source.y + .5) * zoom;
      const top = 26 - (floor + lastY * zoom + y + wake[tick].at(-1) * wingDrift);
      return {tick, life, dx, dy: max(dy, top), sway, x: (source.x + .5) * zoom, y,
        radius: mix(SizeMin, SizeMax, random(751 + i)) * size,
        phase: random(961 + i) * PI * 2, rate: FlapSpeed * (.74 + .24 * random(287 + i))};
    });
    return {poses, wake, motes, flights, wingDrift};
  }

  function butterflyPosition(b, age) {
    const t = clamp(age / b.life), p = b.phase;
    const beat = p + age * b.rate;
    const swing = sin(p + 7.5 * t) - sin(p);
    const x = b.x + b.dx * (t + .08 * sin(PI * t)) + b.sway * swing * smooth(t * 5) + 2 * (sin(beat * .5) - sin(p * .5));
    const y = b.y + b.dy * (t + .055 * sin(PI * t)) - 1.8 * (sin(beat) - sin(p)) - 3.5 * swing;
    return {x, y};
  }

  // 使用火龙卷预览器的 14 浮点姿态。轴顺序与 FNA 的 RotationY * RotationX * RotationZ 一致。
  function drawWings(ctx, b, age, alpha, glow) {
    const beat = b.phase + age * b.rate;
    const yaw = .64 * sin(b.phase + age * .052), pitch = -.2;
    const prev = butterflyPosition(b, max(0, age - 3));
    const next = butterflyPosition(b, age + 3);
    const lean = max(-.88, min(.88, Math.atan2(prev.x - next.x, max(5, prev.y - next.y))));
    const a = cos(yaw), d = sin(yaw), e = cos(pitch), f = sin(pitch), g = cos(lean), h = sin(lean);
    const size = b.radius * (.23 + .77 * smooth(age / 14)) * (.42 + .58 * smooth((b.life - age) / 28));
    const data = [0, 0, size, beat, alpha,
      a*g-d*f*h, a*h+d*f*g, -d*e, -e*h, e*g, f, d*g+a*f*h, d*h-a*f*g, a*e];
    glow(0, 0, size * 4.3, .38 * alpha);
    ctx.lineJoin = ctx.lineCap = 'round';
    let index = 0;
    projectWings(data, 0, data.length, wings, zoom, (path, count, radius) => {
      ctx.beginPath();
      ctx.moveTo(path[0] - 300, path[1] - 290);
      for (let j = 1; j < count; j++) ctx.lineTo(path[j * 2] - 300, path[j * 2 + 1] - 290);
      if (index === 0 || index === 3) {
        ctx.fillStyle = '#ff72bc';
        ctx.globalAlpha = .23 * alpha;
        ctx.fill();
      }
      ctx.globalAlpha = .2 * alpha;
      ctx.strokeStyle = '#fa388d';
      ctx.lineWidth = radius * 3.6;
      ctx.stroke();
      ctx.globalAlpha = .91 * alpha;
      ctx.strokeStyle = '#ff81bc';
      ctx.lineWidth = radius * 1.54;
      ctx.stroke();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = '#ffe5f1';
      ctx.lineWidth = radius * .72;
      ctx.stroke();
      index++;
    });
    ctx.globalAlpha = 1;
  }

  function renderer(canvas, sky, moss, atlas) {
    const ctx = canvas.getContext('2d', {alpha: false});
    const frames = readFrames(atlas);
    const scenes = {ground: prepare('ground', frames), air: prepare('air', frames)};
    wings.scratch = new Float32Array(2 * max(...wings.Paths.map(p => p.length)));
    const mask = surface(cell, cell), buffer = mask.createImageData(cell, cell);
    const halo = surface(96, 96), gradient = halo.createRadialGradient(48,48,0,48,48,48);
    gradient.addColorStop(0, '#ff91be');
    gradient.addColorStop(.18, '#ff468bad');
    gradient.addColorStop(.46, '#f5318347');
    gradient.addColorStop(1, '#e0246900');
    halo.fillStyle = gradient;
    halo.fillRect(0,0,96,96);
    function glow(x, y, r, alpha, ry = r) {
      if (alpha <= 0) return;
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = alpha;
      ctx.drawImage(halo.canvas, x-r, y-ry, 2*r, 2*ry);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    function glint(x, y, r, alpha) {
      glow(x, y, r * 2.2, alpha * .45);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = '#fff1f4';
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const angle = i * PI / 4, size = i % 2 ? r * .19 : r;
        ctx.lineTo(x + .75 * size * cos(angle), y + size * sin(angle));
      }
      ctx.fill();
      ctx.globalAlpha = 1;
    }
    function body(pose, tick) {
      if (tick >= gone) return;
      const {src, pixels} = pose.frame;
      const data = buffer.data;
      data.set(src.data);
      if (tick >= start) {
        const ramp = .5 + .5 * smooth((tick - start) / 7);
        for (const {p, tick: birth} of pixels) {
          const left = birth - tick;
          if (left <= 0) { data[p + 3] = 0; continue; }
          if (left > 16) break;
          const pink = ramp * smooth(1 - left / 16), core = smooth(1 - left / 6);
          data[p] = mix(data[p], 255, pink);
          data[p + 1] = mix(data[p + 1], 115 + 130 * core, pink);
          data[p + 2] = mix(data[p + 2], 177 + 73 * core, pink);
        }
      }
      mask.putImageData(buffer, 0, 0);
      ctx.drawImage(mask.canvas, -cell * zoom / 2, -cell * zoom / 2, cell * zoom, cell * zoom);
    }

    function draw(tick, scene) {
      const {poses, wake, motes, flights, wingDrift} = scenes[scene];
      const pose = poses[tick];
      const {x, y, groundY} = pose;
      ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(sky, pose.skyX, pose.skyY);
      if (groundY < H + 30) ctx.drawImage(moss, pose.grassX, groundY - 28);
      // 仅远景有冷色微光，触发前不出现附着角色的特效。
      for (let i = 0; i < 24; i++) {
        const x0 = 10 + random(112+i) * 411 + 4 * sin(tick * .014 + i);
        const y0 = 120 + random(411+i) * 59 + 5 * cos(tick * .021 + i) + pose.skyY + 112;
        ctx.globalAlpha = .18 + .32 * (.5 + .5 * sin(i + tick * .046));
        ctx.fillStyle = '#a2dbff';
        ctx.fillRect(x0, y0, 1, 1);
      }
      ctx.globalAlpha = 1;
      if (groundY < H && tick < gone) {
        ctx.fillStyle = '#090e24';
        ctx.globalAlpha = .62 * smooth((gone - tick) / 59) * clamp(1 + pose.wy / 68);
        ctx.beginPath();
        ctx.ellipse(x - 6, groundY, 53, 4, 0, 0, PI * 2);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
      ctx.save();
      ctx.translate(x, y);
      const t = tick - start;
      const edgeX = 45 - 90 * clamp(t / (gone - start));
      const illumination = smooth((t + 1) / 12) * smooth((gone + 29 - tick) / 49);
      glow(edgeX * .8, 0, 66, .44 * illumination, 47);
      glow(edgeX * .8, groundY - y, 87, .44 * illumination, 13);
      body(pose, tick);
      if (tick < start) { ctx.restore(); return; }
      // 贴图与碎片共享同一释放时刻。粒子离身后不再引用之后的换帧像素。
      function anchor(birth) {
        const row = wake[birth];
        return row[min(tick - birth, row.length - 1)];
      }
      for (const m of motes) {
        const age = tick - m.tick;
        if (age < 0) break;
        if (age >= m.life) continue;
        const u = age / m.life, drift = smooth(u);
        const px = m.x + m.drift * u + m.wobble * (sin(m.curl*u + m.phi) - sin(m.phi)) * u;
        const py = m.y + anchor(m.tick) * .72 - m.rise * (.68*u + .32*drift) + 1.35*sin(m.phi + 8*u)*u;
        const twinkle = .5 + .5 * sin(age * .315 + m.phi);
        const opacity = smooth((1 - u) * 2.1) * (1 - .52 * drift * twinkle);
        const size = mix(zoom, m.size * (1 - .54 * u), smooth(age / 8));
        if (m.shine > .68 || age < 3) glow(px, py, 4 + size * 1.35, opacity * (.13 + .16 * twinkle));
        ctx.globalAlpha = opacity;
        ctx.fillStyle = age < 4 || m.tint < .24 ? '#fff1f4' : m.tint < .45 ? '#ffc3de' : m.tint < .82 ? '#ff87b9' : '#df95fb';
        ctx.fillRect(px - size / 2, py - size / 2, size, size);
        ctx.globalAlpha = 1;
        if (m.shine > .947 && twinkle > .71) glint(px, py, 2.1 + m.shine * 2.1, opacity * smooth((twinkle - .71) / .29));
      }
      for (const b of flights) {
        const age = tick - b.tick;
        if (age < 0 || age >= b.life + 15) continue;
        const alpha = smooth((age + 1) / 10) * smooth((b.life - age) / 30);
        const lift = anchor(b.tick) * wingDrift;
        const pos = butterflyPosition(b, age);
        for (let j = 1; j <= 7; j++) {
          const prevAge = age - j * 2;
          if (prevAge < 0 || prevAge >= b.life) continue;
          const prev = butterflyPosition(b, prevAge);
          const spark = (1 - j / 8) * smooth(prevAge / 12) * smooth((b.life - prevAge) / 14);
          const dx = prev.x + j * .54 * sin(j * 21 + b.phase), dy = prev.y + lift + j * .45;
          glow(dx, dy, 3.8, .19 * spark);
          ctx.globalAlpha = spark * .86;
          ctx.fillStyle = '#ffb6dc';
          ctx.fillRect(dx - .56, dy - .56, 1.12, 1.12);
          ctx.globalAlpha = 1;
        }
        if (alpha > 0) {
          ctx.save();
          ctx.translate(pos.x, pos.y + lift);
          drawWings(ctx, b, age, alpha, glow);
          ctx.restore();
        }
        const flash = smooth((age - b.life + 24) / 18) * smooth((b.life + 9 - age) / 14);
        if (flash > 0) glint(pos.x, pos.y + lift, 4.4, flash);
      }
      ctx.restore();
    }
    return draw;
  }
  return {renderer, fps, start, gone, end};
})();
