(() => {
  const player = document.querySelector('.premiere-player');
  const video = player?.querySelector('video');
  const mediaBox = player?.querySelector('.phone-media');
  const guide = document.querySelector('.premiere-guide');
  const chapters = [...document.querySelectorAll('.premiere-guide [data-seek]')];
  let playCover = null;

  const revealVideoControls = () => {
    if (!video) return;
    video.controls = true;
    if (playCover) playCover.hidden = true;
  };

  if (video && mediaBox) {
    video.controls = false;
    playCover = document.createElement('button');
    playCover.type = 'button';
    playCover.className = 'video-play-cover';
    playCover.setAttribute('aria-label', 'Play Trinket! narrated feature trailer (1 minute 33 seconds)');
    playCover.innerHTML =
      '<span class="video-play-badge" aria-hidden="true">' +
      '<svg viewBox="0 0 24 24"><path d="M8 5.14v13.72a1 1 0 0 0 1.53.85l10.8-6.86a1 1 0 0 0 0-1.7L9.53 4.29A1 1 0 0 0 8 5.14z"/></svg>' +
      '</span><span class="video-play-duration" aria-hidden="true">1:33</span>';
    mediaBox.appendChild(playCover);
    playCover.addEventListener('click', () => {
      revealVideoControls();
      video.play().catch(() => video.focus());
      video.focus({ preventScroll: true });
    });
    video.addEventListener('play', revealVideoControls, { once: true });
  }

  if (!navigator.connection?.saveData) {
    const warmVideo = clip => {
      if (clip && clip.preload !== 'auto') clip.preload = 'auto';
    };
    if (video) {
      const warmHero = () => warmVideo(video);
      player.addEventListener('pointerenter', warmHero, { once: true });
      player.addEventListener('focusin', warmHero, { once: true });
      guide?.addEventListener('pointerenter', warmHero, { once: true });
      guide?.addEventListener('focusin', warmHero, { once: true });
    }
    for (const clip of document.querySelectorAll('.footage-files .phone-player video')) {
      const container = clip.closest('.phone-player') ?? clip;
      const warmClip = () => warmVideo(clip);
      container.addEventListener('pointerenter', warmClip, { once: true });
      container.addEventListener('focusin', warmClip, { once: true });
    }
  }

  if (video && chapters.length) {
    for (const chapter of chapters) {
      chapter.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        revealVideoControls();
        video.currentTime = Number(chapter.dataset.seek);
        video.play().catch(() => video.focus());
        video.focus({ preventScroll: true });
        player.scrollIntoView({ block: 'nearest' });
      });
    }

    const markChapter = () => {
      const active = chapters.findLast(chapter => Number(chapter.dataset.seek) <= video.currentTime);
      for (const chapter of chapters) {
        if (chapter === active) chapter.setAttribute('aria-current', 'time');
        else chapter.removeAttribute('aria-current');
      }
    };
    video.addEventListener('seeked', markChapter);
    video.addEventListener('timeupdate', markChapter);
  }
})();
