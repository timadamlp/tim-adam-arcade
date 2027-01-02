import os
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ARCADE_GAMES = REPO_ROOT / "games"
SCRATCH_ROOT = REPO_ROOT.parent
PG_OUT_DIR = Path(os.environ.get("PLAYGAMA_OUT_DIR", str(SCRATCH_ROOT / "playgama-builds")))
PORTAL_OUT_DIR = Path(os.environ.get("PORTAL_OUT_DIR", str(SCRATCH_ROOT / "portal-builds")))
PG_OUT_DIR.mkdir(parents=True, exist_ok=True)
PORTAL_OUT_DIR.mkdir(parents=True, exist_ok=True)

PLAYGAMA_SCRIPT_TAG = '<script src="https://bridge.playgama.com/v2/stable/playgama-bridge.js"></script>'

PLAYGAMA_ADAPTER_JS = r"""
/* Playgama Bridge SDK v2.2 Unified Adapter (v2.4 OR-PlatformMute & Ad-Safety Hardened) */
(function () {
  const baseSDK = window.GameSDK || {};
  const IS_IDLE_CLICKER = __IS_IDLE_CLICKER__;
  let pgReady = false;
  let pgInitPromise = null;
  let gameReadySent = false;
  let gameplayWanted = false;
  let gameplayActiveSent = false;
  let platformAudioDisabled = false;
  let platformPaused = false;
  let pageHidden = false;
  let firstGameplayTs = 0;
  let lastInterstitialTs = 0;
  let lastInterstitialAttemptTs = 0;

  function setAudioMute(muted) {
    if (window.AudioFX && typeof window.AudioFX.setPlatformMute === 'function') {
      window.AudioFX.setPlatformMute(!!muted);
    }
    if (window.SFX && typeof window.SFX.setPlatformMute === 'function') {
      window.SFX.setPlatformMute(!!muted);
    }
  }

  function syncPlatformMute() {
    setAudioMute(platformAudioDisabled || platformPaused || pageHidden);
  }

  function setTempMute(temp, prev) {
    if (window.AudioFX && typeof window.AudioFX.setTempMute === 'function') {
      window.AudioFX.setTempMute(!!temp, prev);
    }
    if (window.SFX && typeof window.SFX.setTempMute === 'function') {
      window.SFX.setTempMute(!!temp, prev);
    }
  }

  function getPrevMuted() {
    if (window.AudioFX) return !!(window.AudioFX.userMuted || window.AudioFX.muted);
    if (window.SFX) return !!(window.SFX.userMuted || window.SFX.muted);
    return false;
  }

  function getMinInterstitialDelayMs() {
    const raw = Number(window.bridge?.advertisement?.minimumDelayBetweenInterstitial);
    if (Number.isFinite(raw) && raw >= 30) return raw * 1000;
    return 60000;
  }

  function syncGameplayState() {
    if (!pgReady || !window.bridge?.platform?.sendMessage) return;
    const shouldBeActive = gameplayWanted && !PlaygamaSDK.isAdPlaying && !platformPaused && !pageHidden;
    if (shouldBeActive && !gameplayActiveSent) {
      gameplayActiveSent = true;
      if (!firstGameplayTs) firstGameplayTs = Date.now();
      try { window.bridge.platform.sendMessage('gameplay_started'); } catch (_) {}
    } else if (!shouldBeActive && gameplayActiveSent) {
      gameplayActiveSent = false;
      try { window.bridge.platform.sendMessage('gameplay_stopped'); } catch (_) {}
    }
  }

  function initPlaygamaBridge() {
    if (pgInitPromise) return pgInitPromise;
    if (!window.bridge || typeof window.bridge.initialize !== 'function') {
      pgInitPromise = Promise.resolve(false);
      return pgInitPromise;
    }
    pgInitPromise = window.bridge.initialize().then(() => {
      pgReady = true;
      PlaygamaSDK.initialized = true;
      try {
        if (window.bridge.advertisement && typeof window.bridge.advertisement.setMinimumDelayBetweenInterstitial === 'function') {
          window.bridge.advertisement.setMinimumDelayBetweenInterstitial(60);
        }
        if (window.bridge.platform && window.bridge.platform.isAudioEnabled === false) {
          platformAudioDisabled = true;
          syncPlatformMute();
        }
        if (window.bridge.platform && typeof window.bridge.platform.on === 'function') {
          window.bridge.platform.on('audio_state_changed', (isEnabled) => {
            platformAudioDisabled = !isEnabled;
            syncPlatformMute();
          });
          window.bridge.platform.on('pause_state_changed', (isPaused) => {
            platformPaused = !!isPaused;
            syncPlatformMute();
            syncGameplayState();
          });
        }
        if (window.bridge.game && typeof window.bridge.game.on === 'function') {
          window.bridge.game.on('visibility_state_changed', (state) => {
            pageHidden = (state === 'hidden');
            syncPlatformMute();
            syncGameplayState();
          });
        }
        if (!gameReadySent && window.bridge.platform && typeof window.bridge.platform.sendMessage === 'function') {
          gameReadySent = true;
          window.bridge.platform.sendMessage('game_ready');
        }
      } catch (_) {}
      syncGameplayState();
      return true;
    }).catch(() => false);
    return pgInitPromise;
  }

  initPlaygamaBridge();

  try {
    if (document.head && document.createElement) {
      const st = document.createElement('style');
      st.textContent = '@keyframes pgAdPulse{0%,100%{box-shadow:0 0 0 0 rgba(255,200,61,0)}50%{box-shadow:0 0 0 6px rgba(255,200,61,0.55)}} .pg-ad-pulse{animation:pgAdPulse 1.1s ease-in-out 3;}';
      document.head.appendChild(st);
      setInterval(() => {
        if (document.hidden) return;
        document.querySelectorAll('.btn-ad, [id^="ad-btn-"]').forEach((el) => {
          if (el.offsetParent === null) return;
          el.classList.remove('pg-ad-pulse');
          void el.offsetWidth;
          el.classList.add('pg-ad-pulse');
        });
      }, 65000);
    }
  } catch (_) {}

  const PlaygamaSDK = Object.assign({}, baseSDK, {
    isCrazyGames: false,
    isPlaygama: true,
    initialized: false,
    isAdPlaying: false,

    async init() {
      await initPlaygamaBridge();
      this.initialized = pgReady;
      syncGameplayState();
    },

    gameplayStart() {
      gameplayWanted = true;
      if (!firstGameplayTs) firstGameplayTs = Date.now();
      syncGameplayState();
    },

    maybeShowInterstitial(graceMs = 35000) {
      const now = Date.now();
      if (this.isAdPlaying || !firstGameplayTs) return;
      if (now - firstGameplayTs < graceMs) return;
      if (now - lastInterstitialAttemptTs < 12000) return;
      const minDelay = getMinInterstitialDelayMs();
      if (lastInterstitialTs > 0 && now - lastInterstitialTs < minDelay) return;
      lastInterstitialAttemptTs = now;
      this.requestMidgameAd();
    },

    gameplayStop() {
      const wasWanted = gameplayWanted;
      gameplayWanted = false;
      syncGameplayState();
      if (wasWanted) {
        this.maybeShowInterstitial(35000);
      }
    },

    happytime() {
      if (!pgReady || !window.bridge?.platform?.sendMessage) return;
      try { window.bridge.platform.sendMessage('player_got_achievement'); } catch (_) {}
      if (IS_IDLE_CLICKER) {
        this.maybeShowInterstitial(45000);
      }
    },

    requestMidgameAd(onDone) {
      if (this.isAdPlaying) {
        if (typeof onDone === 'function') onDone();
        return;
      }
      if (!pgReady || !window.bridge?.advertisement?.showInterstitial) {
        if (typeof onDone === 'function') onDone();
        return;
      }
      this.isAdPlaying = true;
      syncGameplayState();
      const prevMuted = getPrevMuted();
      let settled = false;
      let timerId = null;

      const onState = (state) => {
        if (settled) return;
        if (state === 'opened') {
          lastInterstitialTs = Date.now();
          setTempMute(true);
        } else if (state === 'closed') {
          lastInterstitialTs = Date.now();
          done();
        } else if (state === 'failed') {
          done();
        }
      };

      const done = () => {
        if (settled) return;
        settled = true;
        if (timerId !== null) {
          try { clearTimeout(timerId); } catch (_) {}
          timerId = null;
        }
        try { window.bridge.advertisement.off('interstitial_state_changed', onState); } catch (_) {}
        this.isAdPlaying = false;
        setTempMute(false, prevMuted);
        syncPlatformMute();
        syncGameplayState();
        if (typeof onDone === 'function') onDone();
      };

      try {
        window.bridge.advertisement.on('interstitial_state_changed', onState);
        timerId = setTimeout(done, 45000);
        window.bridge.advertisement.showInterstitial();
      } catch (_) {
        done();
      }
    },

    requestRewardedAd(onReward, onCancel) {
      if (this.isAdPlaying) {
        if (typeof onCancel === 'function') onCancel();
        return;
      }
      if (!pgReady || !window.bridge?.advertisement?.showRewarded) {
        if (typeof baseSDK.requestRewardedAd === 'function') {
          baseSDK.requestRewardedAd.call(this, onReward, onCancel);
          return;
        }
        if (typeof onCancel === 'function') onCancel();
        return;
      }
      this.isAdPlaying = true;
      syncGameplayState();
      const prevMuted = getPrevMuted();
      setTempMute(true);
      let earned = false;
      let settled = false;
      let timerId = null;

      const onState = (state) => {
        if (settled) return;
        if (state === 'opened') {
          setTempMute(true);
        } else if (state === 'rewarded') {
          earned = true;
        } else if (state === 'closed') {
          finish(earned);
        } else if (state === 'failed') {
          finish(false);
        }
      };

      const finish = (granted) => {
        if (settled) return;
        settled = true;
        if (timerId !== null) {
          try { clearTimeout(timerId); } catch (_) {}
          timerId = null;
        }
        try { window.bridge.advertisement.off('rewarded_state_changed', onState); } catch (_) {}
        this.isAdPlaying = false;
        setTempMute(false, prevMuted);
        syncPlatformMute();
        if (granted && typeof onReward === 'function') onReward();
        else if (!granted && typeof onCancel === 'function') onCancel();
        syncGameplayState();
      };

      try {
        window.bridge.advertisement.on('rewarded_state_changed', onState);
        timerId = setTimeout(() => finish(false), 65000);
        window.bridge.advertisement.showRewarded();
      } catch (_) {
        finish(false);
      }
    }
  });

  window.GameSDK = PlaygamaSDK;
})();
"""

GAMES = [
    ("01", "dragon-hoard"),
    ("02", "neon-slayer"),
    ("03", "night-shift-1999"),
    ("04", "rune-deck"),
    ("05", "truth-protocol"),
    ("06", "office-slacker"),
    ("07", "forge-merge"),
    ("08", "dungeon-merge"),
    ("09", "potion-rush"),
    ("10", "vampire-bastion"),
    ("11", "space-miner"),
]

def check_scripts(html, label):
    scripts = re.findall(r"<script(?:\s[^>]*)?>([\s\S]*?)</script>", html)
    checked = 0
    for idx, js in enumerate(scripts):
        if not js.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(js)
            tmp_path = tf.name
        try:
            res = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"Syntax error in {label} script #{idx}: {res.stderr}")
            checked += 1
        finally:
            os.remove(tmp_path)
    return checked

def build_all():
    for num, slug in GAMES:
        src_html = ARCADE_GAMES / slug / "index.html"
        raw_html = src_html.read_text(encoding="utf-8")
        check_scripts(raw_html, f"{slug}-portal")

        portal_zip = PORTAL_OUT_DIR / f"{num}-{slug}.zip"
        with zipfile.ZipFile(portal_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("index.html", raw_html.encode("utf-8"))

        pg_html = raw_html
        cg_tag = '<script src="https://sdk.crazygames.com/crazygames-sdk-v3.js"></script>'
        if cg_tag in pg_html:
            pg_html = pg_html.replace(cg_tag, PLAYGAMA_SCRIPT_TAG, 1)
        else:
            pg_html = pg_html.replace("<head>", f"<head>\n  {PLAYGAMA_SCRIPT_TAG}", 1)

        is_idle = "true" if slug in ("dragon-hoard", "space-miner") else "false"
        adapter_code = PLAYGAMA_ADAPTER_JS.replace("__IS_IDLE_CLICKER__", is_idle)
        pg_html = pg_html.replace("</body>", f"<script>\n{adapter_code}\n</script>\n</body>", 1)
        checked = check_scripts(pg_html, f"{slug}-playgama")

        pg_zip = PG_OUT_DIR / f"{num}-{slug}-playgama.zip"
        with zipfile.ZipFile(pg_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("index.html", pg_html.encode("utf-8"))
            zf.writestr("playgama-bridge-config.json", b"{}\n")

        print(f"OK {num}-{slug} | scripts={checked} | pg={pg_zip.stat().st_size/1024:.2f}KB | portal={portal_zip.stat().st_size/1024:.2f}KB")

if __name__ == "__main__":
    build_all()
