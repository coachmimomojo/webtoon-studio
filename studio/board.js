const proof = document.querySelector('.proof-column');
const scale = document.querySelector('#viewport');
const markers = document.querySelector('#markers');
const jump = document.querySelector('#jump');
const token = document.querySelector('meta[name="studio-token"]').content;

if (scale) scale.addEventListener('input', () => {
  proof.style.setProperty('--viewport', scale.value + 'px');
  document.querySelector('#width-label').textContent = scale.value + ' px';
});
if (markers) markers.addEventListener('change', () => {
  proof.classList.toggle('hide-labels', !markers.checked);
});
if (jump) jump.addEventListener('change', () => {
  document.getElementById(jump.value)?.scrollIntoView();
});

let dirtyLettering = false;
window.addEventListener('beforeunload', (event) => {
  if (dirtyLettering) {
    event.preventDefault();
    event.returnValue = '';
  }
});

async function post(path, body, headers = {}) {
  const response = await fetch(path, {
    method: 'POST',
    headers: {'X-Studio-Token': token, ...headers},
    body
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Could not save the change.');
  return data;
}

const previousImport = sessionStorage.getItem('reopen-import');
sessionStorage.removeItem('reopen-import');
for (const form of document.querySelectorAll('.import')) {
  if (form.dataset.path === previousImport && form.closest('details')) form.closest('details').open = true;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const file = form.querySelector('input').files[0];
    const result = form.querySelector('output');
    const button = form.querySelector('button');
    if (!file) return;
    if (dirtyLettering) {
      result.textContent = 'Save your lettering before importing a file.';
      return;
    }
    button.disabled = true;
    result.textContent = 'Importing…';
    try {
      await post(form.dataset.path, file, {'X-Studio-Filename': encodeURIComponent(file.name)});
      sessionStorage.setItem('reopen-import', form.dataset.path);
      location.reload();
    } catch (error) {
      result.textContent = error.message;
      button.disabled = false;
    }
  });
}

const letterForm = document.querySelector('#lettering');
if (letterForm) {
  const balloons = JSON.parse(letterForm.dataset.balloons);
  const rows = document.querySelector('#balloon-rows');
  const add = document.querySelector('#add-balloon');
  const result = letterForm.querySelector('output');
  const panelId = letterForm.dataset.url.split('/').pop();
  const image = document.querySelector('#' + panelId + ' .panel-image');
  let revision = letterForm.dataset.revision;

  function redraw() {
    if (!image) return;
    for (const existing of image.querySelectorAll('.balloon')) existing.remove();
    for (const item of balloons) {
      if (!item.text.trim()) continue;
      const bubble = document.createElement('span');
      bubble.className = 'balloon';
      bubble.style.setProperty('--x', item.x + '%');
      bubble.style.setProperty('--y', item.y + '%');
      bubble.textContent = item.text;
      image.append(bubble);
    }
  }

  function rebuild() {
    rows.replaceChildren();
    for (const [index, balloon] of balloons.entries()) {
      const row = document.createElement('fieldset');
      const legend = document.createElement('legend');
      legend.textContent = 'Balloon ' + (index + 1);
      const text = document.createElement('textarea');
      text.maxLength = 240;
      text.rows = 2;
      text.setAttribute('aria-label', 'Balloon text');
      text.value = balloon.text;
      text.addEventListener('input', () => {
        balloon.text = text.value;
        dirtyLettering = true;
        redraw();
      });
      row.append(legend, text);
      for (const [key, name] of [['x', 'Across'], ['y', 'Down']]) {
        const label = document.createElement('label');
        label.textContent = name;
        const range = document.createElement('input');
        range.type = 'range';
        range.min = 0;
        range.max = 100;
        range.value = balloon[key];
        range.addEventListener('input', () => {
          balloon[key] = Number(range.value);
          dirtyLettering = true;
          redraw();
        });
        label.append(range);
        row.append(label);
      }
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Remove balloon';
      remove.addEventListener('click', () => {
        balloons.splice(index, 1);
        dirtyLettering = true;
        rebuild();
      });
      row.append(remove);
      rows.append(row);
    }
    add.disabled = balloons.length >= 12;
    redraw();
  }

  add.addEventListener('click', () => {
    balloons.push({text: '', x: 50, y: 25});
    dirtyLettering = true;
    rebuild();
    rows.querySelector('fieldset:last-child textarea').focus();
  });
  letterForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const snapshot = JSON.stringify(balloons);
    const save = letterForm.querySelector('button:not([type])');
    save.disabled = true;
    try {
      const data = await post(letterForm.dataset.url, JSON.stringify({revision, balloons}), {
        'Content-Type': 'application/json'
      });
      revision = data.revision;
      dirtyLettering = JSON.stringify(balloons) !== snapshot;
      result.textContent = 'Draft lettering saved.';
    } catch (error) {
      result.textContent = error.message;
    } finally {
      save.disabled = false;
    }
  });
  rebuild();
}
