import json
import os
import re
import subprocess
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PG_DIR = Path(os.environ.get("PLAYGAMA_OUT_DIR", str(REPO_ROOT.parent / "playgama-builds")))
OUT_JSON = Path(os.environ.get("SDK_QA_OUT_JSON", str(REPO_ROOT.parent / "qa-evidence-20270102" / "playgama-sdk-v24-offline-results.json")))
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

batches = []
for f in sorted(PG_DIR.glob("*-playgama.zip")):
    html = zipfile.ZipFile(f).read("index.html").decode("utf-8")
    adapter = next(
        s for s in re.findall(r"<script(?:\s[^>]*)?>([\s\S]*?)</script>", html)
        if "Unified Adapter" in s
    )
    batches.append([f.name, adapter])

runner = r"""
const vm = require('vm');
let inp = '';
process.stdin.on('data', d => inp += d);
process.stdin.on('end', async () => {
  const results = [];
  let allPass = true;
  for (const [name, code] of JSON.parse(inp)) {
    function makeEnv(initialUserMuted = false, initialAudioEnabled = true) {
      let tempMute = false, platformMute = false, userMuted = initialUserMuted;
      let timers = new Map(), nextTid = 1, handlers = {}, platHandlers = {}, gameHandlers = {}, events = [];
      let resolveInit;
      const initP = new Promise(r => resolveInit = r);
      const ctx = {
        Promise, Date,
        document: { hidden: false, head: { appendChild() {} }, createElement() { return {}; }, querySelectorAll() { return []; } },
        setTimeout: (f, ms) => { const id = nextTid++; timers.set(id, f); return id; },
        clearTimeout: (id) => { timers.delete(id); },
        setInterval: () => 0,
      };
      ctx.window = ctx;
      ctx.SFX = {
        get muted() { return userMuted; },
        set muted(v) { userMuted = v; },
        setPlatformMute: (v) => { platformMute = !!v; },
        setTempMute: (t, prev) => { tempMute = !!t; if (!t && typeof prev === 'boolean') userMuted = prev; }
      };
      ctx.GameSDK = {};
      ctx.bridge = {
        initialize: () => initP,
        platform: {
          isAudioEnabled: initialAudioEnabled,
          sendMessage: (x) => events.push(x),
          on: (k, f) => { platHandlers[k] = f; }
        },
        game: { on: (k, f) => { gameHandlers[k] = f; } },
        advertisement: {
          setMinimumDelayBetweenInterstitial() {},
          on: (k, f) => { handlers[k] = f; },
          off: (k, f) => { if (handlers[k] === f) delete handlers[k]; },
          showInterstitial() {},
          showRewarded() {}
        }
      };
      vm.runInNewContext(code, ctx);
      return {
        ctx, events, handlers, platHandlers, gameHandlers, timers,
        getTempMute: () => tempMute,
        getPlatformMute: () => platformMute,
        getUserMuted: () => userMuted,
        resolveInit: async () => { resolveInit(); await initP; await Promise.resolve(); await Promise.resolve(); }
      };
    }

    // 1. readyOnly + dedupe + pauseResume + hideShow
    const e1 = makeEnv(false, true);
    await e1.resolveInit();
    await e1.ctx.GameSDK.init();
    const readyOnly = e1.events.join() === 'game_ready';
    e1.ctx.GameSDK.gameplayStart();
    e1.ctx.GameSDK.gameplayStart();
    const dedupe = e1.events.join() === 'game_ready,gameplay_started';
    e1.platHandlers.pause_state_changed(true);
    e1.platHandlers.pause_state_changed(false);
    const pauseResume = e1.events.slice(-2).join() === 'gameplay_stopped,gameplay_started';
    e1.gameHandlers.visibility_state_changed('hidden');
    e1.gameHandlers.visibility_state_changed('visible');
    const hideShow = e1.events.slice(-2).join() === 'gameplay_stopped,gameplay_started';

    // 2. OR-state platform mute (audio_state_changed(false) survives pause/resume & hide/show; audio(true) while hidden stays muted!)
    e1.platHandlers.audio_state_changed(false);
    e1.platHandlers.pause_state_changed(true);
    e1.platHandlers.pause_state_changed(false);
    const platformMutedAfterPauseResume = e1.getPlatformMute() === true;

    e1.gameHandlers.visibility_state_changed('hidden');
    e1.gameHandlers.visibility_state_changed('visible');
    const platformMutedAfterHideShow = e1.getPlatformMute() === true;

    e1.gameHandlers.visibility_state_changed('hidden');
    e1.platHandlers.audio_state_changed(true);
    const audioEnableWhileHiddenStaysMuted = e1.getPlatformMute() === true;
    e1.gameHandlers.visibility_state_changed('visible');
    const unmutedWhenVisibleAndEnabled = e1.getPlatformMute() === false;

    // 3. Early gameplayStart preserved before init
    const e2 = makeEnv(false, true);
    e2.ctx.GameSDK.gameplayStart();
    await e2.resolveInit();
    const earlyPreserved = e2.events.join() === 'game_ready,gameplay_started';

    // 4. Late interstitial timeout + userMuted preservation
    const e3 = makeEnv(true, true);
    await e3.resolveInit();
    e3.ctx.GameSDK.gameplayStart();
    let complete = 0;
    e3.ctx.GameSDK.requestMidgameAd(() => complete++);
    const oldInt = e3.handlers.interstitial_state_changed;
    oldInt('opened');
    [...e3.timers.values()][0]();
    oldInt('opened');
    oldInt('closed');
    const lateInterstitial = complete === 1 && !e3.getTempMute() && e3.getUserMuted() === true && !e3.handlers.interstitial_state_changed && e3.timers.size === 0 && !e3.ctx.GameSDK.isAdPlaying;

    // 5. Rewarded once + busy cancel + late rewarded timeout
    const e4 = makeEnv(false, true);
    await e4.resolveInit();
    e4.ctx.GameSDK.gameplayStart();
    let reward = 0, cancel = 0, busy = 0;
    e4.ctx.GameSDK.requestRewardedAd(() => reward++, () => cancel++);
    const rew = e4.handlers.rewarded_state_changed;
    e4.ctx.GameSDK.requestRewardedAd(() => {}, () => busy++);
    rew('opened'); rew('rewarded'); rew('rewarded'); rew('closed'); rew('closed');
    const rewardOnce = reward === 1 && cancel === 0 && busy === 1 && !e4.getTempMute() && !e4.handlers.rewarded_state_changed && e4.timers.size === 0;

    e4.ctx.GameSDK.requestRewardedAd(() => reward++, () => cancel++);
    const stale = e4.handlers.rewarded_state_changed;
    [...e4.timers.values()][0]();
    stale('opened'); stale('rewarded'); stale('closed');
    const lateReward = cancel === 1 && reward === 1 && !e4.getTempMute() && !e4.handlers.rewarded_state_changed && e4.timers.size === 0;

    const tests = {
      readyOnly, dedupe, pauseResume, hideShow, earlyPreserved,
      platformMutedAfterPauseResume, platformMutedAfterHideShow,
      audioEnableWhileHiddenStaysMuted, unmutedWhenVisibleAndEnabled,
      lateInterstitial, rewardOnce, lateReward
    };
    const pass = Object.values(tests).every(Boolean);
    if (!pass) allPass = false;
    results.push({ name, pass, tests });
  }
  console.log(JSON.stringify({ allPass, total: results.length, passed: results.filter(r => r.pass).length, results }, null, 2));
  process.exit(allPass ? 0 : 1);
});
"""

p = subprocess.run(["node", "-e", runner], input=json.dumps(batches), text=True, encoding="utf-8", capture_output=True)
OUT_JSON.write_text(p.stdout, encoding="utf-8")
print(p.stdout)
if p.returncode != 0:
    print("STDERR:", p.stderr)
    raise SystemExit(p.returncode)
