// The notes on a board, for both the lecturer's wall and the student page.
// It asks the server for the notes every 5 seconds and changes only what is different.
const POLL_EVERY = 5000;
const UNDO_FOR = 5000;
const GIVE_UP_AFTER = 10000;
const EASE_OUT = 'cubic-bezier(.23,1,.32,1)';

const page = document.querySelector('#board');
const find = selector => page.querySelector(selector);
const api = page.dataset.api;
const isOwner = 'owner' in page.dataset;
const lessMotion = matchMedia('(prefers-reduced-motion: reduce)');

const wrap = find('.cols');
const list = find('.list');
const pill = find('.pill');
const toast = find('.toast');
const notice = find('.notice');

let notes = [];            // the notes on screen, oldest first
let columns = [];
let coloured = 0;          // how many notes have been given a colour
let loaded = false;        // true after the first reply
let isOpen = true;
let failedPolls = 0;
let changes = 0;           // goes up when a post or delete starts and ends, see poll()
let unseen = [];           // new notes that landed below the visible area
let undoable = null;       // the last deleted note, while Undo is showing
const deletedIds = new Set();

function call(path, options = {}) {
  return fetch(api + path, { cache: 'no-store', signal: AbortSignal.timeout(GIVE_UP_AFTER), ...options });
}

/* ---------- Drawing notes ---------- */

function columnCount() {
  if (isOwner) return innerWidth < 1100 ? 2 : 3;
  const width = page.clientWidth;
  return width < 700 ? 1 : width < 1000 ? 2 : width < 1500 ? 3 : 4;
}

function shortestColumn() {
  const height = column => {
    const last = column.lastElementChild;
    return last ? last.offsetTop + last.offsetHeight : 0;
  };
  return columns.reduce((best, column) => (height(column) < height(best) - 1 ? column : best));
}

function drawNote(note) {
  const element = document.createElement('article');
  element.className = 'note';
  const text = document.createElement('p');
  text.textContent = note.text; // textContent, so HTML in a note is shown as plain text
  element.append(text, document.createElement('footer'));
  note.element = element;
  drawFooter(note);

  const column = shortestColumn();
  // Each note keeps its colour, except when the note above it has the same one.
  note.colour ??= (coloured++ % 4) + 1;
  if (column.lastElementChild?.dataset.colour === String(note.colour)) note.colour = (note.colour % 4) + 1;
  element.dataset.colour = note.colour;
  element.style.setProperty('--c', `var(--n${note.colour})`);
  column.append(element);
}

function drawFooter(note) {
  const footer = note.element.lastElementChild;
  const name = document.createElement('span');
  name.textContent = note.state === 'failed' ? 'Not sent' : note.author_name;
  footer.replaceChildren(name);

  if (note.state === 'sending') {
    const state = document.createElement('span');
    state.className = 'state';
    state.textContent = 'Sending…';
    footer.append(state);
  } else if (note.state === 'failed') {
    footer.append(makeButton('Try again', () => send(note)));
  } else if (note.can_delete) {
    const button = makeButton('Delete', () => remove(note));
    button.setAttribute('aria-label', `Delete note by ${note.author_name}`);
    footer.append(button);
  }
}

function makeButton(text, onClick) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = text;
  button.onclick = onClick;
  return button;
}

function drawAll() {
  columns = Array.from({ length: columnCount() }, () => {
    const column = document.createElement('div');
    column.className = 'col';
    return column;
  });
  wrap.style.gridTemplateColumns = `repeat(${columns.length}, minmax(0, 1fr))`;
  wrap.replaceChildren(...columns);
  notes.forEach(drawNote);
  showIfEmpty();
}

function showIfEmpty() {
  const empty = loaded && notes.length === 0;
  if (isOwner) page.classList.toggle('empty', empty);
  else find('.nonotes').hidden = !empty;
}

/* ---------- Motion ---------- */

function animateIn(element) {
  const start = lessMotion.matches ? { opacity: 0 } : { opacity: 0, transform: 'translateY(12px) scale(.98)' };
  element.animate([start, { opacity: 1, transform: 'none' }], { duration: 260, easing: EASE_OUT });
}

// Make a change to a column, then slide its notes from their old places to the new ones.
function slide(column, change) {
  const before = new Map([...column.children].map(child => [child, child.getBoundingClientRect().top]));
  change();
  if (lessMotion.matches) return;
  for (const child of column.children) {
    const distance = before.get(child) - child.getBoundingClientRect().top;
    if (distance) {
      child.animate([{ transform: `translateY(${distance}px)` }, { transform: 'none' }], { duration: 260, easing: EASE_OUT });
    }
  }
}

function fadeOut(element) {
  element.inert = true;
  element.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 150, easing: EASE_OUT, fill: 'forwards' })
    .onfinish = () => { if (element.isConnected) slide(element.parentElement, () => element.remove()); };
}

/* ---------- "3 new notes" ---------- */

function isBelowScreen(element) {
  return element.getBoundingClientRect().top > innerHeight - 60;
}

function updatePill() {
  unseen = unseen.filter(note => notes.includes(note) && isBelowScreen(note.element));
  if (unseen.length) pill.textContent = unseen.length === 1 ? '1 new note' : `${unseen.length} new notes`;
  pill.classList.toggle('on', unseen.length > 0);
}

function scrollToNote(note) {
  note.element.scrollIntoView({ block: 'center', behavior: lessMotion.matches ? 'auto' : 'smooth' });
}

/* ---------- Asking the server ---------- */

async function poll() {
  const changesBefore = changes;
  try {
    const reply = await call('/notes');
    if (reply.status === 404) {
      showNotice('This board was deleted');
      return false; // stop asking
    }
    if (!reply.ok) throw new Error(reply.status);
    const board = await reply.json();
    failedPolls = 0;
    showNotice('');
    // If a note was posted or deleted while we waited, this reply may be out of date.
    // Skip it: the next one is only 5 seconds away.
    if (changes === changesBefore) showBoard(board);
  } catch {
    failedPolls += 1;
    if (failedPolls >= 2) showNotice('Connection lost. Trying again.');
  }
  return true;
}

async function keepPolling() {
  if (document.hidden || await poll()) setTimeout(keepPolling, POLL_EVERY);
}

function showBoard(board) {
  const latest = board.notes.filter(note => !deletedIds.has(note.note_id));
  const latestById = new Map(latest.map(note => [note.note_id, note]));
  const knownIds = new Set(notes.map(note => note.note_id));

  // Notes without an ID are still being sent, so the server does not know them yet.
  const gone = notes.filter(note => note.note_id && !latestById.has(note.note_id));
  notes = notes.filter(note => !gone.includes(note));
  gone.forEach(note => fadeOut(note.element));

  // Closing or reopening the board changes whether students may delete their notes.
  for (const note of notes) {
    const saved = latestById.get(note.note_id);
    if (saved && saved.can_delete !== note.can_delete) {
      note.can_delete = saved.can_delete;
      drawFooter(note);
    }
  }

  const added = latest.filter(note => !knownIds.has(note.note_id));
  notes.push(...added);
  if (!loaded) {
    loaded = true;
    drawAll();
  } else {
    showIfEmpty();
    for (const note of added) {
      drawNote(note);
      animateIn(note.element);
    }
    unseen.push(...added);
    updatePill();
  }

  const question = document.querySelector('#question');
  if (question.textContent !== board.title) {
    question.textContent = board.title;
    question.dataset.len = board.title.length <= 60 ? 'short' : board.title.length <= 120 ? 'medium' : 'long';
  }
  if (board.instance_id) find('.server').textContent = `${board.instance_id}, ${board.availability_zone}`;
  showOpen(board.is_open);
}

function showNotice(text) {
  if (text) notice.textContent = text;
  notice.classList.toggle('on', Boolean(text));
}

/* ---------- Posting and deleting ---------- */

async function send(note) {
  note.state = 'sending';
  drawFooter(note);
  changes += 1;
  try {
    const reply = await call('/notes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: note.text }),
    });
    if (!reply.ok) throw new Error(reply.status);
    const saved = await reply.json();
    Object.assign(note, saved, { state: '' });
  } catch {
    note.state = 'failed';
  }
  changes += 1;
  drawFooter(note);
}

// The note disappears at once, but the server is told only when Undo is no longer possible.
function remove(note) {
  finishDelete();
  const column = note.element.parentElement;
  const next = note.element.nextElementSibling;
  undoable = { note, column, next, index: notes.indexOf(note), timer: setTimeout(finishDelete, UNDO_FOR) };
  deletedIds.add(note.note_id);
  notes = notes.filter(other => other !== note);
  fadeOut(note.element);
  toast.firstElementChild.textContent = 'Note deleted';
  toast.classList.add('on');
  // The QR code of an empty board would cover the fade, so wait for it.
  setTimeout(showIfEmpty, 150);
}

function undo() {
  if (!undoable) return;
  const { note, index, timer } = undoable;
  const { column, next } = undoable;
  clearTimeout(timer);
  undoable = null;
  toast.classList.remove('on');
  deletedIds.delete(note.note_id);
  notes.splice(index, 0, note);
  showIfEmpty();

  note.element.getAnimations().forEach(animation => animation.cancel());
  note.element.inert = false;
  if (!column.isConnected) drawAll(); // the window was resized, so the columns are new
  else if (!note.element.isConnected) {
    slide(column, () => column.insertBefore(note.element, next?.parentElement === column ? next : null));
  }
  note.element.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: EASE_OUT });
}

async function finishDelete() {
  if (!undoable) return;
  const { note, timer } = undoable;
  clearTimeout(timer);
  undoable = null;
  toast.classList.remove('on');
  changes += 1;
  try {
    // keepalive lets the request finish even if the person is leaving the page.
    const reply = await call(`/notes/${encodeURIComponent(note.note_id)}`, { method: 'DELETE', keepalive: true });
    if (!reply.ok && reply.status !== 404) throw new Error(reply.status);
  } catch {
    deletedIds.delete(note.note_id); // the next poll brings the note back
    showNotice('Could not delete the note');
  }
  changes += 1;
}

/* ---------- Student page: writing a note ---------- */

function setUpStudent() {
  const box = find('.composer textarea');
  const post = find('.post');
  const count = find('.count');
  const add = find('.add');

  function updateCount() {
    const left = Number(box.dataset.max) - box.value.trim().length;
    if (left < 0) count.textContent = `${-left} over the limit`;
    else count.textContent = left <= 70 ? `${left} left` : '';
    count.classList.toggle('over', left < 0);
    post.disabled = !box.value.trim() || left < 0;
  }

  function openComposer(open) {
    page.classList.toggle('open', open);
    find('.composer').inert = !open;
    find('.addbar').inert = open;
    find('.scroll').inert = open && page.clientWidth < 700; // the sheet covers the notes on a phone
    if (open) box.style.setProperty('--c', `var(--n${(coloured % 4) + 1})`);
    (open ? box : add).focus({ preventScroll: true });
  }

  function postNote() {
    const note = { text: box.value.trim(), author_name: page.dataset.name, can_delete: true };
    box.value = '';
    updateCount();
    openComposer(false);
    notes.push(note);
    showIfEmpty();
    drawNote(note);
    animateIn(note.element);
    scrollToNote(note);
    send(note);
  }

  add.onclick = () => openComposer(true);
  find('.composer .cancel').onclick = () => openComposer(false);
  find('.scrim').onclick = () => openComposer(false);
  post.onclick = postNote;
  box.addEventListener('input', updateCount);
  box.addEventListener('keydown', event => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !post.disabled) postNote();
  });
  page.addEventListener('keydown', event => {
    if (event.key === 'Escape' && page.classList.contains('open')) openComposer(false);
  });

  showOpen = open => {
    if (open === isOpen) return;
    isOpen = open;
    // Leave an open composer alone, so nobody loses what they are writing.
    add.hidden = !open;
    find('.closed-note').hidden = open;
  };
  isOpen = !add.hidden;
}

/* ---------- Lecturer's wall: the buttons under the QR code ---------- */

function setUpOwner() {
  const big = document.querySelector('#big');
  const toggle = find('#toggle');
  const link = find('.url');

  find('.qr').onclick = () => big.showModal();
  big.querySelector('.cancel').onclick = () => big.close();

  // navigator.clipboard does not exist on plain HTTP, so copy from a temporary text box.
  find('#copy').onclick = event => {
    const button = event.currentTarget;
    const box = document.createElement('textarea');
    box.value = link.textContent;
    document.body.append(box);
    box.select();
    const copied = document.execCommand('copy');
    box.remove();
    if (!copied) getSelection().selectAllChildren(link);
    button.textContent = copied ? 'Link copied' : 'Press Ctrl+C';
    setTimeout(() => { button.textContent = 'Copy link'; }, 2000);
  };

  find('#export').onclick = async event => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const reply = await call('/export', { method: 'POST' });
      if (!reply.ok) throw new Error(reply.status);
      location.href = (await reply.json()).url; // a download, so the wall stays open
    } catch {
      showNotice('Could not export the notes. Try again.');
    }
    button.disabled = false;
  };

  toggle.onclick = async () => {
    const open = !isOpen;
    showOpen(open); // show it at once, then tell the server
    changes += 1;
    try {
      const reply = await fetch(`${page.dataset.board}/${open ? 'reopen' : 'close'}`, { method: 'POST' });
      if (!reply.ok) throw new Error(reply.status);
    } catch {
      showOpen(!open);
      showNotice(open ? 'Could not reopen the board' : 'Could not close the board');
    }
    changes += 1;
  };

  showOpen = open => {
    if (open === isOpen) return;
    isOpen = open;
    toggle.textContent = open ? 'Close board' : 'Reopen board';
    find('.scan').textContent = open ? 'Scan to add a note' : 'This board is closed';
  };
  isOpen = toggle.textContent === 'Close board';
}

/* ---------- Start ---------- */

let showOpen; // set below, because each page shows an open or closed board differently
if (isOwner) setUpOwner();
else setUpStudent();

toast.querySelector('button').onclick = undo;
pill.onclick = () => scrollToNote(unseen[0]);
for (const area of [list, find('.scroll')]) area?.addEventListener('scroll', updatePill, { passive: true });
addEventListener('pagehide', finishDelete);
addEventListener('resize', () => { if (loaded && columnCount() !== columns.length) drawAll(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });

drawAll();
// Wait for the fonts, because the height of a note depends on them.
document.fonts.ready.then(keepPolling);
