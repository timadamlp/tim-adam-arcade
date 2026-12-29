(function () {
  const GAMES = {
    'dragon-hoard': {
      title: 'Dragon Hoard Clicker',
      genre: 'Idle Clicker · Boss Rush',
      src: 'games/dragon-hoard/index.html'
    },
    'neon-slayer': {
      title: 'Neon Slayer: 3-Min Survivor',
      genre: 'Action Survivor · 3 Heroes',
      src: 'games/neon-slayer/index.html'
    },
    'night-shift-1999': {
      title: 'Night Shift 1999: Anomaly Protocol',
      genre: 'Retro CRT Anomaly Thriller',
      src: 'games/night-shift-1999/index.html'
    },
    'rune-deck': {
      title: 'Rune Deck: Dungeon Roguelike',
      genre: 'Tactical Deckbuilder · 10 Floors',
      src: 'games/rune-deck/index.html'
    },
    'truth-protocol': {
      title: 'Truth Protocol: Detective Interrogation',
      genre: 'Noir Detective · Live Polygraph',
      src: 'games/truth-protocol/index.html'
    },
    'office-slacker': {
      title: 'Office Slacker: Boss Alert!',
      genre: 'Viral Office Meme · Reflex',
      src: 'games/office-slacker/index.html'
    },
    'forge-merge': {
      title: 'Forge & Merge: Cyber Defense',
      genre: 'Cyber Merge Tower Defense · T6 Orbitals',
      src: 'games/forge-merge/index.html'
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
