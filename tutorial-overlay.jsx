// Multi-step tutorial overlay shown before first fight

const { useState } = React;

const STEPS = [
  {
    icon: '📷',
    title: 'GET IN POSITION',
    color: '#4a9eff',
    content: (
      <div style={{ display:'flex', flexDirection:'column', gap:'16px' }}>
        <div style={{ display:'flex', gap:'20px', alignItems:'center', justifyContent:'center' }}>
          {/* Distance diagram */}
          <div style={{ position:'relative', width:'160px', height:'120px', background:'#0a0a20', borderRadius:'10px', border:'1px solid #224', overflow:'hidden' }}>
            <div style={{ position:'absolute', bottom:'10px', left:'20px', width:'28px', height:'55px', background:'#4a9eff33', border:'2px solid #4a9eff', borderRadius:'6px 6px 3px 3px' }}>
              <div style={{ width:'18px', height:'18px', borderRadius:'50%', background:'#4a9eff', margin:'0 auto' }} />
            </div>
            <div style={{ position:'absolute', bottom:'10px', right:'20px', width:'24px', height:'44px', background:'#ffffff22', border:'2px solid #888', borderRadius:'4px' }}>
              <div style={{ width:'16px', height:'2px', background:'#888', position:'absolute', top:'-6px', left:'3px' }} />
            </div>
            <div style={{ position:'absolute', bottom:'30px', left:'54px', right:'50px', height:'1px', background:'#f5c51844', borderTop:'2px dashed #f5c51888' }} />
            <div style={{ position:'absolute', bottom:'14px', left:'50%', transform:'translateX(-50%)', fontFamily:'monospace', fontSize:'9px', color:'#f5c518' }}>6–8 ft</div>
          </div>
          <div style={{ display:'flex', flexDirection:'column', gap:'10px' }}>
            {[['✅','Stand 6–8 ft from camera'],['✅','Full body visible'],['✅','Good lighting'],['✅','Clear background']].map(([e,t]) => (
              <div key={t} style={{ display:'flex', gap:'8px', alignItems:'center', fontFamily:'Nunito', fontSize:'14px', color:'#ccd' }}>
                <span>{e}</span><span>{t}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    ),
  },
  {
    icon: '🥊',
    title: 'YOUR MOVES',
    color: '#f5c518',
    content: (
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'8px' }}>
        {[
          ['Left punch fwd',  'JAB',      '#4a9eff', 'J'],
          ['Right punch fwd', 'CROSS',    '#f5c518', 'F'],
          ['Punch upward',    'UPPERCUT', '#b76cff', 'U'],
          ['Wide swing',      'HOOK',     '#00d97e', 'H'],
          ['Lean left/right', 'DODGE',    '#ffaa44', 'A/D'],
          ['Bend knees',      'SQUAT',    '#ff9944', 'S'],
          ['Raise both arms', 'BLOCK',    '#88aaff', 'B'],
          ['Special meter full!', 'MEGA HIT', '#ff3547', 'SPACE'],
        ].map(([move, name, color, key]) => (
          <div key={name} style={{ display:'flex', alignItems:'center', gap:'8px', background:'rgba(255,255,255,0.04)', borderRadius:'8px', padding:'7px 10px', border:`1px solid ${color}33` }}>
            <div style={{ fontFamily:'Bangers', fontSize:'16px', color, minWidth:'72px', letterSpacing:'0.5px' }}>{name}</div>
            <div style={{ flex:1, fontFamily:'Nunito', fontSize:'12px', color:'#6678aa' }}>{move}</div>
            <div style={{ fontFamily:'monospace', fontSize:'10px', color:'#446', background:'#111', borderRadius:'3px', padding:'1px 4px', border:'1px solid #333' }}>[{key}]</div>
          </div>
        ))}
      </div>
    ),
  },
  {
    icon: '💪',
    title: 'EARN YOUR POWER',
    color: '#00d97e',
    content: (
      <div style={{ display:'flex', flexDirection:'column', gap:'16px' }}>
        <div style={{ fontFamily:'Nunito', fontSize:'14px', color:'#8899bb', textAlign:'center' }}>
          Complete exercise goals to charge your <span style={{ color:'#ff3547', fontFamily:'Bangers', fontSize:'16px', letterSpacing:'1px' }}>SPECIAL ATTACK</span>
        </div>
        <div style={{ display:'flex', gap:'16px', justifyContent:'center' }}>
          {[['👊','10 PUNCHES','#4a9eff'],['🏋️','5 SQUATS','#f5c518'],['⚡','3 DODGES','#00d97e']].map(([icon,label,color]) => (
            <div key={label} style={{ textAlign:'center', background:'rgba(255,255,255,0.04)', borderRadius:'12px', padding:'14px 18px', border:`2px solid ${color}44`, flex:1 }}>
              <div style={{ fontSize:'28px', marginBottom:'6px' }}>{icon}</div>
              <div style={{ fontFamily:'Bangers', fontSize:'15px', color, letterSpacing:'1px' }}>{label}</div>
            </div>
          ))}
        </div>
        <div style={{ textAlign:'center', fontFamily:'Bangers', fontSize:'16px', color:'#ff3547', letterSpacing:'2px', background:'rgba(255,53,71,0.08)', borderRadius:'8px', padding:'10px', border:'1px solid #ff354733' }}>
          → SPECIAL METER FILLS → PRESS SPACE → KA-POW!!!
        </div>
        <div style={{ fontFamily:'Nunito', fontSize:'13px', color:'#556688', textAlign:'center' }}>
          Combos boost your damage up to <span style={{ color:'#ff6b2e' }}>2.5×</span>. Keep hitting without breaks!
        </div>
      </div>
    ),
  },
  {
    icon: '⚔️',
    title: "LET'S FIGHT!",
    color: '#ff3547',
    content: (
      <div style={{ display:'flex', flexDirection:'column', gap:'14px', textAlign:'center' }}>
        <div style={{ fontFamily:'Nunito', fontSize:'14px', color:'#8899bb', lineHeight:1.6 }}>
          Watch the boss's <span style={{ color:'#ff6b2e' }}>speech bubble</span> — it telegraphs attacks.<br/>
          <span style={{ color:'#00d97e' }}>Block</span> to reduce damage. <span style={{ color:'#f5c518' }}>Dodge</span> to avoid completely.<br/>
          At <span style={{ color:'#ff3547' }}>25% HP</span> the boss <span style={{ color:'#ff3547', fontFamily:'Bangers', fontSize:'16px' }}>ENRAGES</span> — stay aggressive!
        </div>
        <div style={{ display:'flex', gap:'12px', justifyContent:'center', flexWrap:'wrap' }}>
          {[['🩺','Exercise IS the damage'],['⚡','Combo = damage boost'],['🛡️','Hold B to block'],['💀',"Boss enrages at 25% HP"]].map(([icon,tip]) => (
            <div key={tip} style={{ display:'flex', gap:'6px', alignItems:'center', background:'rgba(255,255,255,0.04)', borderRadius:'8px', padding:'8px 12px', fontFamily:'Nunito', fontSize:'12px', color:'#99aabb' }}>
              <span>{icon}</span><span>{tip}</span>
            </div>
          ))}
        </div>
      </div>
    ),
  },
];

const TutorialOverlay = ({ bossId, onDismiss }) => {
  const [step, setStep] = useState(0);
  const boss = window.GAME_DATA.bosses.find(b => b.id === bossId);
  const cur  = STEPS[step];
  const isLast = step === STEPS.length - 1;

  const handleNext = () => {
    window.SoundEngine?.play('uiClick');
    if (isLast) onDismiss();
    else setStep(s => s + 1);
  };
  const handleBack = () => {
    window.SoundEngine?.play('uiClick');
    setStep(s => s - 1);
  };

  return (
    <div style={{ position:'fixed', inset:0, background:'rgba(0,0,0,0.82)', zIndex:100, display:'flex', alignItems:'center', justifyContent:'center', padding:'16px', backdropFilter:'blur(4px)' }}>
      <div style={{ background:'linear-gradient(160deg,#0e0e28,#12122a)', border:`2px solid ${cur.color}55`, borderRadius:'20px', padding:'28px 32px', maxWidth:'600px', width:'100%', boxShadow:`0 0 60px ${cur.color}22`, animation:'fadeSlideUp 0.25s ease-out' }}>
        {/* Step dots */}
        <div style={{ display:'flex', justifyContent:'center', gap:'8px', marginBottom:'20px' }}>
          {STEPS.map((_, i) => (
            <div key={i} style={{ width: i===step?'24px':'8px', height:'8px', borderRadius:'4px', background: i===step ? cur.color : i<step ? cur.color+'88' : '#334', transition:'all 0.2s' }} />
          ))}
        </div>
        {/* Header */}
        <div style={{ textAlign:'center', marginBottom:'20px' }}>
          <div style={{ fontSize:'40px', marginBottom:'6px' }}>{cur.icon}</div>
          <div style={{ fontFamily:'Bangers', fontSize:'28px', color: cur.color, letterSpacing:'3px', textShadow:`0 0 20px ${cur.color}66` }}>{cur.title}</div>
        </div>
        {/* Content */}
        <div style={{ marginBottom:'24px' }}>{cur.content}</div>
        {/* Navigation */}
        <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
          <button onClick={step > 0 ? handleBack : onDismiss}
            style={{ fontFamily:'Bangers', fontSize:'16px', letterSpacing:'1px', color:'#556', background:'transparent', border:'2px solid #334', borderRadius:'8px', padding:'8px 20px', cursor:'pointer' }}>
            {step > 0 ? '← BACK' : 'SKIP'}
          </button>
          <div style={{ fontFamily:'monospace', fontSize:'11px', color:'#445' }}>{step+1} / {STEPS.length}</div>
          <button onClick={handleNext}
            style={{ fontFamily:'Bangers', fontSize:'18px', letterSpacing:'2px', color:'#0a0a20', background:`linear-gradient(135deg, ${cur.color}, ${cur.color}bb)`, border:'none', borderRadius:'10px', padding:'10px 28px', cursor:'pointer', boxShadow:`0 4px 16px ${cur.color}55` }}>
            {isLast ? "LET'S FIGHT! ⚔️" : 'NEXT →'}
          </button>
        </div>
      </div>
    </div>
  );
};

Object.assign(window, { TutorialOverlay });
