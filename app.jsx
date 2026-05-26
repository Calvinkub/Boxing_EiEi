// App root — screen routing + global state

const { useState, useEffect } = React;

const App = ({ tweaks }) => {
  const [screen,   setScreen]   = useState('title');   // title | select | fight | victory | gameover
  const [bossId,   setBossId]   = useState(null);
  const [fightKey, setFightKey] = useState(0);          // remount fight on retry
  const [fightStats, setFightStats] = useState(null);

  // Persist unlocked bosses in localStorage
  const [unlocked, setUnlocked] = useState(() => {
    try { return JSON.parse(localStorage.getItem('fbb_unlocked') || '["office-worker"]'); }
    catch { return ['office-worker']; }
  });

  const saveUnlocked = (list) => {
    setUnlocked(list);
    localStorage.setItem('fbb_unlocked', JSON.stringify(list));
  };

  const bosses = window.GAME_DATA.bosses;

  const startFight = (id) => {
    setBossId(id);
    setFightKey(k => k + 1);
    setScreen('fight');
  };

  const handleVictory = (stats) => {
    setFightStats(stats);
    // Unlock next boss
    const idx  = bosses.findIndex(b => b.id === bossId);
    const next = bosses[idx + 1];
    if (next && !unlocked.includes(next.id)) {
      saveUnlocked([...unlocked, next.id]);
    }
    setScreen('victory');
  };

  const handleDefeat = (stats) => {
    setFightStats(stats);
    setScreen('gameover');
  };

  const currentBoss    = bosses.find(b => b.id === bossId);
  const nextBossIdx    = bosses.findIndex(b => b.id === bossId) + 1;
  const nextBoss       = bosses[nextBossIdx] || null;
  const nextUnlocked   = nextBoss && unlocked.includes(nextBoss.id) ? nextBoss : null;

  const difficulty = tweaks?.difficulty || 'normal';

  switch (screen) {
    case 'title':
      return (
        <TitleScreen
          onStart={() => setScreen('select')}
          unlockedBosses={unlocked}
        />
      );

    case 'select':
      return (
        <BossSelectScreen
          onSelect={startFight}
          unlockedBosses={unlocked}
          onBack={() => setScreen('title')}
        />
      );

    case 'fight':
      return (
        <FightScreen
          key={fightKey}
          bossId={bossId}
          difficulty={difficulty}
          onVictory={handleVictory}
          onDefeat={handleDefeat}
        />
      );

    case 'victory':
      return (
        <VictoryScreen
          boss={currentBoss}
          stats={fightStats || {}}
          nextBossUnlocked={nextUnlocked}
          onNext={nextBoss && unlocked.includes(nextBoss.id) ? () => startFight(nextBoss.id) : null}
          onMenu={() => setScreen('title')}
        />
      );

    case 'gameover':
      return (
        <GameOverScreen
          boss={currentBoss}
          stats={fightStats || {}}
          onRetry={() => startFight(bossId)}
          onMenu={() => setScreen('title')}
        />
      );

    default:
      return null;
  }
};

// ── Tweaks wiring ────────────────────────────────────────────────
const AppWithTweaks = () => {
  const { tweaks, TweaksPanel, TweakSection, TweakRadio, TweakToggle, useTweaks } = window;

  const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
    "difficulty": "normal",
    "muted": false,
    "resetProgress": false
  }/*EDITMODE-END*/;

  const [t, setTweak] = useTweaks(TWEAK_DEFAULTS);

  useEffect(() => {
    window.SoundEngine?.setMuted(t.muted);
  }, [t.muted]);

  useEffect(() => {
    if (t.resetProgress) {
      localStorage.removeItem('fbb_unlocked');
      setTweak('resetProgress', false);
      window.location.reload();
    }
  }, [t.resetProgress]);

  return (
    <>
      <App tweaks={t} />
      <TweaksPanel>
        <TweakSection label="GAME SETTINGS">
          <TweakRadio
            label="Difficulty"
            tweakKey="difficulty"
            options={['easy', 'normal', 'hard']}
            value={t.difficulty}
            onChange={v => setTweak('difficulty', v)}
          />
          <TweakToggle
            label="Mute Sound"
            tweakKey="muted"
            value={t.muted}
            onChange={v => setTweak('muted', v)}
          />
          <TweakToggle
            label="Reset Progress"
            tweakKey="resetProgress"
            value={t.resetProgress}
            onChange={v => setTweak('resetProgress', v)}
          />
        </TweakSection>
      </TweaksPanel>
    </>
  );
};

ReactDOM.createRoot(document.getElementById('root')).render(<AppWithTweaks />);
