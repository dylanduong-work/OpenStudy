'use strict';

const byId = (id) => document.getElementById(id);
const iconPaths = {
  plus: '<path d="M12 5v14M5 12h14"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  layout: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  shield: '<path d="M12 22s7-3 7-10V5l-7-3-7 3v7c0 7 7 10 7 10Z"/><path d="m9 12 2 2 4-4"/>',
  'chevron-right': '<path d="m9 18 6-6-6-6"/>',
  'chevron-left': '<path d="m15 18-6-6 6-6"/>',
  'chevron-down': '<path d="m6 9 6 6 6-6"/>',
  download: '<path d="M12 3v12m-4-4 4 4 4-4M5 16v4h14v-4"/>',
  file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Zm0 0v6h6M8 13h8m-8 4h5"/>',
  cards: '<rect x="5" y="6" width="15" height="13" rx="2"/><path d="M16 3H5a3 3 0 0 0-3 3v10m7-6h7m-7 4h5"/>',
  trash: '<path d="M4 7h16m-14 0 1 13h10l1-13M9 7V4h6v3m-5 4v5m4-5v5"/>',
  headphones: '<path d="M3 13v-2a9 9 0 0 1 18 0v2m-18 0v4a2 2 0 0 0 2 2h2v-7H5a2 2 0 0 0-2 2Zm18 0v4a2 2 0 0 1-2 2h-2v-7h2a2 2 0 0 1 2 2Z"/>',
  play: '<path fill="currentColor" stroke="none" d="M8 4.8a1 1 0 0 1 1.5-.86l11 7.2a1 1 0 0 1 0 1.72l-11 7.2A1 1 0 0 1 8 19.2Z"/>',
  pause: '<path d="M9 5v14m6-14v14" stroke-width="3"/>',
  notes: '<path d="M8 4h11v16H5V7m2-3H5v3h3V4Zm1 6h7m-7 4h7m-7 3h4"/>',
  upload: '<path d="M12 16V4m-4 4 4-4 4 4M5 16v4h14v-4"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>',
  waveform: '<path d="M3 11v2m4-5v8m5-12v16m5-11v6m4-4v2"/>',
  video: '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3"/>',
  edit: '<path d="m14 6 4 4M5 19l4-.5L20 7a1.4 1.4 0 0 0 0-2l-1-1a1.4 1.4 0 0 0-2 0L5.5 15ZM12 20h8"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  link: '<path d="m10 13 4-4m-6 7-2 2a3.5 3.5 0 0 1-5-5l5-5a3.5 3.5 0 0 1 5 0m2 8a3.5 3.5 0 0 0 5 0l5-5a3.5 3.5 0 0 0-5-5l-2 2" transform="translate(2 1) scale(.83)"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5m0 4h.01"/>',
  external: '<path d="M14 4h6v6m0-6-9 9m6 0v7H4V7h7"/>',
  spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Zm6 12 1 2.5 2.5 1L19 19.5 18 22l-1-2.5-2.5-1 2.5-1L18 15Z"/>',
  moon: '<path d="M20.8 14.1A8.8 8.8 0 0 1 9.9 3.2a8.9 8.9 0 1 0 10.9 10.9Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2m10-10h-2M4 12H2m17.1-7.1-1.4 1.4M6.3 17.7l-1.4 1.4m14.2 0-1.4-1.4M6.3 6.3 4.9 4.9"/>',
};
const kindInfo = {
  audio: ['Audio lecture', 'waveform'],
  video: ['Video lecture', 'video'],
  pdf: ['PDF document', 'file'],
  text: ['Text lecture', 'notes'],
};

function el(tag, className, content) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (content !== undefined) element.textContent = content;
  return element;
}

function icon(name, size = 17) {
  const element = el('span', 'inline-icon');
  element.setAttribute('aria-hidden', 'true');
  element.innerHTML = `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" focusable="false">${iconPaths[name] || ''}</svg>`;
  return element;
}

function button(label, className, action, iconName) {
  const control = el('button', className);
  control.type = 'button';
  control.dataset.action = action;
  if (iconName) control.append(icon(iconName));
  if (label) control.append(document.createTextNode(label));
  return control;
}

function iconButton(label, action, iconName, className = '') {
  const control = button('', `icon-button ${className}`.trim(), action, iconName);
  control.setAttribute('aria-label', label);
  control.title = label;
  return control;
}

const state = {
  list: [], lecture: null, selected: null, cardIndex: 0, flipped: false,
  selectionVersion: 0, listVersion: 0, poll: null, toast: null, mutation: null,
  importMethod: 'file', importFile: null, deleting: null, editing: null,
  media: null, mediaId: null, waveformJob: null, pendingSeek: null,
  slideId: null, activeSlide: null, chosenSlide: null, slidesTarget: null, slideTimeTarget: null,
  slideRevisions: new Map(),
  questions: new Map(), questionsTarget: null,
  speechAvailable: null,
};
const library = byId('lecture-list');
const sidebar = byId('sidebar');
const workspace = byId('workspace');
const workspaceState = byId('workspace-state');
const exportMenu = byId('export-menu');
const mediaPlayer = byId('media-player');
const seek = byId('seek');
const playToggle = byId('play-toggle');
const waveMarkers = byId('wave-markers');
const sectionNav = byId('section-nav');
const sectionLinks = Array.from(sectionNav.querySelectorAll('a'));
const mobileLayout = matchMedia('(max-width: 850px)');
const stackedStudyLayout = matchMedia('(max-width: 625px)');
const systemTheme = matchMedia('(prefers-color-scheme: dark)');
const themeStorageKey = 'openstudy-theme';
let themePreference;
try { themePreference = localStorage.getItem(themeStorageKey); } catch {}
const practiceDialog = byId('practice-dialog');
const practiceChannel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('openstudy-practice') : null;
const practice = {
  queue: null, version: 0, timer: null, revealed: false, busy: false, refreshPending: false,
  rated: 0, ratedDue: null, ratedDueInvalidated: false, evidenceRequest: null,
};

document.querySelectorAll('[data-icon]').forEach((slot) => slot.append(icon(slot.dataset.icon)));

function updateTheme() {
  const root = document.documentElement;
  const theme = ['light', 'dark'].includes(themePreference)
    ? themePreference : systemTheme.matches ? 'dark' : 'light';
  root.dataset.theme = theme;
  const control = byId('theme-toggle');
  const nextTheme = theme === 'dark' ? 'light' : 'dark';
  const label = `Switch to ${nextTheme} theme`;
  control.setAttribute('aria-label', label);
  control.title = label;
  control.querySelector('.theme-icon').replaceChildren(icon(nextTheme === 'light' ? 'sun' : 'moon'));
  const canvas = getComputedStyle(root).getPropertyValue('--canvas').trim();
  if (canvas) document.querySelector('meta[name="theme-color"]').content = canvas;
}

function toggleTheme() {
  themePreference = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem(themeStorageKey, themePreference); } catch {}
  updateTheme();
}

systemTheme.addEventListener('change', updateTheme);
window.addEventListener('storage', (event) => {
  if (event.key !== themeStorageKey && event.key !== null) return;
  themePreference = event.newValue;
  updateTheme();
});
updateTheme();

function selectSection(link) {
  const current = sectionNav.querySelector('[aria-current]');
  if (current === link) return;
  current?.removeAttribute('aria-current');
  link.setAttribute('aria-current', 'location');
}

let preferredSection;
function updateSectionNav() {
  if (sectionNav.hidden) return;
  const navBottom = sectionNav.getBoundingClientRect().bottom;
  const threshold = navBottom + 24;
  const visibleLinks = sectionLinks.filter((link) => !link.hidden);
  const atBottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
  let active = visibleLinks[0];
  let activeTop = -Infinity;
  for (const link of visibleLinks) {
    const { top, bottom } = byId(link.hash.slice(1)).getBoundingClientRect();
    if (atBottom) {
      if (top >= window.innerHeight || bottom <= navBottom) continue;
      if (link === preferredSection && top >= navBottom - 2) {
        selectSection(link);
        return;
      }
    } else if (top > threshold) {
      continue;
    }
    const sameRow = Math.abs(top - activeTop) < 4;
    if (sameRow ? link === preferredSection : top > activeTop) {
      active = link;
      activeTop = top;
    }
  }
  selectSection(active);
}

function navigateSection(id, focusTarget = byId(id)) {
  const link = sectionLinks.find((entry) => entry.hash === `#${id}`);
  preferredSection = link;
  selectSection(link);
  focusTarget.focus({ preventScroll: true });
  byId(id).scrollIntoView({ block: 'start' });
}

for (const link of sectionLinks) {
  link.addEventListener('click', (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    navigateSection(link.hash.slice(1));
  });
}
let sectionFrame;
function queueSectionUpdate() {
  if (sectionNav.hidden || sectionFrame) return;
  sectionFrame = requestAnimationFrame(() => {
    sectionFrame = null;
    updateSectionNav();
  });
}
window.addEventListener('scroll', queueSectionUpdate, { passive: true });
window.addEventListener('resize', queueSectionUpdate);

function lectureURL(id) {
  return `/api/lectures/${encodeURIComponent(id)}`;
}

async function api(url, settings = {}) {
  const { method = 'GET', body, signal, headers: extraHeaders } = settings;
  const headers = new Headers(extraHeaders);
  headers.set('Accept', 'application/json');
  let payload = body;
  if (method !== 'GET') headers.set('X-OpenStudy', '1');
  if (body && !(body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
    payload = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, { method, headers, body: payload, signal });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Could not reach OpenStudy. Check that the local server is running.');
  }
  const result = await response.json().catch(() => null);
  if (!response.ok || result === null) {
    const error = new Error(result?.error || 'OpenStudy could not finish this request.');
    error.status = response.status;
    throw error;
  }
  return result;
}

function formatTime(seconds) {
  const value = Math.max(0, Math.floor(seconds || 0));
  const minutes = Math.floor(value / 60);
  const remainder = String(value % 60).padStart(2, '0');
  if (minutes < 60) return `${minutes}:${remainder}`;
  return `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}:${remainder}`;
}

function countLabel(count, singular, plural = `${singular}s`) {
  return `${count} ${count === 1 ? singular : plural}`;
}

function setError(id, message = '') {
  const error = byId(id);
  error.textContent = message;
  error.hidden = !message;
}

function announce(message) {
  const toast = byId('toast');
  clearTimeout(state.toast);
  toast.textContent = message;
  toast.hidden = false;
  state.toast = setTimeout(() => { toast.hidden = true; }, 5500);
}

function renderLibrary() {
  const focused = library.contains(document.activeElement) ? document.activeElement.dataset.id : null;
  byId('library-count').textContent = state.list.length;
  const entries = state.list.map((lecture) => {
    const [kind, symbol] = kindInfo[lecture.kind] || kindInfo.text;
    const entry = button('', 'lecture-link', 'lecture');
    entry.dataset.id = lecture.id;
    entry.title = lecture.title;
    if (lecture.id === state.selected) entry.setAttribute('aria-current', 'true');
    const mark = el('span', 'lecture-link-mark');
    mark.append(icon(symbol));
    const label = el('span', 'lecture-link-text');
    const status = lecture.status === 'processing' ? 'Processing…' : lecture.status === 'error' ? 'Import failed' : kind;
    label.append(el('strong', '', lecture.title), el('small', '', status));
    entry.append(mark, label);
    return entry;
  });
  library.replaceChildren(...entries);
  if (!entries.length) library.append(el('p', 'library-empty', 'Your lectures will appear here.'));
  entries.find((entry) => entry.dataset.id === focused)?.focus();
}

function updateSummary(summary) {
  const index = state.list.findIndex((entry) => entry.id === summary.id);
  if (index < 0) state.list.unshift(summary);
  else state.list[index] = summary;
}

function showWorkspaceState(title, message, options = {}) {
  workspaceState.replaceChildren();
  workspaceState.hidden = false;
  if (options.busy) workspaceState.append(el('span', 'spinner'));
  else if (options.icon) workspaceState.append(icon(options.icon, 27));
  if (title) workspaceState.append(el('h2', '', title));
  if (message) workspaceState.append(el('p', '', message));
  if (options.action) workspaceState.append(button(options.label, 'button primary', options.action, options.icon === 'notes' ? 'plus' : undefined));
  byId('main').setAttribute('aria-busy', String(Boolean(options.busy)));
}

function showEmpty() {
  workspace.hidden = true;
  byId('top-actions').hidden = true;
  byId('breadcrumb-title').textContent = 'OpenStudy';
  document.title = 'OpenStudy';
  showWorkspaceState('Your study library is empty', 'Upload a recording or document, or paste lecture text to get started.', { icon: 'notes', action: 'import', label: 'New lecture' });
}

function showHeader(lecture) {
  const [kind, symbol] = kindInfo[lecture.kind] || kindInfo.text;
  workspace.hidden = false;
  byId('top-actions').hidden = false;
  byId('lecture-title').textContent = lecture.title;
  byId('breadcrumb-title').textContent = lecture.title;
  byId('lecture-kind').textContent = kind;
  byId('lecture-kind-icon').replaceChildren(icon(symbol, 15));
  document.title = `${lecture.title} · OpenStudy`;
  const ready = lecture.status === 'ready';
  const time = document.querySelector('.recording-duration');
  time.hidden = true;
  time.replaceChildren();
  const notesCount = byId('lecture-notes-count');
  const cardsCount = byId('lecture-cards-count');
  notesCount.hidden = cardsCount.hidden = !ready;
  notesCount.textContent = ready ? countLabel(lecture.notes.length, 'note') : '';
  cardsCount.textContent = ready ? countLabel(lecture.cards.length, 'flashcard') : '';
  renderExports();
}

function renderExports() {
  const notes = byId('export-notes');
  const cards = byId('export-cards');
  const lecture = state.lecture;
  const ready = lecture?.status === 'ready';
  exportMenu.hidden = !ready;
  if (!ready) {
    exportMenu.open = false;
    return;
  }
  notes.href = `${lectureURL(lecture.id)}/export.md`;
  const hasVerified = lecture.cards.some((card) => card.verified);
  cards.setAttribute('aria-disabled', String(!hasVerified));
  if (hasVerified) cards.href = `${lectureURL(lecture.id)}/export.apkg`;
  else cards.removeAttribute('href');
  byId('export-empty').hidden = hasVerified;
}

function sourceDuration(lecture) {
  return (lecture?.segments || []).reduce((largest, segment) => Math.max(largest, segment.end || segment.start || 0), 0);
}

function findSource(id) {
  return state.lecture?.segments.find((segment) => segment.id === id);
}

function sourceButton(segment) {
  const timed = Number.isFinite(segment.start);
  const page = Number.isInteger(segment.page);
  const label = timed ? formatTime(segment.start) : page ? `Page ${segment.page}` : 'View source';
  const chip = button(label, 'source-chip', 'evidence', timed && state.media ? 'play' : page ? 'file' : 'link');
  chip.dataset.source = segment.id;
  if (timed) chip.setAttribute('aria-label', `${state.media ? 'Play recording at' : 'View transcript at'} ${label}`);
  return chip;
}

function renderNotes() {
  const { notes } = state.lecture;
  byId('notes-count').textContent = countLabel(notes.length, 'note');
  const entries = notes.map((note) => {
    const article = el('article', 'note');
    const header = el('div', 'note-head');
    header.append(el('h3', '', note.title));
    const segment = findSource(note.source);
    if (segment) header.append(sourceButton(segment));
    article.append(header, el('p', '', note.text));
    return article;
  });
  byId('notes-list').replaceChildren(...entries);
  if (!entries.length) byId('notes-list').append(el('p', 'panel-empty', 'No notes were generated from this source.'));
}

function currentCard() {
  return state.lecture?.cards[state.cardIndex];
}

function renderCard(focusAction) {
  const { cards } = state.lecture;
  const count = cards.filter((card) => card.verified).length;
  byId('verified-count').textContent = `${count}/${cards.length} source-checked`;
  const progress = byId('review-progress');
  progress.hidden = cards.length === 0;
  progress.max = cards.length || 1;
  progress.value = count;
  progress.setAttribute('aria-valuetext', `${count} of ${cards.length} source-checked`);
  renderPracticeCheck();
  const panel = byId('card-panel');
  const card = currentCard();
  if (!card) {
    panel.replaceChildren(el('p', 'panel-empty', 'No flashcards were generated from this source.'));
    return;
  }
  const face = el('div', 'card-face');
  const top = el('div', 'card-top');
  top.append(el('span', 'card-side', state.flipped ? 'ANSWER' : 'QUESTION'));
  if (card.origin === 'local-llm') top.append(el('span', 'card-origin', 'Deep question'));
  if (card.verified) {
    const mark = el('span', 'verified-mark');
    mark.append(icon('check', 14), 'Source-checked');
    top.append(mark);
  }
  const edit = iconButton('Edit flashcard', 'edit', 'edit', 'card-edit');
  edit.disabled = state.mutation !== null;
  top.append(edit);
  const question = el('p', state.flipped ? 'card-question card-question-revealed' : 'card-question', card.front);
  const content = el('div', 'card-content');
  content.setAttribute('aria-live', 'polite');
  if (state.flipped) content.tabIndex = -1;
  content.append(question);
  if (state.flipped) content.append(el('p', 'card-answer', card.back));
  face.append(top, content);
  const elements = [face];
  const segment = findSource(card.source);
  if (segment) {
    const evidence = el('div', 'card-evidence');
    const row = el('div', 'card-evidence-top');
    const label = el('span', 'evidence-label');
    label.append(icon('link', 14), 'SOURCE');
    row.append(label, sourceButton(segment));
    if (state.media) row.append(iconButton('Read this source excerpt', 'read-source', 'file', 'card-edit'));
    evidence.append(row);
    if (state.flipped) {
      if (card.quote) evidence.append(el('blockquote', 'evidence-quote', card.quote));
      else evidence.append(el('p', 'evidence-excerpt', segment.text));
    }
    evidence.querySelector('[data-action="read-source"]')?.setAttribute('data-source', segment.id);
    elements.push(evidence);
  }
  const controls = el('div', 'card-controls');
  const flip = button(state.flipped ? 'Hide answer' : 'Show answer', `button ${state.flipped ? 'secondary' : 'primary'} flip-button`, 'flip');
  flip.setAttribute('aria-pressed', String(state.flipped));
  controls.append(flip);
  let verify;
  if (state.flipped || card.verified) {
    const review = el('div', 'card-review');
    verify = button(card.verified ? 'Undo source check' : 'Answer matches source', 'button secondary verify-button', 'verify', 'check');
    verify.setAttribute('aria-pressed', String(card.verified));
    verify.disabled = state.mutation !== null;
    review.append(verify);
    if (state.flipped) {
      const hint = el('p', 'card-review-hint', 'Source-checked cards enter Study due and can be exported to Anki.');
      hint.id = 'card-review-hint';
      verify.setAttribute('aria-describedby', hint.id);
      review.append(hint);
    }
    elements.push(review);
  }
  const navigation = el('div', 'card-nav');
  const previous = iconButton('Previous flashcard', 'previous', 'chevron-left');
  previous.disabled = state.cardIndex === 0;
  const next = iconButton('Next flashcard', 'next', 'chevron-right');
  next.disabled = state.cardIndex === cards.length - 1;
  const position = el('span', 'card-position', `${state.cardIndex + 1} / ${cards.length}`);
  navigation.append(previous, position, next);
  controls.append(navigation);
  elements.push(controls);
  panel.replaceChildren(...elements);
  if (focusAction === 'flip' && state.flipped) {
    content.focus({ preventScroll: true });
    const bounds = content.getBoundingClientRect();
    const visibleTop = sectionNav.hidden ? 0 : sectionNav.getBoundingClientRect().bottom;
    if (bounds.top < visibleTop || bounds.bottom > window.innerHeight) {
      content.scrollIntoView({ block: 'start' });
    } else if (stackedStudyLayout.matches) {
      const needed = verify.getBoundingClientRect().bottom + 8 - window.innerHeight;
      if (needed > 0 && bounds.top - needed >= visibleTop + 8) {
        window.scrollBy({ top: needed });
      }
    }
  } else if (focusAction) {
    const target = panel.querySelector(`[data-action="${focusAction}"]:not(:disabled)`) || flip;
    target.focus();
  }
}

function showLecture() {
  const lecture = state.lecture;
  showHeader(lecture);
  const ready = lecture.status === 'ready';
  byId('study-grid').hidden = !ready;
  configureMedia(ready ? lecture : null);
  renderSlides();
  if (!ready) {
    if (lecture.status === 'error') showWorkspaceState('Could not process this lecture', lecture.error || 'The source could not be read.', { icon: 'alert', action: 'import', label: 'Import another lecture' });
    else showWorkspaceState('Preparing your study materials', 'OpenStudy is reading the source and building notes and flashcards.', { busy: true });
    return;
  }
  workspaceState.hidden = true;
  byId('main').setAttribute('aria-busy', 'false');
  renderNotes();
  renderCard();
  renderQuestionProgress();
  updatePlayer();
}

function reflectSelection(id) {
  const url = new URL(location.href);
  if (id) url.searchParams.set('lecture', id);
  else url.searchParams.delete('lecture');
  history.replaceState(null, '', url);
}

async function openLecture(id) {
  clearTimeout(state.poll);
  const version = ++state.selectionVersion;
  state.selected = id;
  state.lecture = null;
  renderPracticeCheck();
  state.cardIndex = 0;
  state.flipped = false;
  preferredSection = null;
  exportMenu.open = false;
  reflectSelection(id);
  renderLibrary();
  configureMedia(null);
  renderSlides();
  if (!id) {
    showEmpty();
    schedulePoll();
    return;
  }
  workspace.hidden = true;
  byId('top-actions').hidden = true;
  byId('breadcrumb-title').textContent = state.list.find((entry) => entry.id === id)?.title || 'OpenStudy';
  showWorkspaceState('', 'Opening lecture…', { busy: true });
  try {
    const lecture = await api(lectureURL(id));
    if (version !== state.selectionVersion) return;
    state.lecture = lecture;
    updateSummary(lecture);
    renderLibrary();
    showLecture();
  } catch (error) {
    if (version !== state.selectionVersion) return;
    showWorkspaceState('Could not open this lecture', error.message, { icon: 'alert', action: 'retry', label: 'Try again' });
  } finally {
    schedulePoll();
  }
}

async function refreshLibrary() {
  const version = ++state.listVersion;
  const list = await api('/api/lectures');
  if (version !== state.listVersion) return false;
  state.list = list;
  renderLibrary();
  return true;
}

function schedulePoll() {
  clearTimeout(state.poll);
  if (!state.list.some((lecture) => lecture.status === 'processing')) return;
  state.poll = setTimeout(async () => {
    try {
      if (!await refreshLibrary()) return;
      const summary = state.list.find((lecture) => lecture.id === state.selected);
      if (state.lecture?.status === 'processing' && summary?.status !== 'processing') {
        await openLecture(summary?.id ?? state.list[0]?.id ?? null);
      }
    } catch (error) {
      announce(error.message);
    } finally {
      schedulePoll();
    }
  }, 1800);
}

async function initialize() {
  refreshPractice();
  try {
    if (!await refreshLibrary()) return;
    const preferred = new URL(location.href).searchParams.get('lecture');
    const selected = state.list.find((lecture) => lecture.id === preferred) || state.list.find((lecture) => lecture.id === 'demo') || state.list[0];
    await openLecture(selected?.id ?? null);
  } catch (error) {
    showWorkspaceState('Could not open your library', error.message, { icon: 'alert', action: 'retry', label: 'Try again' });
  }
}

function mediaLength() {
  const duration = state.media?.duration;
  if (Number.isFinite(duration) && duration > 0) return duration;
  return sourceDuration(state.lecture);
}

function renderWaveform(peaks) {
  const count = 138;
  const bars = peaks || Array.from({ length: count }, () => 0.075);
  const path = bars.map((value, index) => {
    const x = 2 + index * 5;
    const height = Math.max(4, value * 47);
    return `M${x},${(26 - height / 2).toFixed(1)}v${height.toFixed(1)}`;
  }).join('');
  const width = bars.length * 5;
  byId('waveform').innerHTML = `<svg viewBox="0 0 ${width} 52" preserveAspectRatio="none" focusable="false"><defs><clipPath id="played"><rect id="played-width" width="0" height="52"/></clipPath></defs><path class="wave-unplayed" d="${path}" fill="none" stroke="#806c60" stroke-width="2.45" stroke-linecap="round"/><path class="wave-played" d="${path}" fill="none" stroke="#ee987d" stroke-width="2.45" stroke-linecap="round" clip-path="url(#played)"/><line id="playhead" y1="3" y2="49" stroke="#f3ad94" stroke-width="1.4"/></svg>`;
  byId('waveform').dataset.width = width;
  updatePlayer();
}

async function loadWaveform(url, id) {
  const AudioDecoder = window.AudioContext || window.webkitAudioContext;
  if (!AudioDecoder) return;
  const job = new AbortController();
  state.waveformJob = job;
  let decoder;
  try {
    const head = await fetch(url, { method: 'HEAD', signal: job.signal });
    const bytes = Number(head.headers.get('Content-Length') || 0);
    if (!head.ok || bytes <= 0 || bytes > 14_000_000) return;
    const response = await fetch(url, { signal: job.signal });
    if (!response.ok) return;
    const file = await response.arrayBuffer();
    decoder = new AudioDecoder();
    const recording = await decoder.decodeAudioData(file);
    if (job.signal.aborted || state.mediaId !== id) return;
    const samples = recording.getChannelData(0);
    const count = 138;
    const peaks = Array.from({ length: count }, (_, index) => {
      const from = Math.floor(index * samples.length / count);
      const to = Math.floor((index + 1) * samples.length / count);
      const skip = Math.max(1, Math.floor((to - from) / 256));
      let magnitude = 0;
      for (let position = from; position < to; position += skip) {
        magnitude = Math.max(magnitude, Math.abs(samples[position]));
      }
      return magnitude;
    });
    const max = Math.max(...peaks, 0.12);
    renderWaveform(peaks.map((value) => Math.pow(value / max, 0.72)));
  } catch {
    // The seek control can operate even when the browser cannot decode waveform data.
  } finally {
    if (decoder) await decoder.close().catch(() => {});
    if (state.waveformJob === job) state.waveformJob = null;
  }
}

function configureMedia(lecture) {
  const show = lecture && ['audio', 'video'].includes(lecture.kind);
  const id = show ? lecture.id : null;
  if (id === state.mediaId) return;
  state.waveformJob?.abort();
  if (state.media) {
    state.media.pause();
    state.media.removeAttribute('src');
    state.media.load();
  }
  state.media = null;
  state.mediaId = id;
  state.pendingSeek = null;
  mediaPlayer.hidden = !show;
  if (!show) return;
  const isVideo = lecture.kind === 'video';
  const video = byId('lecture-video');
  video.hidden = !isVideo;
  byId('recording-label').textContent = isVideo ? 'LECTURE VIDEO' : 'LECTURE RECORDING';
  state.media = isVideo ? video : byId('lecture-audio');
  state.media.src = `${lectureURL(lecture.id)}/file`;
  state.media.playbackRate = Number(byId('speed').value);
  renderWaveform();
  loadWaveform(state.media.src, id);
}

function updatePlayer() {
  const media = state.media;
  if (!media) return;
  const duration = mediaLength();
  const position = Number.isFinite(media.currentTime) ? media.currentTime : 0;
  seek.max = duration || 1;
  seek.value = Math.min(position, duration);
  seek.disabled = !duration;
  seek.setAttribute('aria-valuetext', `${formatTime(position)} of ${formatTime(duration)}`);
  byId('current-time').textContent = formatTime(position);
  const exactDuration = Number.isFinite(media.duration) && media.duration > 0 ? media.duration : null;
  byId('duration').textContent = exactDuration ? formatTime(exactDuration) : '–:–';
  const metadata = document.querySelector('.recording-duration');
  if (metadata && exactDuration && metadata.hidden) {
    metadata.append(icon('clock', 14), `${formatTime(exactDuration)} recording`);
    metadata.hidden = false;
  }
  const label = media.paused ? 'Play lecture' : 'Pause lecture';
  if (playToggle.getAttribute('aria-label') !== label) {
    playToggle.setAttribute('aria-label', label);
    playToggle.replaceChildren(icon(media.paused ? 'play' : 'pause', 21));
  }
  const width = Number(byId('waveform').dataset.width || 0);
  const x = duration ? Math.max(2, Math.min(width - 2, position / duration * width)) : 2;
  byId('played-width')?.setAttribute('width', x);
  byId('playhead')?.setAttribute('x1', x);
  byId('playhead')?.setAttribute('x2', x);
  updateActiveSlide(state.pendingSeek ?? position);
}

function startPlayback(media) {
  media.play().catch(() => {
    if (media === state.media && media.paused) announce('This browser could not play the recording. You can open the source file from Transcript.');
  });
}

function setPosition(time, shouldPlay = false) {
  const media = state.media;
  if (!media) return;
  if (media.readyState === 0) state.pendingSeek = time;
  else media.currentTime = Math.max(0, Math.min(time, mediaLength() || time));
  if (shouldPlay) startPlayback(media);
  updatePlayer();
}

for (const media of [byId('lecture-audio'), byId('lecture-video')]) {
  for (const event of ['timeupdate', 'playing', 'play', 'pause', 'ended', 'durationchange', 'seeking']) {
    media.addEventListener(event, () => { if (media === state.media) updatePlayer(); });
  }
  media.addEventListener('loadedmetadata', () => {
    if (media !== state.media) return;
    if (state.pendingSeek !== null) {
      const time = state.pendingSeek;
      state.pendingSeek = null;
      setPosition(time);
    }
    updatePlayer();
  });
  media.addEventListener('durationchange', () => {
    if (media === state.media) renderWaveMarkers();
  });
}
seek.addEventListener('input', () => setPosition(Number(seek.value)));
byId('speed').addEventListener('change', (event) => {
  if (state.media) state.media.playbackRate = Number(event.target.value);
});

const slideMethods = {
  matched: 'Matched',
  estimated: 'Estimated',
  manual: 'Manually synced',
};

function slideTime(seconds) {
  const [whole, fraction] = seconds.toFixed(3).split('.');
  const decimal = fraction.replace(/0+$/, '');
  return decimal ? `${formatTime(whole)}.${decimal}` : formatTime(whole);
}

function slideLabels(slides) {
  const lines = slides.map(({ text }) => (text || '').split(/[\r\n]+/)
    .map((line) => line.trim()).filter((line) => /\p{L}/u.test(line)));
  const headingKey = (line) => line?.replace(/\s+\d+(?:\s*(?:\/|of)\s*\d+)?$/i, '')
    .replace(/\s+/g, ' ').toLowerCase();
  const headings = new Map();
  for (const [first] of lines) {
    const key = headingKey(first);
    if (key) headings.set(key, (headings.get(key) || 0) + 1);
  }
  return lines.map(([first, ...rest]) => {
    const key = headingKey(first);
    const title = headings.get(key) > 1 ? rest.find((line) => headingKey(line) !== key) || first : first;
    return title?.slice(0, 160) || '';
  });
}

function renderWaveMarkers() {
  const duration = mediaLength();
  const slides = state.slideId ? state.lecture.slides : [];
  const markers = [];
  if (duration > 0) {
    for (const slide of slides) {
      if (slide.start > duration) continue;
      const marker = el('span', 'wave-marker');
      marker.dataset.page = slide.page;
      marker.style.left = `${slide.start / duration * 100}%`;
      marker.classList.toggle('is-current', slide.page === state.activeSlide);
      markers.push(marker);
    }
  }
  waveMarkers.replaceChildren(...markers);
}

function renderSlides() {
  const lecture = state.lecture;
  const slides = state.media ? lecture?.slides : null;
  const panel = byId('slides-panel');
  panel.hidden = !slides?.length;
  sectionNav.hidden = lecture?.status !== 'ready';
  sectionLinks[0].hidden = panel.hidden;
  if (!sectionNav.hidden) {
    selectSection(!preferredSection || preferredSection.hidden ? sectionLinks.find((link) => !link.hidden) : preferredSection);
    queueSectionUpdate();
  }
  const hasSlides = Boolean(slides?.length);
  byId('attach-slides-label').textContent = hasSlides ? 'Replace slides' : 'Attach slides';
  byId('attach-slides').classList.toggle('replace-slides', hasSlides);
  state.activeSlide = undefined;
  state.chosenSlide = null;
  const list = byId('slide-list');
  if (panel.hidden) {
    list.replaceChildren();
    byId('slide-image').removeAttribute('src');
    state.slideId = null;
    renderWaveMarkers();
    return;
  }
  state.slideId = lecture.id;
  byId('slide-count').textContent = countLabel(slides.length, 'page');
  const labels = slideLabels(slides);
  list.replaceChildren(...slides.map((slide, index) => {
    const item = button('', 'slide-cue', 'seek-slide');
    item.dataset.page = slide.page;
    const heading = el('span', 'slide-cue-heading');
    const time = el('time', '', formatTime(slide.start));
    time.dateTime = `PT${slide.start}S`;
    time.title = slideTime(slide.start);
    heading.append(el('strong', '', `Page ${slide.page}`), time);
    item.append(heading);
    if (labels[index]) item.append(el('span', 'slide-cue-text', labels[index]));
    if (slide.method === 'estimated') item.append(el('span', 'slide-cue-estimate', 'Estimated'));
    return item;
  }));
  updateActiveSlide(state.pendingSeek ?? state.media.currentTime);
  renderWaveMarkers();
}

function updateActiveSlide(position) {
  if (!state.slideId) return;
  const slides = state.lecture.slides;
  const elapsed = Math.round(position * 1000) / 1000;
  let low = 0;
  let high = slides.length;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (slides[mid].start <= elapsed) low = mid + 1;
    else high = mid;
  }
  let slide = slides[low - 1];
  if (slide && state.chosenSlide?.start === slide.start) slide = state.chosenSlide;
  else state.chosenSlide = null;
  const page = slide?.page ?? null;
  if (page === state.activeSlide) return;
  state.activeSlide = page;
  waveMarkers.querySelector('.is-current')?.classList.remove('is-current');
  waveMarkers.querySelector(`[data-page="${page}"]`)?.classList.add('is-current');
  const list = byId('slide-list');
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  const image = byId('slide-image');
  const placeholder = byId('slide-before');
  const pageLabel = byId('slide-page');
  const method = byId('slide-method');
  placeholder.hidden = Boolean(slide);
  image.hidden = !slide;
  byId('slide-image-error').hidden = true;
  pageLabel.hidden = !slide;
  method.hidden = !slide;
  byId('slide-edit').hidden = !slide;
  byId('slide-first').hidden = Boolean(slide);
  if (!slide) {
    placeholder.textContent = `Slides start at ${formatTime(slides[0].start)}.`;
    return;
  }
  const cue = list.querySelector(`[data-page="${page}"]`);
  const alt = cue.querySelector('.slide-cue-text')?.textContent;
  image.alt = alt ? `Slide ${page} — ${alt}` : `Slide ${page}`;
  const revision = state.slideRevisions.get(state.slideId);
  image.src = `${lectureURL(state.slideId)}/slides/${page}.png${revision ? `?revision=${revision}` : ''}`;
  pageLabel.textContent = `Page ${page} · ${formatTime(slide.start)}`;
  method.textContent = slideMethods[slide.method] || '';
  method.dataset.method = slide.method;
  cue.setAttribute('aria-current', 'true');
  if (!list.contains(document.activeElement)) {
    if (cue.offsetTop < list.scrollTop) list.scrollTop = cue.offsetTop;
    else if (cue.offsetTop + cue.offsetHeight > list.scrollTop + list.clientHeight) {
      list.scrollTop = cue.offsetTop + cue.offsetHeight - list.clientHeight;
    }
  }
}

byId('slide-image').addEventListener('error', () => {
  if (!state.slideId || !state.activeSlide) return;
  byId('slide-image').hidden = true;
  byId('slide-image-error').hidden = false;
});

function openSlides() {
  if (!state.media) return;
  state.slidesTarget = state.lecture.id;
  byId('slides-form').reset();
  const replacing = Boolean(state.lecture.slides?.length);
  const label = replacing ? 'Replace slides' : 'Attach slides';
  byId('slides-dialog-title').textContent = label;
  byId('slides-submit').textContent = label;
  byId('slides-dialog-description').textContent = replacing
    ? 'The new PDF will replace the current slides and their timings, including manual sync edits.'
    : 'Choose the PDF used in this recording. OpenStudy will align its pages with the transcript.';
  setError('slides-error');
  byId('slides-dialog').showModal();
}

function openSlideTime() {
  const slide = state.lecture?.slides?.find((entry) => entry.page === state.activeSlide);
  if (!slide) return;
  state.slideTimeTarget = { id: state.lecture.id, page: slide.page };
  byId('slide-time-title').textContent = `Sync page ${slide.page}`;
  byId('slide-time-description').textContent = `Set when this page appears. Current start is ${slideTime(slide.start)}.`;
  byId('slide-start').value = slide.start;
  setError('slide-time-error');
  byId('slide-time-dialog').showModal();
}

function chooseSlide(control) {
  const slide = state.lecture?.slides?.find((entry) => entry.page === Number(control.dataset.page));
  if (!slide) return;
  state.chosenSlide = slide;
  setPosition(slide.start);
}

function goToFirstSlide() {
  const first = byId('slide-list').firstElementChild;
  if (!first) return;
  chooseSlide(first);
  byId('slide-edit').focus();
}

async function saveSlides(id, path, method, body, dialog, errorId, submit, busyText, message) {
  const version = state.selectionVersion;
  const label = submit.textContent;
  setError(errorId);
  setDialogBusy(dialog, true);
  submit.textContent = busyText;
  try {
    const updated = await api(`${lectureURL(id)}${path}`, { method, body });
    dialog.close();
    if (version !== state.selectionVersion || state.lecture?.id !== id) return;
    if (method === 'POST' && state.lecture.slides?.length) state.slideRevisions.set(id, Date.now());
    state.lecture.slides = updated.slides;
    renderSlides();
    if (method === 'POST' || !state.activeSlide) {
      const cue = byId('slide-list').querySelector('[aria-current]');
      (cue || byId('slide-first')).focus();
    }
    announce(message);
  } catch (error) {
    setError(errorId, error.message);
  } finally {
    setDialogBusy(dialog, false);
    submit.textContent = label;
  }
}

byId('slides-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const file = byId('slides-file').files[0];
  if (!state.slidesTarget || !file) return;
  const body = new FormData();
  body.set('slides', file);
  const message = state.lecture?.slides?.length ? 'Slides replaced.' : 'Slides attached.';
  saveSlides(state.slidesTarget, '/slides', 'POST', body, byId('slides-dialog'), 'slides-error',
    byId('slides-submit'), 'Aligning slides…', message);
});

byId('slide-time-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const target = state.slideTimeTarget;
  if (!target) return;
  const start = byId('slide-start').valueAsNumber;
  if (!Number.isFinite(start)) return;
  saveSlides(target.id, `/slides/${target.page}`, 'PATCH', { start }, byId('slide-time-dialog'),
    'slide-time-error', byId('slide-time-submit'), 'Saving…', 'Slide start updated.');
});

function showSource(segment, lecture = state.lecture, fromPractice = false) {
  if (!lecture) return;
  const dialog = byId('source-dialog');
  dialog.toggleAttribute('data-practice-source', fromPractice);
  const content = byId('source-content');
  content.replaceChildren();
  if (!segment) {
    byId('source-title').textContent = 'Transcript';
    byId('source-description').textContent = lecture.title;
    for (const item of lecture.segments) {
      const row = el('div', 'transcript-row');
      row.append(sourceButton(item), el('p', '', item.text));
      content.append(row);
    }
    if (!lecture.segments.length) content.append(el('p', 'panel-empty', 'There are no transcript excerpts for this recording.'));
    content.append(sourceLink('Open recording', `${lectureURL(lecture.id)}/file`));
  } else {
    byId('source-title').textContent = Number.isInteger(segment.page) ? `Page ${segment.page}` : 'Source excerpt';
    byId('source-description').textContent = Number.isFinite(segment.start)
      ? `${lecture.title} · ${formatTime(segment.start)}${Number.isFinite(segment.end) ? `–${formatTime(segment.end)}` : ''}`
      : lecture.title;
    content.append(el('p', '', segment.text));
    if (lecture.kind === 'pdf' && Number.isInteger(segment.page)) {
      const url = `${lectureURL(lecture.id)}/file#page=${segment.page}`;
      const viewer = el('iframe');
      viewer.src = url;
      viewer.title = `Lecture PDF, page ${segment.page}`;
      content.append(sourceLink('Open PDF in a new tab', url), viewer);
    } else if (fromPractice && ['audio', 'video'].includes(lecture.kind) && Number.isFinite(segment.start)) {
      const end = Number.isFinite(segment.end) && segment.end > segment.start ? `,${segment.end}` : '';
      const clip = el(lecture.kind);
      clip.controls = true;
      clip.preload = 'metadata';
      clip.setAttribute('aria-label', 'Source recording excerpt');
      clip.src = `${lectureURL(lecture.id)}/file#t=${segment.start}${end}`;
      content.append(clip, sourceLink('Open recording', clip.src));
    } else if (!fromPractice && state.media && Number.isFinite(segment.start)) {
      content.append(sourceButton(segment));
    }
  }
  if (!dialog.open) dialog.showModal();
}

function sourceLink(label, url) {
  const anchor = el('a', 'button secondary', label);
  anchor.append(icon('external', 14));
  anchor.href = url;
  anchor.target = '_blank';
  anchor.rel = 'noopener';
  return anchor;
}

function goToEvidence(id) {
  const segment = findSource(id);
  if (!segment) return;
  if (state.media && Number.isFinite(segment.start)) {
    byId('source-dialog').close();
    setPosition(segment.start, true);
    announce(`Playing source from ${formatTime(segment.start)}`);
  } else {
    showSource(segment);
  }
}

function openLibrary() {
  if (!mobileLayout.matches) {
    const entry = [...library.children].find((item) => item.dataset.id === state.selected);
    (entry || document.querySelector('.import-button')).focus();
    return;
  }
  sidebar.classList.add('is-open');
  sidebar.setAttribute('role', 'dialog');
  sidebar.setAttribute('aria-modal', 'true');
  document.querySelector('.drawer-scrim').hidden = false;
  document.querySelector('.library-toggle').setAttribute('aria-expanded', 'true');
  document.querySelector('.drawer-close').focus();
  document.querySelector('.shell').inert = true;
  document.querySelector('.skip-link').inert = true;
}

function closeLibrary(restoreFocus = true) {
  if (!sidebar.classList.contains('is-open')) return;
  sidebar.classList.remove('is-open');
  sidebar.removeAttribute('role');
  sidebar.removeAttribute('aria-modal');
  document.querySelector('.drawer-scrim').hidden = true;
  document.querySelector('.shell').inert = false;
  document.querySelector('.skip-link').inert = false;
  const toggle = document.querySelector('.library-toggle');
  toggle.setAttribute('aria-expanded', 'false');
  if (restoreFocus && mobileLayout.matches) toggle.focus();
}
mobileLayout.addEventListener('change', () => closeLibrary(false));

function changeImportMethod(method) {
  state.importMethod = method;
  byId('file-panel').hidden = method !== 'file';
  byId('text-panel').hidden = method !== 'text';
  byId('speech-setup').hidden = method !== 'file' || state.speechAvailable !== false;
  renderImportSlides();
  document.querySelector('[data-action="file-tab"]').setAttribute('aria-pressed', String(method === 'file'));
  document.querySelector('[data-action="text-tab"]').setAttribute('aria-pressed', String(method === 'text'));
  setError('import-error');
}

function setImportFile(file) {
  state.importFile = file;
  byId('file-name').textContent = file?.name || 'Choose a file or drag it here';
  renderImportSlides();
  setError('import-error');
}

function renderImportSlides() {
  const file = state.importFile;
  const isMedia = /^(audio|video)\//.test(file?.type || '') ||
    /\.(aac|aif|aiff|flac|m4a|m4b|mp3|ogg|opus|wav|wma|avi|m4v|mkv|mov|mp4|mpeg|mpg|webm|wmv)$/i.test(file?.name || '');
  const show = isMedia && state.importMethod === 'file';
  byId('import-slides-field').hidden = !show;
  if (!isMedia) byId('import-slides').value = '';
}

function openImport() {
  closeLibrary();
  byId('import-form').reset();
  setImportFile(null);
  changeImportMethod('file');
  byId('import-dialog').showModal();
  api('/api/status').then((response) => {
    state.speechAvailable = response.transcription === true;
    byId('speech-setup').hidden = state.importMethod !== 'file' || state.speechAvailable;
    byId('supported-files').textContent = response.transcription
      ? 'PDF, text, captions, audio, or video'
      : 'PDF, text, or captions. Media requires the optional local model.';
  }).catch(() => {});
}

byId('import-file').addEventListener('change', (event) => setImportFile(event.target.files[0] || null));
const drop = byId('file-panel');
drop.addEventListener('dragover', (event) => {
  event.preventDefault();
  drop.classList.add('dragging');
});
drop.addEventListener('dragleave', () => drop.classList.remove('dragging'));
drop.addEventListener('drop', (event) => {
  event.preventDefault();
  drop.classList.remove('dragging');
  const file = event.dataTransfer.files[0];
  if (file) setImportFile(file);
});

function setDialogBusy(dialog, busy) {
  dialog.setAttribute('aria-busy', String(busy));
  for (const control of dialog.querySelectorAll('button, input, textarea, select')) control.disabled = busy;
}

byId('import-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const text = byId('import-text').value.trim();
  const isFile = state.importMethod === 'file';
  if (isFile && !state.importFile) {
    setError('import-error', 'Choose a file to import.');
    byId('import-file').focus();
    return;
  }
  if (!isFile && !text) {
    setError('import-error', 'Paste lecture text to import.');
    byId('import-text').focus();
    return;
  }
  const body = new FormData();
  body.set('title', byId('import-name').value.trim());
  if (isFile) body.set('file', state.importFile);
  else body.set('text', text);
  const slides = byId('import-slides').files[0];
  if (!byId('import-slides-field').hidden && slides) body.set('slides', slides);
  setError('import-error');
  const dialog = byId('import-dialog');
  setDialogBusy(dialog, true);
  const submit = byId('import-submit');
  submit.textContent = 'Creating lecture…';
  try {
    const lecture = await api('/api/lectures', { method: 'POST', body });
    ++state.listVersion;
    updateSummary(lecture);
    dialog.close();
    await openLecture(lecture.id);
    byId('main').focus();
    announce(lecture.status === 'processing' ? 'Lecture added. Processing has started.' : 'Lecture added.');
  } catch (error) {
    setError('import-error', error.message);
  } finally {
    setDialogBusy(dialog, false);
    submit.replaceChildren(icon('plus'), 'Create lecture');
  }
});

function openDelete() {
  if (!state.lecture) return;
  state.deleting = state.lecture.id;
  const materials = state.lecture.slides?.length ? 'local source, slides, notes, and flashcards' : 'local source, notes, and flashcards';
  byId('delete-description').textContent = `“${state.lecture.title}” and its ${materials} will be deleted.`;
  setError('delete-error');
  byId('delete-dialog').showModal();
}

async function deleteLecture() {
  const id = state.deleting;
  if (!id) return;
  const dialog = byId('delete-dialog');
  setDialogBusy(dialog, true);
  try {
    await api(lectureURL(id), { method: 'DELETE' });
    practiceChanged();
    ++state.listVersion;
    state.list = state.list.filter((lecture) => lecture.id !== id);
    state.questions.delete(id);
    state.slideRevisions.delete(id);
    dialog.close();
    if (id === state.selected) await openLecture(state.list[0]?.id ?? null);
    else renderLibrary();
    byId('main').focus();
    announce('Lecture deleted.');
  } catch (error) {
    setError('delete-error', error.message);
  } finally {
    setDialogBusy(dialog, false);
  }
}

function openEdit() {
  const card = currentCard();
  if (!card || state.mutation) return;
  state.editing = { lectureId: state.lecture.id, cardId: card.id };
  byId('edit-front').value = card.front;
  byId('edit-back').value = card.back;
  byId('edit-hint').textContent = card.verified
    ? 'Saving clears the source check and resets the practice schedule. Check the edited answer to return it to Study due and Anki export.'
    : 'Check the answer against its source after editing.';
  setError('edit-error');
  byId('edit-dialog').showModal();
  byId('edit-front').focus();
}

async function patchCard(lectureId, cardId, body) {
  const mutation = Symbol();
  state.mutation = mutation;
  const path = `${lectureURL(lectureId)}/cards/${encodeURIComponent(cardId)}`;
  const version = state.selectionVersion;
  try {
    const updated = await api(path, { method: 'PATCH', body });
    practiceChanged();
    if (version !== state.selectionVersion || state.lecture?.id !== lectureId) return;
    ++state.listVersion;
    const cardIndex = state.lecture.cards.findIndex((card) => card.id === cardId);
    if (cardIndex < 0) return;
    state.lecture.cards[cardIndex] = updated;
    state.lecture.verifiedCount = state.lecture.cards.filter((card) => card.verified).length;
    updateSummary(state.lecture);
    renderExports();
  } catch (error) {
    if (error.status === 409 && version === state.selectionVersion) {
      refreshPractice();
      const replacement = await api(lectureURL(lectureId));
      if (version === state.selectionVersion) {
        state.lecture = replacement;
        ++state.listVersion;
        updateSummary(replacement);
        renderExports();
      }
    }
    throw error;
  } finally {
    if (state.mutation === mutation) state.mutation = null;
  }
}

byId('edit-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const target = state.editing;
  if (!target || state.mutation) return;
  const front = byId('edit-front').value.trim();
  const back = byId('edit-back').value.trim();
  if (!front || !back) {
    setError('edit-error', 'Enter a question and an answer.');
    return;
  }
  const dialog = byId('edit-dialog');
  setDialogBusy(dialog, true);
  try {
    await patchCard(target.lectureId, target.cardId, { front, back });
    dialog.close();
    if (state.lecture?.id === target.lectureId) renderCard('edit');
    announce('Flashcard saved.');
  } catch (error) {
    setError('edit-error', error.message);
  } finally {
    setDialogBusy(dialog, false);
  }
});

async function verifyCard(control) {
  const card = currentCard();
  const lectureId = state.lecture?.id;
  const version = state.selectionVersion;
  if (!card || state.mutation) return;
  control.disabled = true;
  const verified = !card.verified;
  const body = verified ? { verified, revision: [card.front, card.back] } : { verified };
  try {
    await patchCard(lectureId, card.id, body);
    byId('source-check-status').textContent = verified
      ? 'Flashcard source-checked. Ready for Study due and Anki export.'
      : 'Source check undone. Practice paused and card removed from Anki export.';
  } catch (error) {
    announce(error.message);
  } finally {
    if (state.lecture?.status === 'ready') {
      const restoreFocus = version === state.selectionVersion && currentCard()?.id === card.id;
      renderCard(restoreFocus ? 'verify' : undefined);
    }
  }
}

function shiftCard(offset, action) {
  const cards = state.lecture?.cards;
  const next = state.cardIndex + offset;
  if (!cards || next < 0 || next >= cards.length) return;
  state.cardIndex = next;
  state.flipped = false;
  renderCard(action);
}

function practiceTime(value) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
}

function samePracticeCard(first, second) {
  return first && second && first.lectureId === second.lectureId && first.id === second.id && first.token === second.token;
}

function practiceChanged() {
  practiceChannel?.postMessage(null);
  refreshPractice();
}

function dismissPracticeEvidence() {
  practice.evidenceRequest = null;
  practiceDialog.querySelector('[data-action="practice-evidence"]').disabled = practice.busy;
  const sourceDialog = byId('source-dialog');
  if (sourceDialog.open && sourceDialog.hasAttribute('data-practice-source')) {
    sourceDialog.close();
    byId('source-content').replaceChildren();
  }
}

function renderPracticeCheck() {
  const { queue } = practice;
  const lecture = state.lecture;
  const count = queue?.eligible === 0 && lecture?.status === 'ready'
    ? lecture.cards.length : 0;
  const check = byId('practice-check');
  check.hidden = count === 0;
  check.textContent = count ? `Check ${countLabel(count, 'card')}` : '';
}

async function openCardsForSourceCheck(control) {
  const lecture = state.lecture;
  if (practice.queue?.eligible !== 0 || lecture?.status !== 'ready') return;
  if (lecture.cards.some((card) => card.verified)) {
    control.disabled = true;
    setError('practice-error');
    try {
      const updated = await api(lectureURL(lecture.id));
      if (!practiceDialog.open || state.lecture !== lecture || practice.queue?.eligible !== 0) return;
      const refreshed = new Map(updated.cards.map((card) => [card.id, card]));
      lecture.cards = lecture.cards.map((card) => refreshed.get(card.id) ?? card);
      lecture.verifiedCount = updated.verifiedCount;
      updateSummary(lecture);
      renderExports();
      if (updated.verifiedCount > 0) {
        refreshPractice();
        return;
      }
    } catch (error) {
      if (practiceDialog.open) setError('practice-error', error.message);
      return;
    } finally {
      control.disabled = false;
    }
  }
  const index = lecture.cards.findIndex((card) => !card.verified);
  if (index < 0) return;
  practiceDialog.close();
  state.cardIndex = index;
  state.flipped = false;
  renderCard();
  navigateSection('cards-section', byId('cards-title'));
}

function setPracticeStatus(full, compact = full) {
  byId('practice-status-full').textContent = full;
  byId('practice-status-compact').textContent = compact;
}

function renderPractice() {
  const { queue, revealed, rated, ratedDue } = practice;
  const card = queue?.card;
  const count = byId('practice-count');
  count.hidden = !queue;
  count.textContent = queue?.due ?? '';
  const trigger = count.closest('button');
  if (queue) trigger.setAttribute('aria-description', `${countLabel(queue.due, 'card')} due`);
  else trigger.removeAttribute('aria-description');

  if (queue) {
    const due = countLabel(queue.due, 'card');
    const stats = [`${due} due`, `${queue.scheduled}/${queue.eligible} scheduled`, countLabel(queue.ratings, 'rating')];
    if (rated) stats.push(`${rated} this session`);
    setPracticeStatus(stats.join(' · '), `${due} left`);
  } else {
    setPracticeStatus('Loading study queue…');
  }
  byId('practice-card').hidden = !card;
  byId('practice-empty').hidden = !queue || Boolean(card);
  byId('practice-reveal').hidden = !card || revealed;
  byId('practice-answer').hidden = !revealed;
  byId('practice-back').hidden = !revealed;
  byId('practice-source').hidden = !revealed || !card?.source;
  byId('practice-ratings').hidden = !card || !revealed;
  byId('practice-lecture').textContent = card?.lectureTitle ?? '';
  byId('practice-front').textContent = card?.front ?? '';
  byId('practice-back').textContent = revealed ? card?.back ?? '' : '';
  byId('practice-quote').textContent = revealed ? card?.quote ?? '' : '';
  byId('practice-quote').hidden = !card?.quote;
  if (!card && queue) {
    byId('practice-empty-mark').replaceChildren(icon(queue.eligible ? 'check' : 'cards'));
    byId('practice-empty-title').textContent = queue.eligible ? 'You’re caught up' : 'No source-checked cards yet';
    byId('practice-empty-description').textContent = queue.eligible
      ? 'Cards return when their next review is due.'
      : 'Open a flashcard, show its answer, and choose “Answer matches source” to add it to practice.';
  }
  renderPracticeCheck();
  const next = byId('practice-next');
  const time = card ? ratedDue : queue?.nextDue;
  next.hidden = !time;
  next.textContent = time ? `${card ? 'Last card returns' : 'Next review'} · ${practiceTime(time)}` : '';
}

function setPracticeQueue(queue) {
  if (!samePracticeCard(practice.queue?.card, queue.card)) {
    dismissPracticeEvidence();
    practice.revealed = false;
    byId('practice-card').scrollTop = 0;
  }
  practice.queue = queue;
  clearTimeout(practice.timer);
  if (queue.nextDue) {
    const delay = new Date(queue.nextDue).getTime() - Date.now();
    practice.timer = setTimeout(refreshPractice, Math.min(Math.max(delay + 300, 1000), 2147483647));
  }
  renderPractice();
}

async function refreshPractice(mode = 'auto') {
  if (practice.busy && mode !== 'recover') {
    practice.refreshPending = true;
    return;
  }
  practice.refreshPending = false;
  if (practice.ratedDueInvalidated) {
    practice.ratedDueInvalidated = false;
    if (practice.ratedDue) {
      practice.ratedDue = null;
      renderPractice();
    }
  }
  const version = ++practice.version;
  const retry = byId('practice-retry');
  const current = practiceDialog.open && practice.queue?.card;
  try {
    const queue = await api('/api/reviews', {
      headers: current ? { 'X-Practice-Card': current.token } : undefined,
    });
    if (version !== practice.version) return;
    setError('practice-error');
    retry.hidden = true;
    const keepCurrent = current && queue.currentCardDue === true;
    const active = document.activeElement;
    const sourceDialog = byId('source-dialog');
    const moveFocus = practiceDialog.open && !keepCurrent && (
      (!practice.queue && active === byId('practice-close'))
      || (queue.eligible > 0 && active === byId('practice-check'))
      || ((current || queue.card) && active !== byId('practice-close') && practiceDialog.contains(active))
      || (sourceDialog.hasAttribute('data-practice-source') && sourceDialog.contains(active))
    );
    setPracticeQueue(keepCurrent ? { ...queue, card: current } : queue);
    if (moveFocus) {
      byId(queue.card ? 'practice-reveal' : 'practice-empty-title').focus({ preventScroll: true });
    }
  } catch (error) {
    if (version !== practice.version || !practiceDialog.open) return;
    if (!practice.queue) setPracticeStatus('Study queue unavailable.');
    setError('practice-error', error.message);
    retry.hidden = false;
  }
}

function openPractice() {
  if (practiceDialog.open) return;
  practice.queue = null;
  practice.revealed = false;
  practice.rated = 0;
  practice.ratedDue = null;
  byId('practice-card').scrollTop = 0;
  byId('practice-retry').hidden = true;
  setError('practice-error');
  renderPractice();
  practiceDialog.showModal();
  refreshPractice();
}

function revealPractice() {
  if (!practice.queue?.card) return;
  practice.revealed = true;
  renderPractice();
  byId('practice-back').focus();
}

async function openPracticeEvidence(control) {
  const card = practice.queue?.card;
  if (!card?.source || !practice.revealed || practice.busy) return;
  const request = Symbol();
  practice.evidenceRequest = request;
  control.disabled = true;
  setError('practice-error');
  try {
    const lecture = await api(lectureURL(card.lectureId));
    if (practice.evidenceRequest !== request || !practiceDialog.open || !samePracticeCard(practice.queue?.card, card)) return;
    const segment = lecture.segments.find((item) => item.id === card.source);
    if (!segment) throw new Error('This source excerpt is no longer available.');
    showSource(segment, lecture, true);
  } catch (error) {
    if (practice.evidenceRequest === request && practiceDialog.open) setError('practice-error', error.message);
  } finally {
    if (practice.evidenceRequest === request) {
      practice.evidenceRequest = null;
      control.disabled = practice.busy;
    }
  }
}

async function ratePractice(control) {
  const card = practice.queue?.card;
  if (!card || !practice.revealed || practice.busy) return;
  practice.busy = true;
  ++practice.version;
  setError('practice-error');
  setDialogBusy(practiceDialog, true);
  dismissPracticeEvidence();
  setPracticeStatus('Saving practice rating…');
  try {
    const queue = await api(`${lectureURL(card.lectureId)}/cards/${encodeURIComponent(card.id)}/review`, {
      method: 'POST',
      body: { rating: Number(control.dataset.rating), token: card.token },
    });
    practiceChannel?.postMessage(null);
    practice.rated += 1;
    practice.ratedDue = queue.ratedDue;
    practice.revealed = false;
    setPracticeQueue(queue);
    byId(queue.card ? 'practice-front' : 'practice-empty-title').focus();
  } catch (error) {
    practice.queue = null;
    practice.revealed = false;
    renderPractice();
    await refreshPractice('recover');
    if (practice.queue) {
      setError('practice-error', error.status === 409
        ? 'This card changed. The study queue has been refreshed.'
        : error.message);
      byId(practice.queue.card ? 'practice-front' : 'practice-empty-title').focus();
    }
  } finally {
    practice.busy = false;
    setDialogBusy(practiceDialog, false);
    if (practice.evidenceRequest) practiceDialog.querySelector('[data-action="practice-evidence"]').disabled = true;
    if (practice.refreshPending) refreshPractice();
  }
}

function renderQuestionProgress() {
  const job = state.questions.get(state.lecture?.id);
  const pending = job?.status === 'pending';
  byId('questions-button').disabled = pending;
  const progress = byId('questions-progress');
  progress.hidden = !job;
  progress.textContent = job?.message || '';
  progress.dataset.status = job?.status || '';
}

async function openQuestions() {
  const lecture = state.lecture;
  if (lecture?.status !== 'ready' || state.questions.get(lecture.id)?.status === 'pending') return;
  const target = { id: lecture.id, ready: false };
  state.questionsTarget = target;
  const dialog = byId('questions-dialog');
  const submit = byId('questions-submit');
  byId('questions-form').reset();
  byId('questions-setup').hidden = true;
  byId('question-settings').hidden = true;
  setError('questions-error');
  submit.disabled = true;
  submit.replaceChildren('Checking local model…');
  dialog.showModal();
  try {
    const status = await api('/api/status');
    if (target !== state.questionsTarget || !dialog.open) return;
    target.ready = status.llm === true;
    byId('questions-setup').hidden = target.ready;
    byId('question-settings').hidden = !target.ready;
  } catch (error) {
    if (target === state.questionsTarget && dialog.open) setError('questions-error', error.message);
  } finally {
    if (target === state.questionsTarget) {
      submit.replaceChildren(icon('spark'), 'Generate');
      submit.disabled = !target.ready;
    }
  }
}

byId('questions-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const target = state.questionsTarget;
  const lecture = state.lecture;
  if (!target?.ready || target.id !== lecture?.id || state.questions.get(target.id)?.status === 'pending') return;
  const body = {
    language: byId('questions-language').value,
    count: Number(byId('questions-count').value),
  };
  const originalCards = new Set(lecture.cards.map((card) => card.id));
  const version = state.selectionVersion;
  const originalCard = currentCard()?.id;
  const job = { status: 'pending', message: 'Generating questions on this device…' };
  state.questions.set(target.id, job);
  byId('questions-dialog').close();
  renderQuestionProgress();
  try {
    const { lecture: updated, added } = await api(`${lectureURL(target.id)}/questions`, { method: 'POST', body });
    const message = added ? `${countLabel(added, 'question')} added for source checking.` : 'No new questions were added.';
    Object.assign(job, { status: 'done', message });
    if (state.lecture?.id !== target.id) return;
    const current = state.lecture;
    const knownCards = new Set(current.cards.map((card) => card.id));
    current.cards.push(...updated.cards.filter((card) => !knownCards.has(card.id)));
    if (version === state.selectionVersion && currentCard()?.id === originalCard && added) {
      const firstNew = current.cards.findIndex((card) => card.origin === 'local-llm' && !originalCards.has(card.id));
      if (firstNew >= 0) {
        state.cardIndex = firstNew;
        state.flipped = false;
      }
    }
    ++state.listVersion;
    updateSummary(current);
    showHeader(current);
    updatePlayer();
    renderCard();
  } catch (error) {
    Object.assign(job, { status: 'error', message: error.message });
  } finally {
    if (state.lecture?.id === target.id) renderQuestionProgress();
  }
});

const actions = {
  'open-library': openLibrary,
  'close-library': closeLibrary,
  'toggle-theme': toggleTheme,
  lecture: (control) => {
    closeLibrary();
    if (control.dataset.id !== state.selected || !state.lecture) openLecture(control.dataset.id);
  },
  import: openImport,
  'file-tab': () => changeImportMethod('file'),
  'text-tab': () => changeImportMethod('text'),
  'close-dialog': (control) => control.closest('dialog').close(),
  delete: openDelete,
  'confirm-delete': deleteLecture,
  retry: () => state.selected ? openLecture(state.selected) : initialize(),
  play: () => {
    if (!state.media) return;
    if (state.media.paused) startPlayback(state.media);
    else state.media.pause();
  },
  transcript: () => showSource(),
  'attach-slides': openSlides,
  'edit-slide': openSlideTime,
  'seek-slide': chooseSlide,
  'first-slide': goToFirstSlide,
  'use-playhead': () => {
    byId('slide-start').value = Number(state.media?.currentTime.toFixed(3) || 0);
  },
  practice: openPractice,
  'check-practice-cards': openCardsForSourceCheck,
  'reveal-practice': revealPractice,
  'practice-evidence': openPracticeEvidence,
  'rate-practice': ratePractice,
  'retry-practice': () => refreshPractice(),
  questions: openQuestions,
  evidence: (control) => goToEvidence(control.dataset.source),
  'read-source': (control) => showSource(findSource(control.dataset.source)),
  flip: () => {
    state.flipped = !state.flipped;
    renderCard('flip');
  },
  next: () => shiftCard(1, 'next'),
  previous: () => shiftCard(-1, 'previous'),
  edit: openEdit,
  verify: verifyCard,
};

document.addEventListener('click', (event) => {
  if (!exportMenu.contains(event.target) || event.target.closest('.menu-item[href]')) exportMenu.open = false;
  const control = event.target.closest('button[data-action]');
  if (control && !control.disabled) actions[control.dataset.action]?.(control);
});

document.addEventListener('keydown', (event) => {
  if (event.key === 'Tab' && sidebar.classList.contains('is-open')) {
    const stops = sidebar.querySelectorAll('a[href], button:not(:disabled)');
    const first = stops[0];
    const last = stops[stops.length - 1];
    if (document.activeElement === (event.shiftKey ? first : last)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
    }
  }
  if (event.key !== 'Escape') return;
  if (exportMenu.open) {
    exportMenu.open = false;
    exportMenu.querySelector('summary').focus();
  }
  closeLibrary();
});
for (const dialog of document.querySelectorAll('dialog')) {
  dialog.addEventListener('cancel', (event) => {
    if (dialog.getAttribute('aria-busy') === 'true') event.preventDefault();
  });
}
byId('source-dialog').addEventListener('close', (event) => {
  if (!event.currentTarget.open) byId('source-content').replaceChildren();
});
practiceDialog.addEventListener('close', () => {
  if (!practiceDialog.open) dismissPracticeEvidence();
});
practiceChannel?.addEventListener('message', () => {
  practice.ratedDueInvalidated = true;
  refreshPractice();
});
window.addEventListener('focus', () => refreshPractice());
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') refreshPractice();
});

initialize();
