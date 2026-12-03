// Keep the trailer and individual songs from playing over one another.
document.addEventListener("play", (event) => {
  if (!(event.target instanceof HTMLMediaElement)) return;
  for (const player of document.querySelectorAll("audio, video")) {
    if (player !== event.target && !player.paused) player.pause();
  }
}, true);

// Progressively enhance boss <audio> cards with a custom play/scrub player.
(() => {
  const formatTime = (seconds) => {
    const safe = Number.isFinite(seconds) && seconds > 0 ? Math.floor(seconds) : 0;
    const mins = Math.floor(safe / 60);
    const secs = String(safe % 60).padStart(2, "0");
    return `${mins}:${secs}`;
  };

  const PLAY_ICON =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.14v13.72a1 1 0 0 0 1.53.85l10.8-6.86a1 1 0 0 0 0-1.7L9.53 4.29A1 1 0 0 0 8 5.14z"/></svg>';
  const PAUSE_ICON =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>';

  const syncSlider = (slider) => {
    slider.style.setProperty("--attr-min", slider.min || "0");
    slider.style.setProperty("--attr-max", slider.max || "100");
    slider.style.setProperty("--control-value", slider.value || "0");
  };

  for (const card of document.querySelectorAll(".boss-songs li")) {
    const audio = card.querySelector("audio");
    if (!audio) continue;

    const bossName = card.querySelector(".song-title h3")?.textContent?.trim() || "Boss theme";
    const songName = card.querySelector(".song-title em")?.textContent?.trim() || "";
    const label = songName ? `${songName} (${bossName})` : bossName;
    const fallbackSeconds = Number(audio.dataset.seconds) || 0;
    const fallbackDuration = audio.dataset.duration || formatTime(fallbackSeconds);

    audio.classList.add("boss-native-audio");
    audio.tabIndex = -1;

    const controls = document.createElement("div");
    controls.className = "boss-player";

    const playBtn = document.createElement("button");
    playBtn.type = "button";
    playBtn.className = "boss-play-btn";
    playBtn.setAttribute("aria-label", `Play ${label}`);
    playBtn.setAttribute("aria-pressed", "false");
    playBtn.innerHTML = PLAY_ICON;

    const trackWrap = document.createElement("div");
    trackWrap.className = "boss-track";

    const slider = document.createElement("input");
    slider.type = "range";
    slider.className = "boss-seek";
    slider.min = "0";
    slider.max = String(fallbackSeconds || 100);
    slider.step = "1";
    slider.value = "0";
    slider.setAttribute("aria-label", `Seek ${label}`);
    slider.setAttribute("aria-valuetext", `0:00 of ${fallbackDuration}`);
    syncSlider(slider);

    const timeRow = document.createElement("div");
    timeRow.className = "boss-time";
    timeRow.setAttribute("aria-hidden", "true");
    const elapsedEl = document.createElement("span");
    elapsedEl.textContent = "0:00";
    const totalEl = document.createElement("span");
    totalEl.textContent = fallbackDuration;
    timeRow.append(elapsedEl, totalEl);

    trackWrap.append(slider, timeRow);
    controls.append(playBtn, trackWrap);
    audio.insertAdjacentElement("afterend", controls);

    let seeking = false;

    const getDuration = () =>
      Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : fallbackSeconds;

    const syncUI = () => {
      const total = getDuration();
      const totalText = total > 0 ? formatTime(total) : fallbackDuration;
      const current = Number.isFinite(audio.currentTime) ? audio.currentTime : 0;
      const currentText = formatTime(current);
      if (total > 0) slider.max = String(Math.ceil(total));
      if (!seeking) slider.value = String(Math.floor(current));
      elapsedEl.textContent = currentText;
      totalEl.textContent = totalText;
      slider.setAttribute("aria-valuetext", `${currentText} of ${totalText}`);
      syncSlider(slider);
    };

    const setPlayingState = (playing) => {
      card.classList.toggle("is-playing", playing);
      playBtn.setAttribute("aria-pressed", String(playing));
      playBtn.setAttribute("aria-label", `${playing ? "Pause" : "Play"} ${label}`);
      playBtn.innerHTML = playing ? PAUSE_ICON : PLAY_ICON;
    };

    playBtn.addEventListener("click", () => {
      if (audio.paused) {
        audio.play().catch(() => {});
      } else {
        audio.pause();
      }
    });

    slider.addEventListener("pointerdown", () => { seeking = true; });
    slider.addEventListener("pointerup", () => { seeking = false; });
    slider.addEventListener("pointercancel", () => { seeking = false; });
    slider.addEventListener("input", () => {
      const targetTime = Number(slider.value);
      elapsedEl.textContent = formatTime(targetTime);
      syncSlider(slider);
      if (Number.isFinite(audio.duration) && audio.duration > 0) {
        audio.currentTime = targetTime;
      } else {
        audio.addEventListener(
          "loadedmetadata",
          () => {
            audio.currentTime = targetTime;
          },
          { once: true }
        );
        audio.load();
      }
    });

    audio.addEventListener("loadedmetadata", syncUI);
    audio.addEventListener("timeupdate", syncUI);
    audio.addEventListener("play", () => setPlayingState(true));
    audio.addEventListener("pause", () => setPlayingState(false));
    audio.addEventListener("ended", () => {
      setPlayingState(false);
      syncUI();
    });
  }
})();
