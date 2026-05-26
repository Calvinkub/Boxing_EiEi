// Web Audio API Sound Engine — all sounds synthesized, no audio files needed
window.SoundEngine = (() => {
  let ctx = null;
  let bgmInterval = null;
  let bgmStep = 0;
  let muted = false;
  let bgmVolume = 0.18;
  let sfxVolume = 0.6;

  const getCtx = () => {
    if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  };

  // Oscillator burst with frequency sweep
  const osc = (freq, type, dur, vol, freqEnd, delayMs = 0) => {
    if (muted) return;
    try {
      const c = getCtx();
      const t = c.currentTime + delayMs / 1000;
      const o = c.createOscillator();
      const g = c.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, t);
      if (freqEnd) o.frequency.exponentialRampToValueAtTime(freqEnd, t + dur * 0.7);
      g.gain.setValueAtTime(vol * sfxVolume, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      o.connect(g); g.connect(c.destination);
      o.start(t); o.stop(t + dur + 0.01);
    } catch (e) {}
  };

  // White noise burst
  const noiz = (dur, vol, delayMs = 0) => {
    if (muted) return;
    try {
      const c = getCtx();
      const t = c.currentTime + delayMs / 1000;
      const buf = c.createBuffer(1, Math.ceil(c.sampleRate * dur), c.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      const src = c.createBufferSource();
      src.buffer = buf;
      const g = c.createGain();
      g.gain.setValueAtTime(vol * sfxVolume, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      src.connect(g); g.connect(c.destination);
      src.start(t);
    } catch (e) {}
  };

  const SFX = {
    jab:      () => { osc(280, 'sawtooth', 0.10, 0.5, 120); noiz(0.05, 0.12); },
    cross:    () => { osc(240, 'sawtooth', 0.14, 0.55, 100); noiz(0.07, 0.14); },
    uppercut: () => { osc(320, 'triangle', 0.22, 0.6, 80); osc(55, 'square', 0.18, 0.35, 40); noiz(0.05, 0.18); },
    hook:     () => { osc(260, 'sawtooth', 0.18, 0.58, 90); noiz(0.08, 0.13); },
    special:  () => {
      [220, 280, 360, 460].forEach((f, i) => osc(f, 'sawtooth', 0.5, 0.7, f * 0.3, i * 35));
      noiz(0.18, 0.25);
      osc(600, 'sine', 0.7, 0.8, 400, 120);
    },
    bossHit:  () => { osc(90,  'sawtooth', 0.28, 0.65, 35); noiz(0.06, 0.1); },
    playerHit:() => { osc(420, 'square',   0.14, 0.55, 180); noiz(0.12, 0.22); },
    dodge:    () => { osc(380, 'sine',      0.10, 0.28, 280); },
    squat:    () => { osc(110, 'triangle', 0.14, 0.38, 70); },
    block:    () => { osc(210, 'square',   0.07, 0.28, 210); noiz(0.03, 0.08); },
    combo:    (level) => {
      const f = [300, 400, 520, 660, 800][Math.min(level - 3, 4)];
      osc(f, 'sine', 0.18, 0.38, f * 0.75);
    },
    specialReady: () => {
      [400, 520, 660].forEach((f, i) => osc(f, 'sine', 0.15, 0.32, f * 0.8, i * 70));
    },
    victory: () => {
      [262, 330, 392, 523, 659, 784].forEach((f, i) => osc(f, 'triangle', 0.35, 0.55, f * 0.9, i * 110));
    },
    gameOver: () => {
      [330, 277, 220, 165].forEach((f, i) => osc(f, 'sawtooth', 0.4, 0.5, f * 0.7, i * 220));
    },
    unlock: () => {
      [440, 550, 660, 880].forEach((f, i) => osc(f, 'sine', 0.22, 0.42, f * 0.85, i * 80));
    },
    uiClick: () => { osc(500, 'sine', 0.06, 0.2, 400); },
  };

  // ── BGM Sequencer ──────────────────────────────────────────────────────────
  const PATTERNS = {
    'office-worker': {
      bpm: 158, vol: 0.7,
      kick:  [1,0,0,0, 1,0,0,0, 1,0,0,0, 1,0,1,0],
      snare: [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0],
      hihat: [1,0,1,0, 1,0,1,0, 1,0,1,0, 1,0,1,1],
      melody:[262,0,330,0, 392,0,330,262, 0,0,294,0, 330,0,0,0],
      bass:  [65, 0,  0, 0,  98, 0,  0,  0, 65, 0,  0, 0,  87, 0, 0,  0],
    },
    'diabetes-monster': {
      bpm: 142, vol: 0.75,
      kick:  [1,0,0,1, 0,0,1,0, 1,0,0,1, 0,1,0,0],
      snare: [0,0,1,0, 0,0,1,0, 0,0,1,0, 0,0,1,1],
      hihat: [1,1,0,1, 1,0,1,1, 0,1,1,0, 1,0,1,0],
      melody:[196,0,196,233, 0,196,0,175, 0,0,185,0, 175,0,0,0],
      bass:  [49, 0,  0,  0,  73, 0,  0,  0, 49, 0,  0,  0, 65, 0, 0, 0],
    },
    'insurance-demon': {
      bpm: 132, vol: 0.8,
      kick:  [1,0,1,0, 0,1,0,0, 1,0,0,1, 0,0,1,0],
      snare: [0,0,0,0, 1,0,0,1, 0,0,0,0, 1,0,0,0],
      hihat: [0,1,0,1, 0,1,0,1, 0,1,0,1, 0,1,0,1],
      melody:[147,0,156,0, 175,0,156,147, 0,0,131,0, 0,0,147,0],
      bass:  [37, 0,  0,  0,  55, 0,  0,   0, 37, 0,  0, 0, 44, 0, 0, 0],
    },
    'metabolic-dragon': {
      bpm: 152, vol: 0.85,
      kick:  [1,0,0,1, 0,1,0,0, 1,0,1,0, 0,0,1,1],
      snare: [0,0,1,0, 0,0,1,0, 0,0,1,0, 0,0,1,0],
      hihat: [1,1,1,1, 0,1,1,1, 1,0,1,1, 1,1,0,1],
      melody:[220,0,220,0, 262,0,220,196, 0,196,0,220, 0,0,247,0],
      bass:  [55, 0,  0,  0,  82, 0,  0,   0, 55, 0,  0,  0, 73, 0, 0, 0],
    },
  };

  const startBGM = (bossId) => {
    stopBGM();
    if (muted) return;
    bgmStep = 0;
    const pat = PATTERNS[bossId] || PATTERNS['office-worker'];
    const step = 60000 / pat.bpm / 4;

    bgmInterval = setInterval(() => {
      if (muted) return;
      try {
        const c = getCtx();
        const now = c.currentTime;
        const s = bgmStep % 16;
        const v = bgmVolume * pat.vol;

        if (pat.kick[s]) {
          const o = c.createOscillator(), g = c.createGain();
          o.frequency.setValueAtTime(160, now);
          o.frequency.exponentialRampToValueAtTime(45, now + 0.12);
          g.gain.setValueAtTime(v * 2.0, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
          o.connect(g); g.connect(c.destination);
          o.start(now); o.stop(now + 0.25);
        }
        if (pat.snare[s]) {
          const buf = c.createBuffer(1, Math.ceil(c.sampleRate * 0.12), c.sampleRate);
          const d = buf.getChannelData(0);
          for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * 0.35;
          const src = c.createBufferSource(); src.buffer = buf;
          const g = c.createGain();
          g.gain.setValueAtTime(v * 1.4, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
          src.connect(g); g.connect(c.destination); src.start(now);
        }
        if (pat.hihat[s]) {
          const buf = c.createBuffer(1, Math.ceil(c.sampleRate * 0.04), c.sampleRate);
          const d = buf.getChannelData(0);
          for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * 0.2;
          const src = c.createBufferSource(); src.buffer = buf;
          const g = c.createGain();
          g.gain.setValueAtTime(v * 0.5, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.04);
          src.connect(g); g.connect(c.destination); src.start(now);
        }
        if (pat.melody[s]) {
          const o = c.createOscillator(), g = c.createGain();
          o.type = 'square'; o.frequency.value = pat.melody[s];
          g.gain.setValueAtTime(v * 0.45, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + step / 900);
          o.connect(g); g.connect(c.destination);
          o.start(now); o.stop(now + step / 900 + 0.01);
        }
        if (pat.bass[s]) {
          const o = c.createOscillator(), g = c.createGain();
          o.type = 'triangle'; o.frequency.value = pat.bass[s];
          g.gain.setValueAtTime(v * 0.6, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + step / 400);
          o.connect(g); g.connect(c.destination);
          o.start(now); o.stop(now + step / 400 + 0.01);
        }
        bgmStep++;
      } catch (e) {}
    }, step);
  };

  const stopBGM = () => { if (bgmInterval) { clearInterval(bgmInterval); bgmInterval = null; } };
  const setMuted = (m) => { muted = m; if (m) stopBGM(); };
  const setBGMVolume = (v) => { bgmVolume = v; };
  const play = (name, ...args) => {
    if (muted) return;
    try { if (SFX[name]) SFX[name](...args); } catch (e) {}
  };

  return { play, startBGM, stopBGM, setMuted, isMuted: () => muted, setBGMVolume };
})();
