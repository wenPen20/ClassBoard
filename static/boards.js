// The "Your boards" page: the menu on each board, and the New, Rename and Delete dialogs.
// The dialogs are ordinary forms, so the server handles each change and reloads the page.
const ask = document.querySelector('#ask');
const sure = document.querySelector('#sure');
const box = ask.querySelector('textarea');
const save = ask.querySelector('.primary');
const count = ask.querySelector('.count');

// Show each date in the reader's own time zone.
for (const time of document.querySelectorAll('time')) {
  time.textContent = new Date(time.dateTime)
    .toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

function closeMenus() {
  for (const menu of document.querySelectorAll('.menu.on')) {
    menu.classList.remove('on');
    menu.previousElementSibling.setAttribute('aria-expanded', 'false');
  }
}

function updateCount() {
  const left = Number(box.dataset.max) - box.value.trim().length;
  if (left < 0) count.textContent = `${-left} over the limit`;
  else count.textContent = left <= 60 ? `${left} left` : '';
  count.classList.toggle('over', left < 0);
  save.disabled = !box.value.trim() || left < 0;
}

function openQuestion(heading, buttonText, url, title) {
  ask.querySelector('h2').textContent = heading;
  ask.querySelector('form').action = url;
  save.textContent = buttonText;
  box.value = title;
  updateCount();
  ask.showModal();
  box.focus();
}

document.addEventListener('click', event => {
  const button = event.target.closest('button');
  const wasOpen = button?.getAttribute('aria-expanded') === 'true';
  closeMenus();
  if (!button) return;

  if (button.matches('.more') && !wasOpen) {
    button.nextElementSibling.classList.add('on');
    button.setAttribute('aria-expanded', 'true');
  } else if (button.id === 'new') {
    openQuestion('New board', 'Create board', '/boards', '');
  } else if (button.matches('.rename')) {
    openQuestion('Rename board', 'Save question', button.dataset.url, button.dataset.title);
  } else if (button.matches('.delete')) {
    sure.querySelector('form').action = button.dataset.url;
    sure.showModal();
  } else if (button.matches('.cancel')) {
    button.closest('dialog').close();
  }
});

document.addEventListener('keydown', event => {
  if (event.key === 'Escape') closeMenus();
});
box.addEventListener('input', updateCount);
