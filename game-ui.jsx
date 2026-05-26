// Reusable UI components for the fight screen

const HealthBar = ({ current, max, label, side, color }) => {
  const pct = Math.max(0, Math.min(100, (current / max) * 100));
  const barColor = pct > 50 ? '#00d97e' : pct > 25 ? '#f5c518' : '#ff3547';
  const isRight = side === 'right';
  return (
    <div style={{ display:'flex', flexDirection: isRight ? 'row-reverse' : 'row', alignItems:'center', gap:'10px', flex:1 }}>
      <span style={{ fontFamily:'Bangers', fontSize:'18px', color: color || '#f0f0ff', letterSpacing:'1px', whiteSpace:'nowrap' }}>{label}</span>
      <div style={{ flex:1, height:'26px', background:'#0a0a20', borderRadius:'13px', overflow:'hidden', border:'2px solid #252548', boxShadow:'inset 0 2px 5px rgba(0,0,0,0.6)' }}>
        <div style={{ height:'100%', width:`${pct}%`, background:`linear-gradient(90deg, ${barColor}cc, ${barColor})`, transition:'width 0.25s ease', boxShadow:`0 0 12px ${barColor}88`, borderRadius:'13px', position:'relative' }}>
          <div style={{ position:'absolute', top:'4px', left:'8px', right:'8px', height:'4px', background:'rgba(255,255,255,0.25)', borderRadius:'2px' }} />
        </div>
      </div>
      <span style={{ fontFamily:'monospace', fontSize:'12px', color:'#6668aa', whiteSpace:'nowrap' }}>{Math.max(0,current)}/{max}</span>
    </div>
  );
};

const SpecialMeter = ({ charge }) => (
  <div style={{ display:'flex', alignItems:'center', gap:'8px' }}>
    <span style={{ fontFamily:'Bangers', fontSize:'14px', color:'#ff3547', letterSpacing:'1px' }}>SPECIAL</span>
    <div style={{ width:'120px', height:'14px', background:'#0a0a20', borderRadius:'7px', border:'2px solid #ff354740', overflow:'hidden' }}>
      <div style={{ height:'100%', width:`${charge}%`, background:'linear-gradient(90deg,#ff6b2e,#ff3547)', transition:'width 0.3s', boxShadow: charge >= 100 ? '0 0 16px #ff3547' : 'none', borderRadius:'7px', animation: charge >= 100 ? 'meterPulse 0.6s ease-in-out infinite' : 'none' }} />
    </div>
    {charge >= 100 && <span style={{ fontFamily:'Bangers', fontSize:'12px', color:'#ff3547', animation:'meterPulse 0.5s ease-in-out infinite', letterSpacing:'1px' }}>READY!</span>}
  </div>
);

const ComboDisplay = ({ combo, thresholdData }) => {
  if (!thresholdData || combo < 3) return null;
  return (
    <div style={{ textAlign:'center', fontFamily:'Bangers', fontSize:`${Math.min(22 + combo * 2, 44)}px`, color: thresholdData.color, textShadow:`0 0 20px ${thresholdData.color}88, 2px 2px 0 #000`, letterSpacing:'2px', animation:'comboPop 0.25s ease-out', pointerEvents:'none' }}>
      {thresholdData.label}{combo}!
    </div>
  );
};

const ExerciseTracker = ({ punches, squats, dodges, goals }) => {
  const items = [
    { label:'PUNCHES', cur: punches, goal: goals.punches, color:'#4a9eff' },
    { label:'SQUATS',  cur: squats,  goal: goals.squats,  color:'#f5c518' },
    { label:'DODGES',  cur: dodges,  goal: goals.dodges,  color:'#00d97e' },
  ];
  return (
    <div style={{ display:'flex', gap:'20px', alignItems:'center' }}>
      {items.map(item => (
        <div key={item.label} style={{ textAlign:'center' }}>
          <div style={{ fontFamily:'monospace', fontSize:'10px', color: item.cur >= item.goal ? item.color : '#5568aa', marginBottom:'4px', letterSpacing:'1px', transition:'color 0.3s' }}>
            {item.label} {item.cur >= item.goal ? '✓' : `${item.cur}/${item.goal}`}
          </div>
          <div style={{ display:'flex', gap:'3px' }}>
            {Array.from({ length: item.goal }, (_, i) => (
              <div key={i} style={{ width:'11px', height:'11px', borderRadius:'2px', background: i < item.cur ? item.color : '#1a1a3a', border:`1px solid ${item.color}44`, boxShadow: i < item.cur ? `0 0 5px ${item.color}70` : 'none', transition:'all 0.15s' }} />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};

const HitEffects = ({ effects }) => (
  <>
    {effects.map(e => (
      <div key={e.id} style={{ position:'fixed', left: e.x, top: e.y, fontFamily:'Bangers', fontSize:`${e.size || 40}px`, color: e.color || '#f5c518', textShadow:'2px 2px 0 #000, -1px -1px 0 #0008', pointerEvents:'none', zIndex:999, whiteSpace:'nowrap', transform:`translateX(-50%) translateY(${e.drift || 0}px)`, opacity: e.opacity, transition:'opacity 0.5s ease, transform 0.5s ease', letterSpacing:'1px' }}>
        {e.text}
      </div>
    ))}
  </>
);

const Projectile = ({ proj, bossId }) => {
  const boss = window.GAME_DATA.bosses.find(b => b.id === bossId);
  return (
    <div style={{ position:'absolute', top:'40%', right: proj.landed ? '-20px' : '260px', fontSize:'32px', animation:'projectileFly 0.85s ease-in forwards', zIndex:10, pointerEvents:'none' }}>
      {boss?.projectileShape || '💥'}
    </div>
  );
};

const MoveBtn = ({ moveKey, moveData, onClick, disabled, isActive }) => (
  <button onClick={onClick} disabled={disabled} style={{ background: isActive ? `${moveData.color}33` : 'rgba(255,255,255,0.04)', border:`2px solid ${isActive ? moveData.color : moveData.color+'44'}`, borderRadius:'8px', padding:'6px 10px', color: moveData.color, fontFamily:'Bangers', fontSize:'14px', letterSpacing:'0.5px', cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.45 : 1, transition:'all 0.1s', display:'flex', flexDirection:'column', alignItems:'center', gap:'2px', minWidth:'58px', boxShadow: isActive ? `0 0 12px ${moveData.color}66` : 'none', transform: isActive ? 'scale(1.08)' : 'scale(1)' }}>
    <span style={{ fontSize:'10px', opacity:0.7, fontFamily:'monospace' }}>[{moveData.key}]</span>
    <span>{moveData.name}</span>
  </button>
);

const BossDialog = ({ text }) => {
  if (!text) return null;
  return (
    <div style={{ position:'absolute', top:'-55px', right:'10px', background:'#0e0e28', border:'2px solid #334', borderRadius:'10px', padding:'8px 14px', maxWidth:'220px', fontFamily:'Nunito', fontSize:'13px', color:'#dde', animation:'fadeIn 0.2s ease', zIndex:20, whiteSpace:'nowrap' }}>
      <span style={{ fontSize:'11px', color:'#888' }}>👾 </span>{text}
      <div style={{ position:'absolute', bottom:'-10px', right:'20px', width:0, height:0, borderLeft:'8px solid transparent', borderRight:'8px solid transparent', borderTop:'10px solid #334' }} />
    </div>
  );
};

const WebcamPlaceholder = ({ lastMove, isBlocking, isDodging }) => (
  <div style={{ width:'100%', height:'100%', background:'#08080f', border:'2px solid #252548', borderRadius:'12px', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', position:'relative', overflow:'hidden' }}>
    <div style={{ position:'absolute', top:'10px', left:'12px', display:'flex', alignItems:'center', gap:'6px' }}>
      <div style={{ width:'8px', height:'8px', borderRadius:'50%', background:'#00d97e', boxShadow:'0 0 8px #00d97e', animation:'pulse 1.5s ease-in-out infinite' }} />
      <span style={{ fontFamily:'monospace', fontSize:'10px', color:'#00d97e', letterSpacing:'1px' }}>MEDIAPIPE ACTIVE</span>
    </div>
    {/* Silhouette */}
    <div style={{ position:'relative', marginBottom:'8px' }}>
      <div style={{ width:'44px', height:'44px', borderRadius:'50%', background:'#1a2a4a', border:'2px solid #334488', margin:'0 auto 4px' }} />
      <div style={{ width:'72px', height:'88px', background:'#1a2a4a', borderRadius:'12px 12px 4px 4px', margin:'0 auto', position:'relative' }}>
        {lastMove && <div style={{ position:'absolute', inset:0, borderRadius:'inherit', background:`${window.GAME_DATA.moves[lastMove]?.color || '#fff'}18`, animation:'poseFlash 0.3s ease-out', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'22px' }} />}
        {/* Arm indicator */}
        <div style={{ position:'absolute', top:'20px', left:'-24px', width:'28px', height:'10px', background: isDodging ? '#f5c51880' : isBlocking ? '#00d97e80' : lastMove === 'jab' ? '#4a9eff80' : '#334488', borderRadius:'5px', transition:'background 0.2s', transform:'rotate(20deg)' }} />
        <div style={{ position:'absolute', top:'20px', right:'-24px', width:'28px', height:'10px', background: isDodging ? '#f5c51880' : isBlocking ? '#00d97e80' : lastMove === 'cross' ? '#f5c51880' : '#334488', borderRadius:'5px', transition:'background 0.2s', transform:'rotate(-20deg)' }} />
      </div>
      <div style={{ display:'flex', gap:'10px', marginTop:'2px', justifyContent:'center' }}>
        {[0,1].map(i => <div key={i} style={{ width:'22px', height:'44px', background:'#1a2a4a', borderRadius:'4px 4px 8px 8px' }} />)}
      </div>
    </div>
    {lastMove && <div style={{ fontFamily:'Bangers', fontSize:'16px', color: window.GAME_DATA.moves[lastMove]?.color || '#f5c518', letterSpacing:'2px', textShadow:`0 0 10px ${window.GAME_DATA.moves[lastMove]?.color || '#f5c518'}88`, animation:'fadeIn 0.1s' }}>{window.GAME_DATA.moves[lastMove]?.name?.toUpperCase()}</div>}
    {isBlocking && <div style={{ fontFamily:'Bangers', fontSize:'16px', color:'#00d97e', letterSpacing:'2px' }}>BLOCKING</div>}
    {isDodging && <div style={{ fontFamily:'Bangers', fontSize:'16px', color:'#f5c518', letterSpacing:'2px' }}>DODGE!</div>}
    <div style={{ position:'absolute', bottom:'10px', left:'12px', fontFamily:'monospace', fontSize:'9px', color:'#334466', letterSpacing:'1px' }}>POSE DETECTION v2.4</div>
    {/* Scanlines */}
    <div style={{ position:'absolute', inset:0, backgroundImage:'repeating-linear-gradient(0deg,transparent,transparent 3px,rgba(0,0,0,0.15) 3px,rgba(0,0,0,0.15) 4px)', pointerEvents:'none', borderRadius:'inherit' }} />
  </div>
);

Object.assign(window, { HealthBar, SpecialMeter, ComboDisplay, ExerciseTracker, HitEffects, Projectile, MoveBtn, BossDialog, WebcamPlaceholder });
