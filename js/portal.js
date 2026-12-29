(function () {
  const GAMES = {
    'dragon-hoard': {
      title: 'Dragon Hoard Clicker',
      genre: 'Idle Clicker · Boss Rush',
      src: 'games/dragon-hoard/index.html',
      playgama: 'https://playgama.ai/play/7jn3ko3b4mjcyo'
    },
    'neon-slayer': {
      title: 'Neon Slayer: 3-Min Survivor',
      genre: 'Action Survivor · 3 Heroes',
      src: 'games/neon-slayer/index.html',
      playgama: 'https://playgama.ai/play/odgfhlpvzuen4z'
    },
    'night-shift-1999': {
      title: 'Night Shift 1999: Anomaly Protocol',
      genre: 'Retro CRT Anomaly Thriller',
      src: 'games/night-shift-1999/index.html',
      playgama: 'https://playgama.ai/play/rr2wkp3hyfccnv'
    },
    'rune-deck': {
      title: 'Rune Deck: Dungeon Roguelike',
      genre: 'Tactical Deckbuilder · 10 Floors',
      src: 'games/rune-deck/index.html',
      playgama: 'https://playgama.ai/play/7rdeddky6zdg2n'
    },
    'truth-protocol': {
      title: 'Truth Protocol: Detective Interrogation',
      genre: 'Noir Detective · Live Polygraph',
      src: 'games/truth-protocol/index.html',
      playgama: 'https://playgama.ai/play/b6htvlyox2dnlu'
    },
    'office-slacker': {
      title: 'Office Slacker: Boss Alert!',
      genre: 'Viral Office Meme · Reflex',
      src: 'games/office-slacker/index.html',
      playgama: 'https://playgama.ai/play/rvopek4rmy7mwf'
    },
    'forge-merge': {
      title: 'Forge & Merge: Cyber Defense',
      genre: 'Cyber Merge Tower Defense · T6 Orbitals',
      src: 'games/forge-merge/index.html',
      playgama: 'https://playgama.ai/play/jmhawtx2potysq'
    },
    'dungeon-merge': {
      title: 'Dungeon Merge: Auto-Battler',
      genre: 'Fantasy Merge Auto-Battler · ★5 Synergies',
      src: 'games/dungeon-merge/index.html',
      playgama: 'https://playgama.ai/play/r5ugipk6xhjip4'
    },
    'potion-rush': {
      title: 'Potion Rush: Alchemy Tycoon',
      genre: 'Cozy Alchemy Shop Tycoon · Goblin Helpers',
      src: 'games/potion-rush/index.html',
      playgama: 'https://playgama.ai/play/xfyzrwkriwkkps'
    },
    'vampire-bastion': {
      title: 'Vampire Bastion: Roguelike TD',
      genre: 'Gothic 360° Roguelike Tower Defense',
      src: 'games/vampire-bastion/index.html',
      playgama: 'https://playgama.ai/play/ico36crotr2kau'
    }
  };

  let current = 'dragon-hoard';
  const frame = document.getElementById('game-frame');
  const titleEl = document.getElementById('active-game-title');
  const genreEl = document.getElementById('active-game-genre');

  function selectGame(id, scroll = false) {
    if (!GAMES[id]) return;
    current = id;
    const g = GAMES[id];
    frame.src = g.src;
    titleEl.textContent = g.title;
    genreEl.textContent = g.genre;
    const pgBtn = document.getElementById('btn-playgama-live');
    if (pgBtn && g.playgama) pgBtn.href = g.playgama;

    document.querySelectorAll('.game-card, .quick-btn').forEach((el) => {
      el.classList.toggle('active', el.dataset.game === id);
    });
    if (scroll) {
      document.getElementById('play-stage').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  document.querySelectorAll('.game-card').forEach((card) => {
    card.addEventListener('click', () => selectGame(card.dataset.game, true));
  });
  document.querySelectorAll('.quick-btn').forEach((btn) => {
    btn.addEventListener('click', () => selectGame(btn.dataset.game, false));
  });

  document.getElementById('btn-reload').addEventListener('click', () => {
    frame.src = GAMES[current].src;
  });

  document.getElementById('btn-fullscreen').addEventListener('click', () => {
    const wrap = document.getElementById('iframe-wrap');
    if (wrap.requestFullscreen) wrap.requestFullscreen();
    else if (wrap.webkitRequestFullscreen) wrap.webkitRequestFullscreen();
  });
})();
