/* Deterministic scene timeline for the decode-chassis video.
 *
 * A scene page builds its animations with the `tl` helpers below. Nothing plays on its own: the renderer calls
 * window.seek(t) for every frame (t in seconds), which sets every Web Animation's currentTime and every custom
 * progress callback, then takes a screenshot. In a normal browser, ?play=1 plays the scene in real time (for preview).
 *
 * Times: a number (seconds), or a cue string "c3" / "c3+0.6" / "c3-0.2" = the start of narration sentence 3
 * (0-based) plus an offset. Cues come from window.CUES (sentence start times) injected by the renderer, or from the
 * scene's own fallback. window.DUR = scene length in seconds.
 */
(function () {
  const anims = [];      // {a: Animation}
  const fns = [];        // {start, dur, f(p, t)}
  window.CUES = window.CUES || [];
  window.DUR = window.DUR || 10;

  function T(at) {
    if (typeof at === 'number') return at;
    const m = /^c(\d+)([+-][\d.]+)?$/.exec(String(at).trim());
    if (!m) throw new Error('bad time ' + at);
    const n = +m[1], c = window.CUES[n];
    if (c === undefined) throw new Error('no cue ' + n + ' (have ' + window.CUES.length + ')');
    let off = m[2] ? parseFloat(m[2]) : 0;
    // Scenes were timed against a reference narration (window.CUES_REF, the earlier voice). A positive offset inside
    // line n is stretched by that line's length ratio (new / reference), so beats keep their place within the sentence.
    const R = window.CUES_REF;
    if (R && R.cues && R.cues.length === window.CUES.length && off > 0) {
      const len = (cs, d, i) => (i + 1 < cs.length ? cs[i + 1] : d) - cs[i];
      off *= len(window.CUES, window.DUR, n) / len(R.cues, R.dur, n);
    }
    return c + off;
  }
  const els = (sel) => (typeof sel === 'string' ? Array.from(document.querySelectorAll(sel)) : (sel.length !== undefined ? Array.from(sel) : [sel]));

  const EASE = { out: 'cubic-bezier(.2,.8,.2,1)', inout: 'cubic-bezier(.65,0,.35,1)', back: 'cubic-bezier(.34,1.56,.64,1)', lin: 'linear' };
  const PRESETS = {
    fadeIn: [{ opacity: 0 }, { opacity: 1 }],
    fadeOut: [{ opacity: 1 }, { opacity: 0 }],
    fadeUp: [{ opacity: 0, transform: 'translateY(40px)' }, { opacity: 1, transform: 'translateY(0)' }],
    fadeDown: [{ opacity: 0, transform: 'translateY(-40px)' }, { opacity: 1, transform: 'translateY(0)' }],
    fadeLeft: [{ opacity: 0, transform: 'translateX(60px)' }, { opacity: 1, transform: 'translateX(0)' }],
    fadeRight: [{ opacity: 0, transform: 'translateX(-60px)' }, { opacity: 1, transform: 'translateX(0)' }],
    pop: [{ opacity: 0, transform: 'scale(.6)' }, { opacity: 1, transform: 'scale(1)' }],
    scaleIn: [{ opacity: 0, transform: 'scale(1.08)' }, { opacity: 1, transform: 'scale(1)' }],
    wipeRight: [{ clipPath: 'inset(0 100% 0 0)' }, { clipPath: 'inset(0 0 0 0)' }],
    wipeLeft: [{ clipPath: 'inset(0 0 0 100%)' }, { clipPath: 'inset(0 0 0 0)' }],
    wipeDown: [{ clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 0 0)' }],
    wipeUp: [{ clipPath: 'inset(100% 0 0 0)' }, { clipPath: 'inset(0 0 0 0)' }],
    growY: [{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }],     // set transform-origin: bottom in CSS
    growX: [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }],     // set transform-origin: left in CSS
    pulse: [{ transform: 'scale(1)' }, { transform: 'scale(1.08)' }, { transform: 'scale(1)' }],
    blurIn: [{ opacity: 0, filter: 'blur(14px)' }, { opacity: 1, filter: 'blur(0)' }],
    dim: [{ opacity: 1 }, { opacity: 0.25 }],
  };

  const tl = {
    T,
    /** Animate elements. opts: at, dur (s), kf (keyframes) or preset name, ease, stagger (s between elements),
     *  fill ('both' default: holds the first frame before `at`, last after). */
    add(sel, opts) {
      const list = els(sel);
      const kf = opts.kf || PRESETS[opts.preset || 'fadeUp'];
      if (!kf) throw new Error('no preset ' + opts.preset);
      const start = T(opts.at === undefined ? 0 : opts.at);
      const dur = (opts.dur === undefined ? 0.8 : opts.dur) * 1000;
      list.forEach((el, i) => {
        const a = el.animate(kf, {
          duration: dur, delay: (start + i * (opts.stagger || 0)) * 1000, fill: opts.fill || 'both',
          easing: EASE[opts.ease || 'out'] || opts.ease,
        });
        a.pause();
        anims.push(a);
      });
      return this;
    },
    /** Draw SVG strokes (paths, lines, polylines) from nothing. */
    draw(sel, opts) {
      const t0 = T(opts.at === undefined ? 0 : opts.at);
      els(sel).forEach((el, i) => {
        const L = el.getTotalLength ? el.getTotalLength() : 1000;
        el.style.strokeDasharray = L + ' ' + L;
        this.add(el, Object.assign({}, opts, { at: t0 + i * (opts.stagger || 0), stagger: 0,
          kf: [{ strokeDashoffset: L }, { strokeDashoffset: 0 }] }));
      });
      return this;
    },
    /** Count a number up inside an element. opts: from, to, at, dur, dec (decimals), pre, post, sep (thousands). */
    count(sel, opts) {
      const list = els(sel);
      const start = T(opts.at === undefined ? 0 : opts.at), dur = opts.dur === undefined ? 1.2 : opts.dur;
      list.forEach((el) => {
        const to = opts.to !== undefined ? opts.to : parseFloat(el.dataset.to);
        const from = opts.from !== undefined ? opts.from : 0;
        const dec = opts.dec !== undefined ? opts.dec : (el.dataset.dec ? +el.dataset.dec : 0);
        const pre = opts.pre || el.dataset.pre || '', post = opts.post || el.dataset.post || '';
        fns.push({ start, dur, f: (p) => {
          const e = 1 - Math.pow(1 - p, 3);
          let v = (from + (to - from) * e).toFixed(dec);
          if (opts.sep !== false) v = v.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
          el.textContent = pre + v + post;
        } });
      });
      return this;
    },
    /** Custom per-frame callback: f(p in [0,1], t). Called for every seek (p clamped). */
    fn(at, dur, f) { fns.push({ start: T(at), dur, f }); return this; },
    /** Type text in, character by character. */
    type(sel, opts) {
      els(sel).forEach((el) => {
        const full = el.dataset.text || el.textContent; el.dataset.text = full;
        const start = T(opts.at), dur = opts.dur || full.length * 0.03;
        fns.push({ start, dur, f: (p) => { el.textContent = full.slice(0, Math.round(full.length * p)); } });
      });
      return this;
    },
  };

  window.tl = tl;
  window.seek = function (t) {
    for (const a of anims) a.currentTime = t * 1000;
    for (const x of fns) {
      const p = x.dur <= 0 ? (t >= x.start ? 1 : 0) : Math.min(1, Math.max(0, (t - x.start) / x.dur));
      x.f(p, t);
    }
    const pg = document.getElementById('progress');
    if (pg) pg.style.transform = `scaleX(${Math.min(1, t / window.DUR)})`;
    return true;
  };
  window.sceneReady = false;
  window.addEventListener('load', async () => {
    try { await document.fonts.ready; } catch (e) {}
    if (typeof window.build === 'function') window.build(tl);
    window.seek(0);
    window.sceneReady = true;
    if (/[?&]play=1/.test(location.search)) {
      const t0 = performance.now();
      const loop = () => { const t = (performance.now() - t0) / 1000; window.seek(t); if (t < window.DUR) requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    }
  });
})();
