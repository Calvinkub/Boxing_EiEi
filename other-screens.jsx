// Title, BossSelect, Victory, GameOver screens

const TitleScreen = ({ onStart, unlockedBosses }) => {
  const [pulse, setPulse] = React.useState(false);
  React.useEffect(() => { const t = setInterval(() => setPulse(p => !p), 800); return () => clearInterval(t); }, []);
  return (
    <div style={{ width:'100vw', height:'100vh', background:'radial-gradient(ellipse at 50% 60%, #12124a 0%, #06060f 70%)', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', position:'relative', overflow:'hidden' }}>
      {/* Scanlines */}
      <div style={{ position:'absolute', inset:0, backgroundImage:'repeating-linear-gradient(0deg,transparent,transparent 3px,rgba(0,0,0,0.12) 3px,rgba(0,0,0,0.12) 4px)', pointerEvents:'none' }} />
      {/* Star field */}
      {Array.from({length:60},(_,i) => (
        <div key={i} style={{ position:'absolute', width:`${1+Math.random()*2}px`, height:`${1+Math.random()*2}px`, background:'#fff', borderRadius:'50%', left:`${Math.random()*100}%`, top:`${Math.random()*100}%`, opacity: 0.2 + Math.random()*0.5, animation:`twinkle ${1.5+Math.random()*3}s ease-in-out infinite ${Math.random()*3}s` }} />
      ))}
      {/* Logo */}
      <div style={{ textAlign:'center', marginBottom:'32px', position:'relative' }}>
        <div style={{ fontFamily:'Bangers', fontSize:'22px', letterSpacing:'8px', color:'#f5c518', textShadow:'0 0 30px #f5c51888', marginBottom:'-4px', animation:'fadeSlideUp 0.6s ease-out' }}>MEDIAPIPE PRESENTS</div>
        <div style={{ fontFamily:'Bangers', fontSize:'clamp(52px,8vw,88px)', lineHeight:1, color:'#f0f0ff', textShadow:'0 0 40px #4a9eff66, 4px 4px 0 #1a1a5a', letterSpacing:'4px', animation:'fadeSlideUp 0.5s ease-out' }}>FITNESS</div>
        <div style={{ fontFamily:'Bangers', fontSize:'clamp(64px,10vw,110px)', lineHeight:1, background:'linear-gradient(135deg,#f5c518,#ff6b2e,#ff3547)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', letterSpacing:'2px', textShadow:'none', filter:'drop-shadow(0 0 30px #ff6b2e88)', animation:'fadeSlideUp 0.4s ease-out' }}>BOSS BATTLE</div>
      </div>
      {/* Boss preview row */}
      <div style={{ display:'flex', gap:'20px', marginBottom:'40px', animation:'fadeSlideUp 0.7s ease-out' }}>
        {window.GAME_DATA.bosses.map((boss, i) => (
          <div key={boss.id} style={{ textAlign:'center', opacity: unlockedBosses.includes(boss.id) ? 1 : 0.35 }}>
            <div style={{ width:'54px', height:'54px', borderRadius:'50%', background: `radial-gradient(circle, ${boss.hpColor}33, #0a0a20)`, border:`2px solid ${boss.hpColor}66`, display:'flex', alignItems:'center', justifyContent:'center', fontSize:'22px', margin:'0 auto 6px', boxShadow: unlockedBosses.includes(boss.id) ? `0 0 16px ${boss.hpColor}55` : 'none' }}>
              {unlockedBosses.includes(boss.id) ? ['👔','🍩','😈','🐉'][i] : '🔒'}
            </div>
            <div style={{ fontFamily:'Bangers', fontSize:'11px', color: unlockedBosses.includes(boss.id) ? boss.hpColor : '#555', letterSpacing:'0.5px' }}>LV.{boss.level}</div>
          </div>
        ))}
      </div>
      {/* Press Start */}
      <button onClick={onStart} style={{ fontFamily:'Bangers', fontSize:'clamp(22px,3vw,30px)', letterSpacing:'4px', color: pulse ? '#f5c518' : '#f0f0ff', background:'transparent', border:`3px solid ${pulse?'#f5c518':'#445'}`, borderRadius:'12px', padding:'16px 44px', cursor:'pointer', transition:'all 0.2s', textShadow: pulse ? '0 0 20px #f5c518' : 'none', boxShadow: pulse ? '0 0 30px #f5c51844' : 'none', animation:'fadeSlideUp 0.9s ease-out' }}>
        PRESS START
      </button>
      {/* Tagline */}
      <div style={{ position:'absolute', bottom:'28px', fontFamily:'Nunito', fontSize:'14px', color:'#445566', letterSpacing:'1px', textAlign:'center' }}>
        Use your body to fight! — Powered by MediaPipe Pose Detection
      </div>
    </div>
  );
};

const BossSelectScreen = ({ onSelect, unlockedBosses, onBack }) => {
  const [hovered, setHovered] = React.useState(null);
  const bosses = window.GAME_DATA.bosses;
  const stars = (level) => '★'.repeat(level) + '☆'.repeat(4 - level);
  return (
    <div style={{ width:'100vw', height:'100vh', background:'radial-gradient(ellipse at 50% 30%, #10104a 0%, #06060f 70%)', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', gap:'32px' }}>
      <div style={{ textAlign:'center' }}>
        <div style={{ fontFamily:'Bangers', fontSize:'clamp(36px,5vw,56px)', color:'#f0f0ff', letterSpacing:'4px', textShadow:'0 0 30px #4a9eff55' }}>CHOOSE YOUR OPPONENT</div>
        <div style={{ fontFamily:'Nunito', fontSize:'14px', color:'#5568aa', marginTop:'4px' }}>Defeat bosses in order to unlock the next challenger</div>
      </div>
      <div style={{ display:'grid', gridTemplateColumns:'repeat(2,1fr)', gap:'20px', maxWidth:'820px', width:'100%', padding:'0 24px' }}>
        {bosses.map(boss => {
          const locked = !unlockedBosses.includes(boss.id);
          const isHov = hovered === boss.id && !locked;
          return (
            <div key={boss.id} onMouseEnter={() => setHovered(boss.id)} onMouseLeave={() => setHovered(null)} onClick={() => !locked && onSelect(boss.id)}
              style={{ background: isHov ? `linear-gradient(135deg, ${boss.hpColor}22, #1a1a3a)` : 'rgba(255,255,255,0.04)', border:`2px solid ${isHov ? boss.hpColor : locked ? '#222' : boss.hpColor+'55'}`, borderRadius:'16px', padding:'20px 22px', cursor: locked ? 'not-allowed' : 'pointer', transition:'all 0.2s', transform: isHov ? 'scale(1.02)' : 'scale(1)', boxShadow: isHov ? `0 0 30px ${boss.hpColor}44` : 'none', filter: locked ? 'grayscale(0.8) brightness(0.5)' : 'none', position:'relative', overflow:'hidden' }}>
              {locked && <div style={{ position:'absolute', inset:0, background:'rgba(0,0,0,0.4)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'36px', zIndex:2 }}>🔒</div>}
              <div style={{ display:'flex', gap:'16px', alignItems:'flex-start' }}>
                <div style={{ width:'56px', height:'56px', borderRadius:'50%', background:`radial-gradient(circle, ${boss.hpColor}44, #0a0a20)`, border:`2px solid ${boss.hpColor}88`, display:'flex', alignItems:'center', justifyContent:'center', fontSize:'26px', flexShrink:0 }}>
                  {['👔','🍩','😈','🐉'][bosses.indexOf(boss)]}
                </div>
                <div style={{ flex:1, minWidth:0 }}>
                  <div style={{ fontFamily:'Bangers', fontSize:'11px', color: boss.hpColor, letterSpacing:'2px', marginBottom:'2px' }}>{boss.subtitle.toUpperCase()}</div>
                  <div style={{ fontFamily:'Bangers', fontSize:'22px', color:'#f0f0ff', letterSpacing:'1px', lineHeight:1.1 }}>{boss.name}</div>
                  <div style={{ fontFamily:'Bangers', fontSize:'14px', color:'#888aaa', marginBottom:'6px' }}>{boss.title}</div>
                  <div style={{ fontFamily:'Nunito', fontSize:'12px', color:'#6678aa', marginBottom:'8px', lineHeight:1.4 }}>{boss.tagline}</div>
                  <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                    <span style={{ fontFamily:'monospace', fontSize:'13px', color: boss.hpColor, letterSpacing:'1px' }}>{stars(boss.level)}</span>
                    <span style={{ fontFamily:'monospace', fontSize:'11px', color:'#445566' }}>HP: {boss.maxHp}</span>
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <button onClick={onBack} style={{ fontFamily:'Bangers', fontSize:'16px', letterSpacing:'2px', color:'#556', background:'transparent', border:'2px solid #334', borderRadius:'8px', padding:'8px 24px', cursor:'pointer' }}>← BACK</button>
    </div>
  );
};

const VictoryScreen = ({ boss, stats, onNext, onMenu, nextBossUnlocked }) => (
  <div style={{ width:'100vw', height:'100vh', background:'radial-gradient(ellipse at 50% 50%, #1a2a0a 0%, #060f04 70%)', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', gap:'24px' }}>
    <div style={{ fontFamily:'Bangers', fontSize:'clamp(60px,10vw,110px)', color:'#f5c518', textShadow:'0 0 50px #f5c51888, 4px 4px 0 #5a3a00', letterSpacing:'6px', animation:'victoryBounce 0.6s ease-out' }}>K.O.!</div>
    <div style={{ fontFamily:'Bangers', fontSize:'clamp(24px,4vw,36px)', color:'#00d97e', letterSpacing:'3px' }}>{boss.name} DEFEATED!</div>
    <div style={{ fontFamily:'Nunito', fontSize:'16px', color:'#7788aa', fontStyle:'italic', maxWidth:'360px', textAlign:'center' }}>"{boss.dialogs[0]}"</div>
    {/* Stats */}
    <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:'16px', background:'rgba(255,255,255,0.04)', border:'1px solid #334', borderRadius:'16px', padding:'20px 28px' }}>
      {[['PUNCHES',stats.punches,'#4a9eff'],['SQUATS',stats.squats,'#f5c518'],['DODGES',stats.dodges,'#00d97e'],['COMBOS',stats.maxCombo,'#b76cff'],['SPECIALS',stats.specials,'#ff3547'],['TIME',`${Math.floor(stats.time/60)}:${String(stats.time%60).padStart(2,'0')}`,'#aaaacc']].map(([label,val,color]) => (
        <div key={label} style={{ textAlign:'center' }}>
          <div style={{ fontFamily:'Bangers', fontSize:'28px', color, textShadow:`0 0 12px ${color}88` }}>{val}</div>
          <div style={{ fontFamily:'monospace', fontSize:'10px', color:'#556', letterSpacing:'1px' }}>{label}</div>
        </div>
      ))}
    </div>
    {nextBossUnlocked && (
      <div style={{ background:'rgba(245,197,24,0.12)', border:'2px solid #f5c51888', borderRadius:'12px', padding:'12px 24px', textAlign:'center', animation:'fadeSlideUp 0.5s ease-out 0.4s both' }}>
        <div style={{ fontFamily:'Bangers', fontSize:'16px', color:'#f5c518', letterSpacing:'2px' }}>🔓 NEW CHALLENGER UNLOCKED!</div>
        <div style={{ fontFamily:'Nunito', fontSize:'13px', color:'#aa9944' }}>{nextBossUnlocked.name} — {nextBossUnlocked.title}</div>
      </div>
    )}
    <div style={{ display:'flex', gap:'16px' }}>
      {onNext && <button onClick={onNext} style={{ fontFamily:'Bangers', fontSize:'20px', letterSpacing:'3px', color:'#0a0a20', background:'linear-gradient(135deg,#f5c518,#ff6b2e)', border:'none', borderRadius:'10px', padding:'14px 32px', cursor:'pointer', boxShadow:'0 4px 20px #f5c51866' }}>NEXT BOSS →</button>}
      <button onClick={onMenu} style={{ fontFamily:'Bangers', fontSize:'18px', letterSpacing:'2px', color:'#aaa', background:'rgba(255,255,255,0.06)', border:'2px solid #334', borderRadius:'10px', padding:'12px 28px', cursor:'pointer' }}>MAIN MENU</button>
    </div>
  </div>
);

const GameOverScreen = ({ boss, stats, onRetry, onMenu }) => (
  <div style={{ width:'100vw', height:'100vh', background:'radial-gradient(ellipse at 50% 50%, #2a0808 0%, #080004 70%)', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', gap:'24px' }}>
    <div style={{ fontFamily:'Bangers', fontSize:'clamp(60px,10vw,110px)', color:'#ff3547', textShadow:'0 0 50px #ff354788, 4px 4px 0 #5a0010', letterSpacing:'4px' }}>GAME OVER</div>
    <div style={{ fontFamily:'Bangers', fontSize:'22px', color:'#888', letterSpacing:'2px' }}>{boss.name} wins this round...</div>
    <div style={{ fontFamily:'Nunito', fontSize:'16px', color:'#886666', maxWidth:'340px', textAlign:'center', fontStyle:'italic', lineHeight:1.5 }}>
      "Exercise IS the cheat code. Get up, breathe, try again."
    </div>
    <div style={{ display:'flex', gap:'16px', marginTop:'8px' }}>
      <button onClick={onRetry} style={{ fontFamily:'Bangers', fontSize:'22px', letterSpacing:'3px', color:'#0a0a20', background:'linear-gradient(135deg,#ff3547,#ff6b2e)', border:'none', borderRadius:'10px', padding:'14px 36px', cursor:'pointer', boxShadow:'0 4px 20px #ff354766' }}>TRY AGAIN</button>
      <button onClick={onMenu} style={{ fontFamily:'Bangers', fontSize:'18px', letterSpacing:'2px', color:'#888', background:'rgba(255,255,255,0.06)', border:'2px solid #334', borderRadius:'10px', padding:'12px 24px', cursor:'pointer' }}>MAIN MENU</button>
    </div>
  </div>
);

Object.assign(window, { TitleScreen, BossSelectScreen, VictoryScreen, GameOverScreen });
