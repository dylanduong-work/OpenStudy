"use strict";

const byId = (id) => document.getElementById(id);
const audio = byId("lesson-audio");
const playToggle = byId("play-toggle");
const seek = byId("audio-seek");
const slideImage = byId("slide-image");
const prevSlide = byId("slide-prev");
const nextSlide = byId("slide-next");
const slideCues = byId("slide-cues");
const transcriptCues = byId("transcript-cues");
const question = byId("card-question");
const reveal = byId("reveal-answer");
const answer = byId("card-answer");
const replay = byId("replay-source");
const ratingArea = byId("rating-area");
const completion = byId("practice-complete");
const progressMarks = Array.from(byId("practice-progress").children);

let segments = [];
let cards = [];
let sourceById = new Map();
let activeSlide = -1;
let position = 0;
let reviews = [];
let clip = null;
let duration = Number(seek.max);
let audioUnavailable = false;

function timecode(seconds) {
  const whole = Math.floor(seconds);
  return Math.floor(whole / 60) + ":" + String(whole % 60).padStart(2, "0");
}

function updateDuration() {
  if (Number.isFinite(audio.duration) && audio.duration > 0) {
    duration = audio.duration;
  }
  seek.max = duration;
  byId("duration").textContent = timecode(Math.round(duration));
  byId("lesson-length").textContent = Math.round(duration) + " sec";
}

function syncPlaybackButtons() {
  const playing = !audio.paused && !audio.ended;
  playToggle.setAttribute("aria-label", playing ? "Pause lecture" : "Play lecture");
  byId("play-icon").setAttribute("href", playing ? "#icon-pause" : "#icon-play");
  replay.setAttribute("aria-pressed", String(Boolean(clip && playing)));
  byId("source-label").textContent = clip && playing ? "Pause source" : "Replay source";
}

function setAudioError(message) {
  const status = byId("audio-error");
  status.textContent = message;
  status.hidden = !message;
}

function startAudio() {
  setAudioError("");
  audio.play().catch((error) => {
    if (error.name !== "AbortError") {
      clip = null;
      syncPlaybackButtons();
      setAudioError("Playback could not start. Try the play button again.");
    }
  });
}

function updateSlide(index) {
  if (index === activeSlide || !segments[index]) {
    return;
  }
  if (activeSlide >= 0) {
    slideCues.children[activeSlide].removeAttribute("aria-current");
    transcriptCues.children[activeSlide].firstElementChild.removeAttribute("aria-current");
  }
  activeSlide = index;
  const segment = segments[index];
  slideImage.src = (index + 1) + ".png";
  slideImage.alt = segment.topic + ". " + segment.slideDescription;
  byId("slide-count").textContent = (index + 1) + " / " + segments.length;
  slideCues.children[index].setAttribute("aria-current", "true");
  transcriptCues.children[index].firstElementChild.setAttribute("aria-current", "true");
  prevSlide.disabled = index === 0;
  nextSlide.disabled = index === segments.length - 1;
}

function updateTime(seconds) {
  seek.value = seconds;
  const elapsed = seconds >= duration - 0.05 ? Math.round(duration) : seconds;
  const current = timecode(elapsed);
  byId("elapsed").textContent = current;
  seek.setAttribute("aria-valuetext", current + " of " + timecode(Math.round(duration)));
  byId("wave-progress").style.setProperty("--played", (seconds / duration) * 100 + "%");

  let index = segments.length - 1;
  while (index > 0 && segments[index].start > seconds) {
    index -= 1;
  }
  updateSlide(index);
}

function updateFromAudio() {
  if (clip && audio.currentTime >= clip.end) {
    const stopAt = clip.end;
    clip = null;
    audio.pause();
    // Stay on the excerpt's slide if its end is also the next slide's cue.
    audio.currentTime = Math.max(0, stopAt - 0.02);
  }
  updateTime(audio.currentTime);
}

function jumpTo(seconds) {
  if (clip) {
    audio.pause();
    clip = null;
    syncPlaybackButtons();
  }
  if (!audioUnavailable) {
    audio.currentTime = seconds;
  }
  updateTime(seconds);
}

function makeCues() {
  segments.forEach((segment, index) => {
    const time = timecode(segment.start);
    const slide = document.createElement("button");
    slide.type = "button";
    slide.className = "slide-cue";
    slide.dataset.slide = index;
    slide.textContent = index + 1;
    slide.setAttribute("aria-label", "Slide " + (index + 1) + ", " + segment.topic + ", " + time);
    slide.title = segment.topic + " (" + time + ")";
    slide.addEventListener("click", () => jumpTo(segment.start));
    slideCues.append(slide);

    const row = document.createElement("li");
    const cue = document.createElement("button");
    cue.type = "button";
    cue.className = "transcript-cue";
    cue.dataset.slide = index;
    const timestamp = document.createElement("span");
    timestamp.className = "cue-time";
    timestamp.textContent = time;
    const words = document.createElement("span");
    words.className = "cue-text";
    words.textContent = segment.text;
    cue.append(timestamp, words);
    cue.addEventListener("click", () => jumpTo(segment.start));
    row.append(cue);
    transcriptCues.append(row);
  });
}

function showQuestion(moveFocus) {
  const finished = position >= cards.length;
  const reviewedCount = reviews.length;
  byId("card-count").textContent = finished
    ? reviewedCount + " reviewed"
    : (position + 1) + " / " + cards.length;
  progressMarks.forEach((mark, index) => {
    mark.classList.toggle("reviewed", index < reviewedCount);
    mark.classList.toggle("current", index === position);
  });
  byId("active-card").hidden = finished;
  completion.hidden = !finished;

  if (finished) {
    const again = reviews.filter((rating) => rating === "again").length;
    const good = reviews.length - again;
    byId("practice-summary").textContent =
      "You reviewed all " + reviews.length + " cards and recalled " + good + " correctly.";
    byId("complete-heading").focus({ preventScroll: true });
    return;
  }

  const card = cards[position];
  const source = sourceById.get(card.source);
  question.textContent = card.front;
  byId("answer-text").textContent = card.back;
  byId("source-text").textContent = source.text;
  byId("source-time").textContent = timecode(source.start);
  byId("source-excerpt").open = false;
  answer.hidden = true;
  ratingArea.hidden = true;
  reveal.hidden = false;
  if (moveFocus) {
    question.focus({ preventScroll: true });
  }
}

playToggle.addEventListener("click", () => {
  if (!audio.paused && !audio.ended) {
    audio.pause();
    clip = null;
    syncPlaybackButtons();
    return;
  }
  clip = null;
  startAudio();
});

seek.addEventListener("input", () => jumpTo(Number(seek.value)));
prevSlide.addEventListener("click", () => jumpTo(segments[activeSlide - 1].start));
nextSlide.addEventListener("click", () => jumpTo(segments[activeSlide + 1].start));

audio.addEventListener("loadedmetadata", () => {
  updateDuration();
  updateFromAudio();
});
audio.addEventListener("timeupdate", updateFromAudio);
audio.addEventListener("seeked", updateFromAudio);
audio.addEventListener("play", syncPlaybackButtons);
audio.addEventListener("pause", syncPlaybackButtons);
audio.addEventListener("ended", () => {
  clip = null;
  syncPlaybackButtons();
});
audio.addEventListener("error", () => {
  audioUnavailable = true;
  clip = null;
  playToggle.disabled = true;
  seek.disabled = true;
  replay.disabled = true;
  syncPlaybackButtons();
  setAudioError("The recording could not load. You can still read the transcript and use the slides and flashcards.");
});

reveal.addEventListener("click", () => {
  answer.hidden = false;
  reveal.hidden = true;
  ratingArea.hidden = false;
  answer.focus({ preventScroll: true });
});

replay.addEventListener("click", () => {
  if (clip && !audio.paused) {
    audio.pause();
    clip = null;
    syncPlaybackButtons();
    return;
  }

  const source = sourceById.get(cards[position].source);
  clip = source;
  audio.currentTime = source.start;
  updateTime(source.start);
  startAudio();
});

ratingArea.addEventListener("click", (event) => {
  const button = event.target.closest("[data-rating]");
  if (!button) {
    return;
  }
  if (clip) {
    audio.pause();
    clip = null;
    syncPlaybackButtons();
  }
  reviews.push(button.dataset.rating);
  position += 1;
  showQuestion(true);
});

byId("restart-practice").addEventListener("click", () => {
  reviews = [];
  position = 0;
  showQuestion(true);
});

document.querySelector('.lesson-jump a[href="#transcript"]').addEventListener("click", () => {
  byId("transcript").open = true;
});

async function loadLesson() {
  try {
    const response = await fetch("lecture.json");
    if (!response.ok) {
      throw new Error("The lecture file is unavailable.");
    }
    const lesson = await response.json();
    const slideDescriptions = [
      "Explain an idea in your own words to connect it to what you already know.",
      "Memories continue to stabilize after learning. Sleep can support the process.",
      "Close your notes, recall the idea, then check what you missed.",
      "Spread practice across tomorrow and a few days later.",
      "Explain one idea out loud, then set a reminder to recall it tomorrow.",
    ];
    segments = lesson.segments.map((segment, index) => ({
      ...segment,
      topic: segment.id[0].toUpperCase() + segment.id.slice(1),
      slideDescription: slideDescriptions[index],
    }));
    cards = lesson.cards;
    sourceById = new Map(segments.map((segment) => [segment.id, segment]));
    makeCues();
    updateDuration();
    updateFromAudio();
    showQuestion(false);
    reveal.disabled = false;
    playToggle.disabled = audioUnavailable;
    seek.disabled = audioUnavailable;
  } catch {
    const status = byId("load-status");
    status.textContent = "The sample lecture could not load. Reload this page to try again.";
    status.hidden = false;
  }
}

loadLesson();
