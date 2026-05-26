// Boss sprites — composite windowing for bosses 1/3/4, dedicated image for boss 2

const COMPOSITE_SRC = 'uploads/pasted-1779782208769-0.png';
const COMPOSITE_W   = 1536;
const COMPOSITE_H   = 1024;

// Bosses that use a dedicated standalone image
const DEDICATED = {
  'diabetes-monster': {
    src: 'boss-images/boss-diabetes.png',
    imgW: 1024, imgH: 1536,
    bounds: { x: 30, y: 10, w: 964, h: 1480 },
    displayH: 1200,
  },
  'insurance-demon': {
    src: 'boss-images/boss-insurance.png',
    imgW: 1024, imgH: 1536,
    bounds: { x: 20, y: 0, w: 984, h: 1500 },
    displayH: 1260,
  },
};

// Composite-windowed bosses (bounds in original 1536×1024 image)
const COMPOSITE_BOUNDS = {
  'office-worker':   { x: 28,  y: 255, w: 295, h: 625 },
  'insurance-demon': { x: 630, y: 10,  w: 405, h: 865 },
  'metabolic-dragon':{ x: 975, y: 35,  w: 540, h: 845 },
};

const COMPOSITE_DISPLAY_H = {
  'office-worker':    960,
  'insurance-demon':  1170,
  'metabolic-dragon': 1140,
};

const spriteStyles = (dispW, dispH, imgSrc, bgW, bgH, bgX, bgY, bossState) => {
  const hurt   = bossState === 'hurt';
  const attack = bossState === 'attack';
  const dead   = bossState === 'dead';
  return {
    width:              `${dispW}px`,
    height:             `${dispH}px`,
    backgroundImage:    `url("${imgSrc}")`,
    backgroundSize:     `${bgW}px ${bgH}px`,
    backgroundPosition: `${bgX}px ${bgY}px`,
    backgroundRepeat:   'no-repeat',
    filter: hurt ? 'brightness(2.5) saturate(0.2)' : dead ? 'brightness(0.25) grayscale(1)' : 'none',
    animation: dead ? 'none' : attack ? 'bossAttack 0.45s ease-out' : 'bossIdle 2.2s ease-in-out infinite',
    transition: 'filter 0.1s ease',
  };
};

const BossSprite = ({ bossId, bossState }) => {
  // Dedicated standalone image
  const ded = DEDICATED[bossId];
  if (ded) {
    const { src, imgW, imgH, bounds, displayH } = ded;
    const scale = displayH / bounds.h;
    const dispW = Math.round(bounds.w * scale);
    const bgW   = Math.round(imgW * scale);
    const bgH   = Math.round(imgH * scale);
    const bgX   = -Math.round(bounds.x * scale);
    const bgY   = -Math.round(bounds.y * scale);
    return <div style={spriteStyles(dispW, displayH, src, bgW, bgH, bgX, bgY, bossState)} />;
  }

  // Composite windowed image
  const bounds = COMPOSITE_BOUNDS[bossId];
  const dispH  = COMPOSITE_DISPLAY_H[bossId] || 340;
  if (!bounds) return null;
  const scale = dispH / bounds.h;
  const dispW = Math.round(bounds.w * scale);
  const bgW   = Math.round(COMPOSITE_W * scale);
  const bgH   = Math.round(COMPOSITE_H * scale);
  const bgX   = -Math.round(bounds.x * scale);
  const bgY   = -Math.round(bounds.y * scale);
  return <div style={spriteStyles(dispW, dispH, COMPOSITE_SRC, bgW, bgH, bgX, bgY, bossState)} />;
};

// Thumbnail for boss select cards (upper portion of character)
const BossThumb = ({ bossId, size = 80 }) => {
  const ded = DEDICATED[bossId];
  const bounds  = ded ? ded.bounds        : COMPOSITE_BOUNDS[bossId];
  const imgW    = ded ? ded.imgW          : COMPOSITE_W;
  const imgH    = ded ? ded.imgH          : COMPOSITE_H;
  const imgSrc  = ded ? ded.src           : COMPOSITE_SRC;
  if (!bounds) return null;

  const cropH = Math.round(bounds.h * 0.6);
  const scale = size / Math.min(bounds.w, cropH);
  const dispW = Math.round(bounds.w * scale);
  const dispH = Math.round(cropH * scale);
  const bgW   = Math.round(imgW * scale);
  const bgH   = Math.round(imgH * scale);
  const bgX   = -Math.round(bounds.x * scale);
  const bgY   = -Math.round(bounds.y * scale);

  return (
    <div style={{ width:`${dispW}px`, height:`${dispH}px`, backgroundImage:`url("${imgSrc}")`, backgroundSize:`${bgW}px ${bgH}px`, backgroundPosition:`${bgX}px ${bgY}px`, backgroundRepeat:'no-repeat', overflow:'hidden' }} />
  );
};

Object.assign(window, { BossSprite, BossThumb });
