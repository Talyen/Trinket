(() => {
  const player = document.querySelector('.premiere-player');
  const video = player?.querySelector('video');
  const guide = document.querySelector('.premiere-guide');
  const chapters = [...document.querySelectorAll('.premiere-guide [data-seek]')];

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
      if (document.readyState === 'complete') warmHero();
      else window.addEventListener('load', warmHero, { once: true });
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
