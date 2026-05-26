// Main fight screen — full game loop

const { useState, useEffect, useCallback, useRef } = React;

const FightScreen = ({ bossId, difficulty, onVictory, onDefeat }) => {
  const boss = window.GAME_DATA.bosses.find(b => b.id === bossId);
  const goals = window.GAME_DATA.GOALS || window.GAME_DATA.exerciseGoals;
  const hpMult = difficulty === 'easy' ? 0.6 : difficulty === 'hard' ? 1.5 : 1;
  const dmgMult = difficulty === 'easy' ? 0.6 : difficulty === 'hard' ? 1.4 : 1;
  const maxBossHp = Math.round(boss.maxHp * hpMult);

  const [playerHp,  setPlayerHp]  = useState(100);
  const [bossHp,    setBossHp]    = useState(maxBossHp);
  const [bossState, setBossState] = useState('idle');
  const [combo,     setCombo]     = useState(0);
  const [effects,   setEffects]   = useState([]);
  const [projectiles, setProjectiles] = useState([]);
  const [exercises, setExercises] = useState({ punches:0, squats:0, dodges:0 });
  const [special,   setSpecial]   = useState(0);
  const [isBlocking, setIsBlocking] = useState(false);
  const [isDodging,  setIsDodging]  = useState(false);
  const [shake,      setShake]      = useState(false);
  const [lastMove,   setLastMove]   = useState(null);
  const [dialog,     setDialog]     = useState('');
  const [round,      setRound]      = useState(1);
  const [stats,      setStats]      = useState({ punches:0, squats:0, dodges:0, maxCombo:0, specials:0, time:0 });
  const [gamePhase,  setGamePhase]  = useState('fighting'); // 'fighting'|'victory'|'defeat'
  const [enraged,    setEnraged]    = useState(false);
  const [showTutorial, setShowTutorial] = useState(() => !localStorage.getItem('fbb_tutorial_seen'));
  const SE = window.SoundEngine;

  const showTutorialRef = useRef(!localStorage.getItem('fbb_tutorial_seen'));
  useEffect(() => { showTutorialRef.current = showTutorial; }, [showTutorial]);

  const bossHpRef    = useRef(maxBossHp);
  const playerHpRef  = useRef(100);
  const blockRef     = useRef(false);
  const comboRef     = useRef(0);
  const comboTimerRef = useRef(null);
  const phaseRef     = useRef('fighting');

  useEffect(() => { bossHpRef.current   = bossHp; },   [bossHp]);
  useEffect(() => { playerHpRef.current = playerHp; }, [playerHp]);
  useEffect(() => { blockRef.current    = isBlocking; }, [isBlocking]);
  useEffect(() => { comboRef.current    = combo; },    [combo]);
  useEffect(() => { phaseRef.current    = gamePhase; }, [gamePhase]);

  // Timer
  useEffect(() => {
    const t = setInterval(() => {
      if (showTutorialRef.current) return;
      setStats(s => ({ ...s, time: s.time + 1 }));
    }, 1000);
    return () => clearInterval(t);
  }, []);

  // BGM — start after tutorial dismissed, stop on unmount
  useEffect(() => {
    if (!showTutorial) SE?.startBGM(bossId);
    return () => SE?.stopBGM();
  }, [showTutorial, bossId]);

  // Enrage at < 25% HP
  useEffect(() => {
    if (bossHp > 0 && bossHp / maxBossHp < 0.25 && !enraged) {
      setEnraged(true);
      showDialog('...');
      setTimeout(() => showDialog(boss.dialogs[2] || 'ENOUGH!'), 600);
    }
  }, [bossHp]);

  // Boss attack loop
  useEffect(() => {
    const interval = enraged ? boss.enrageInterval : boss.attackInterval;
    const t = setInterval(() => {
      if (phaseRef.current !== 'fighting' || showTutorialRef.current) return;
      setBossState('attack');
      const msg = boss.attackMessages[Math.floor(Math.random() * boss.attackMessages.length)];
      showDialog(msg);
      const projId = Date.now();
      setProjectiles(p => [...p, { id: projId }]);
      setTimeout(() => {
        if (phaseRef.current !== 'fighting') return;
        const blocked = blockRef.current;
        const dmg = Math.round(boss.attackDamage * dmgMult * (enraged ? 1.3 : 1) * (blocked ? 0.3 : 1));
        const newHp = Math.max(0, playerHpRef.current - dmg);
        setPlayerHp(newHp);
        playerHpRef.current = newHp;
        setProjectiles(p => p.filter(x => x.id !== projId));
        if (!blocked) {
          SE?.play('playerHit');
          triggerShake();
          addEffect('-' + dmg, '#ff3547', window.innerWidth * 0.2, 200, 36);
        } else {
          SE?.play('block');
          addEffect('BLOCKED!', '#00d97e', window.innerWidth * 0.2, 200, 28);
        }
        if (newHp <= 0 && phaseRef.current === 'fighting') {
          phaseRef.current = 'defeat';
          setGamePhase('defeat');
        }
      }, 700);
      setTimeout(() => setBossState('idle'), 900);
    }, interval);
    return () => clearInterval(t);
  }, [boss, enraged, dmgMult]);

  const showDialog = (text) => {
    setDialog(text);
    setTimeout(() => setDialog(''), 2200);
  };

  const triggerShake = () => {
    setShake(true);
    setTimeout(() => setShake(false), 500);
  };

  const addEffect = (text, color, x, y, size = 40) => {
    const id = Date.now() + Math.random();
    setEffects(e => [...e, { id, text, color, x, y, size, opacity: 1, drift: 0 }]);
    setTimeout(() => setEffects(e => e.map(ef => ef.id === id ? { ...ef, opacity: 0, drift: -60 } : ef)), 100);
    setTimeout(() => setEffects(e => e.filter(ef => ef.id !== id)), 700);
  };

  const getComboData = (c) => {
    const thresholds = window.GAME_DATA.comboThresholds;
    for (let i = thresholds.length - 1; i >= 0; i--) {
      if (c >= thresholds[i].min) return thresholds[i];
    }
    return null;
  };

  const doAttack = useCallback((moveName) => {
    if (phaseRef.current !== 'fighting') return;
    const move = window.GAME_DATA.moves[moveName];
    if (!move) return;
    setLastMove(moveName);
    setTimeout(() => setLastMove(null), 500);

    if (moveName === 'special') {
      if (special < 100) return;
      setSpecial(0);
      setStats(s => ({ ...s, specials: s.specials + 1 }));
    }

    if (move.damage > 0) {
      const newCombo = comboRef.current + 1;
      const cd = getComboData(newCombo);
      const mult = cd ? cd.mult : 1.0;
      const dmg = Math.round(move.damage * mult);
      const newBossHp = Math.max(0, bossHpRef.current - dmg);
      SE?.play(moveName === 'special' ? 'special' : moveName);
      setBossHp(newBossHp);
      bossHpRef.current = newBossHp;
      SE?.play('bossHit');
      setBossState('hurt');
      setTimeout(() => setBossState('idle'), 280);
      const prevCombo = comboRef.current;
      setCombo(newCombo);
      comboRef.current = newCombo;
      setStats(s => ({ ...s, maxCombo: Math.max(s.maxCombo, newCombo) }));
      if (comboTimerRef.current) clearTimeout(comboTimerRef.current);
      comboTimerRef.current = setTimeout(() => { setCombo(0); comboRef.current = 0; }, 2200);
      const prevData = getComboData(prevCombo), newData = getComboData(newCombo);
      if (newData && (!prevData || prevData.min !== newData.min)) SE?.play('combo', newCombo);

      const bx = window.innerWidth * 0.72 + (Math.random() - 0.5) * 120;
      const by = 180 + Math.random() * 140;
      addEffect(move.hitWord, move.color, bx, by, moveName === 'special' ? 58 : 40);
      if (dmg > 18) addEffect(`-${dmg}`, '#ffffff', bx + 60, by + 30, 22);
      if (newCombo >= 5) addEffect(`x${newCombo}!`, cd?.color || '#f5c518', bx - 40, by - 40, 26);
      if (newBossHp <= 0 && phaseRef.current === 'fighting') {
        phaseRef.current = 'victory';
        setGamePhase('victory');
      }
    }

    // Exercise tracking
    if (['jab','cross','uppercut','hook'].includes(moveName)) {
      setExercises(ex => ({ ...ex, punches: Math.min(goals.punches, ex.punches + 1) }));
      setStats(s => ({ ...s, punches: s.punches + 1 }));
      setSpecial(sp => { const next = Math.min(100, sp + 8); if (next >= 100 && sp < 100) SE?.play('specialReady'); return next; });
    }
  }, [special, goals]);

  const doDodge = useCallback((dir) => {
    if (phaseRef.current !== 'fighting') return;
    SE?.play('dodge');
    setIsDodging(true);
    setLastMove('dodge');
    setTimeout(() => { setIsDodging(false); setLastMove(null); }, 600);
    setExercises(ex => ({ ...ex, dodges: Math.min(goals.dodges, ex.dodges + 1) }));
    setStats(s => ({ ...s, dodges: s.dodges + 1 }));
    setSpecial(sp => { const next = Math.min(100, sp + 12); if (next >= 100 && sp < 100) SE?.play('specialReady'); return next; });
    addEffect('DODGE!', '#f5c518', window.innerWidth * 0.18, 240, 28);
  }, [goals]);

  const doSquat = useCallback(() => {
    if (phaseRef.current !== 'fighting') return;
    SE?.play('squat');
    setLastMove('squat');
    setTimeout(() => setLastMove(null), 600);
    setExercises(ex => ({ ...ex, squats: Math.min(goals.squats, ex.squats + 1) }));
    setStats(s => ({ ...s, squats: s.squats + 1 }));
    setSpecial(sp => { const next = Math.min(100, sp + 18); if (next >= 100 && sp < 100) SE?.play('specialReady'); return next; });
    addEffect('SQUAT!', '#ffaa44', window.innerWidth * 0.18, 260, 28);
  }, [goals]);

  // Keyboard handler
  useEffect(() => {
    const onDown = (e) => {
      if (e.repeat) return;
      switch (e.key.toLowerCase()) {
        case 'j':          doAttack('jab');      break;
        case 'f':          doAttack('cross');    break;
        case 'u':          doAttack('uppercut'); break;
        case 'h':          doAttack('hook');     break;
        case 'a': case 'arrowleft':  doDodge('left');  break;
        case 'd': case 'arrowright': doDodge('right'); break;
        case 's': case 'arrowdown':  doSquat();        break;
        case 'b':          setIsBlocking(true); blockRef.current = true; break;
        case ' ':          doAttack('special');  e.preventDefault(); break;
      }
    };
    const onUp = (e) => {
      if (e.key.toLowerCase() === 'b') { setIsBlocking(false); blockRef.current = false; }
    };
    window.addEventListener('keydown', onDown);
    window.addEventListener('keyup', onUp);
    return () => { window.removeEventListener('keydown', onDown); window.removeEventListener('keyup', onUp); };
  }, [doAttack, doDodge, doSquat]);

  // Route victory/defeat + sounds
  useEffect(() => {
    if (gamePhase === 'victory') { SE?.stopBGM(); SE?.play('victory');  setTimeout(() => onVictory(stats), 1200); }
    if (gamePhase === 'defeat')  { SE?.stopBGM(); SE?.play('gameOver'); setTimeout(() => onDefeat(stats),  1000); }
  }, [gamePhase]);

  const comboData  = getComboData(combo);
  const bossHpPct  = bossHp / maxBossHp;

  const dismissTutorial = () => { localStorage.setItem('fbb_tutorial_seen','1'); setShowTutorial(false); };

  return (
    <div style={{ width:'100vw', height:'100vh', display:'flex', flexDirection:'column', background: boss.bg, animation: shake ? 'screenShake 0.4s ease' : 'none', overflow:'hidden' }}>
      {showTutorial && <TutorialOverlay bossId={bossId} onDismiss={dismissTutorial} />}
      {/* BG glow */}
      <div style={{ position:'fixed', inset:0, background:`radial-gradient(ellipse at 70% 40%, ${boss.bgGlow}, transparent 70%)`, pointerEvents:'none', zIndex:0 }} />
      {/* Enrage overlay */}
      {enraged && <div style={{ position:'fixed', inset:0, background:'rgba(255,0,0,0.05)', animation:'enrageFlicker 0.3s ease-in-out infinite', pointerEvents:'none', zIndex:1 }} />}
      {/* Hit effects */}
      <HitEffects effects={effects} />

      {/* ── TOP BAR ── */}
      <div style={{ display:'flex', alignItems:'center', gap:'16px', padding:'12px 20px', background:'rgba(0,0,0,0.5)', borderBottom:'1px solid #1a1a3a', flexShrink:0, position:'relative', zIndex:2 }}>
        <HealthBar current={playerHp} max={100} label="YOU" side="left" color="#4a9eff" />
        <div style={{ textAlign:'center', flexShrink:0, minWidth:'120px' }}>
          <div style={{ fontFamily:'Bangers', fontSize:'12px', color:'#556', letterSpacing:'2px' }}>ROUND</div>
          <div style={{ fontFamily:'Bangers', fontSize:'28px', color:'#f5c518', textShadow:'0 0 12px #f5c51888', lineHeight:1 }}>{round}</div>
          {enraged && <div style={{ fontFamily:'Bangers', fontSize:'11px', color:'#ff3547', letterSpacing:'2px', animation:'meterPulse 0.5s infinite' }}>ENRAGED!</div>}
        </div>
        <HealthBar current={bossHp} max={maxBossHp} label={boss.name} side="right" color={boss.hpColor} />
      </div>

      {/* ── ARENA ── */}
      <div style={{ flex:1, display:'flex', position:'relative', zIndex:1, overflow:'visible' }}>
        {/* Player side */}
        <div style={{ width:'22%', minWidth:'160px', padding:'12px', display:'flex', flexDirection:'column', gap:'10px', flexShrink:0, zIndex:2 }}>
          <div style={{ flex:1 }}>
            <WebcamPlaceholder lastMove={lastMove} isBlocking={isBlocking} isDodging={isDodging} />
          </div>
          <SpecialMeter charge={special} />
        </div>

        {/* Boss side — takes remaining 78% */}
        <div style={{ flex:1, display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'flex-end', position:'relative', paddingBottom:'8px', overflow:'visible' }}>
          {/* Arena floor line */}
          <div style={{ position:'absolute', bottom:'4px', left:'5%', right:'5%', height:'2px', background:`linear-gradient(90deg,transparent,${boss.hpColor}66,transparent)`, borderRadius:'2px' }} />
          {/* Glow beneath boss */}
          <div style={{ position:'absolute', bottom:'0', left:'20%', right:'20%', height:'60px', background:`radial-gradient(ellipse at center, ${boss.hpColor}30, transparent)`, pointerEvents:'none' }} />
          {/* Boss sprite + dialog */}
          <div style={{ position:'relative', cursor:'pointer' }} onClick={() => doAttack('jab')}>
            <BossDialog text={dialog} />
            <BossSprite bossId={bossId} bossState={bossState} />
          </div>
          {/* Boss name plate */}
          <div style={{ textAlign:'center', marginTop:'6px', zIndex:2 }}>
            <div style={{ fontFamily:'Bangers', fontSize:'18px', color: boss.hpColor, letterSpacing:'2px', textShadow:`0 0 12px ${boss.hpColor}99` }}>{boss.name}</div>
            <div style={{ fontFamily:'monospace', fontSize:'10px', color:'#445' }}>{boss.title}</div>
          </div>
          {/* Projectiles */}
          {projectiles.map(p => <Projectile key={p.id} proj={p} bossId={bossId} />)}
        </div>
      </div>

      {/* ── BOTTOM BAR ── */}
      <div style={{ background:'rgba(0,0,0,0.6)', borderTop:'1px solid #1a1a3a', padding:'10px 20px', display:'flex', alignItems:'center', gap:'16px', flexWrap:'wrap', flexShrink:0, position:'relative', zIndex:2 }}>
        <ExerciseTracker punches={exercises.punches} squats={exercises.squats} dodges={exercises.dodges} goals={goals} />
        <div style={{ flex:1, display:'flex', justifyContent:'center' }}>
          <ComboDisplay combo={combo} thresholdData={comboData} />
        </div>
        <div style={{ display:'flex', gap:'6px', flexWrap:'wrap', justifyContent:'flex-end' }}>
          {['jab','cross','uppercut','hook'].map(m => (
            <MoveBtn key={m} moveKey={m} moveData={window.GAME_DATA.moves[m]} onClick={() => doAttack(m)} />
          ))}
          <MoveBtn moveKey="dodge" moveData={{ name:'Dodge', key:'A/D', color:'#f5c518' }} onClick={() => doDodge('left')} />
          <MoveBtn moveKey="squat" moveData={{ name:'Squat', key:'S', color:'#ffaa44' }} onClick={doSquat} />
          <MoveBtn moveKey="block" moveData={{ name:'Block', key:'B', color:'#00d97e' }} onClick={() => { setIsBlocking(b => !b); blockRef.current = !blockRef.current; }} isActive={isBlocking} />
          <MoveBtn moveKey="special" moveData={window.GAME_DATA.moves.special} onClick={() => doAttack('special')} disabled={special < 100} isActive={special >= 100} />
        </div>
      </div>
    </div>
  );
};

Object.assign(window, { FightScreen });
