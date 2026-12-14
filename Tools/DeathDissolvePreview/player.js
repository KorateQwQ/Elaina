'use strict';

(async () => {
  const root = document.getElementById('elaina-dusk');
  const find = selector => root.querySelector(selector);
  const {renderer, fps, start, gone, end} = deathFilm;
  const sky = find('[data-sky]'), moss = find('[data-moss]'), atlas = new Image();
  atlas.src = 'data:image/png;base64,' + deathAssets.sheet;
  await Promise.all([sky.decode(), moss.decode(), atlas.decode()]);
  const canvas = find('canvas'), draw = renderer(canvas, sky, moss, atlas);
  const scrub = find('input'), clock = find('[data-time]'), phase = find('[data-phase]');
  const play = find('[data-play]'), slow = find('[data-slow]');
  const buttons = root.querySelectorAll('[data-scene]');
  scrub.max = end;
  find('.cue').style.left = `${100 * start / end}%`;
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let scene = 'ground', half = false, playing = !reduceMotion;
  let position = reduceMotion ? start + 57 : 0, last = null, painted = -1, pending = 0;

  function paint(force = false) {
    const tick = Math.floor(position);
    if (!force && tick === painted) return;
    draw(tick, scene);
    painted = tick;
    scrub.value = tick;
    clock.textContent = `${(tick / fps).toFixed(2)} 秒`;
    scrub.setAttribute('aria-valuetext', clock.textContent);
    const falling = tick < deathAssets[scene].impact;
    const label = tick < start ? (falling ? '击飞与坠落' : '已落地') :
      tick < gone ? (falling ? '下坠中消融' : '身体消融') : tick < end - 12 ? '粉蝶飘散' : '消散完毕';
    if (phase.textContent !== label) phase.textContent = label;
  }
  function schedule() {
    if (!pending && playing && !document.hidden) pending = requestAnimationFrame(advance);
  }
  function advance(now) {
    pending = 0;
    if (!playing || document.hidden) return;
    if (last !== null) position = (position + (now - last) * fps / (half ? 2000 : 1000)) % end;
    last = now;
    paint();
    schedule();
  }
  function update() {
    last = null;
    const action = playing ? '暂停' : '播放';
    play.setAttribute('aria-label', action);
    play.querySelector('span').textContent = action;
    play.querySelector('path').setAttribute('d', playing ? 'M3 2h3v12H3zm7 0h3v12h-3z' : 'M3 1.5L14 8 3 14.5Z');
    slow.setAttribute('aria-pressed', String(half));
    for (const button of buttons) button.setAttribute('aria-pressed', String(scene === button.dataset.scene));
    paint(true);
    schedule();
  }
  function restore(state) {
    const choice = state?.modelContent;
    const view = state?.privateContent;
    if (choice?.scene === 'air' || choice?.scene === 'ground') scene = choice.scene;
    if (typeof view?.half === 'boolean') half = view.half;
    if (typeof view?.playing === 'boolean') playing = view.playing;
    if (Number.isInteger(view?.tick) && view.tick >= 0 && view.tick <= end) position = view.tick;
    update();
  }
  function save() {
    if (window.openai?.setWidgetState) {
      window.openai.setWidgetState({modelContent: {scene}, privateContent: {half, playing, tick: Math.floor(position)}});
    }
  }
  play.onclick = () => { playing = !playing; update(); save(); };
  slow.onclick = () => { half = !half; update(); save(); };
  find('[data-replay]').onclick = () => { position = 0; playing = true; update(); save(); };
  find('[data-start]').onclick = () => { position = start; update(); save(); };
  scrub.oninput = () => { position = scrub.valueAsNumber; playing = false; update(); };
  scrub.onchange = save;
  for (const button of buttons) button.onclick = () => {
    if (scene === button.dataset.scene) return;
    scene = button.dataset.scene;
    if (playing) position = start - .75 * fps;
    update();
    save();
  };
  window.addEventListener('openai:set_globals', event => {
    const state = event.detail?.globals?.widgetState;
    if (state) restore(state);
  });
  document.addEventListener('visibilitychange', () => { last = null; schedule(); });
  function fit() {
    const scale = window.devicePixelRatio;
    const size = Math.max(1, Math.round(canvas.getBoundingClientRect().width * scale / 9));
    if (canvas.width === size * 9) return;
    canvas.width = 9 * size;
    canvas.height = 5 * size;
    paint(true);
  }
  new ResizeObserver(fit).observe(canvas);
  window.addEventListener('resize', fit);
  fit();
  restore(window.openai?.widgetState);
})();
