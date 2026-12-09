const viewport = document.querySelector('#viewport');
const stage = document.querySelector('#stage');
const breadcrumb = document.querySelector('#path');
const query = document.querySelector('#query');
const results = document.querySelector('#results');
const searchForm = document.querySelector('#search-form');
const nodes = new Map([...stage.querySelectorAll('[data-node]')].map(node => [node.dataset.node, node]));
const groups = new Map([...stage.querySelectorAll('[data-owner]')].map(group => [group.dataset.owner, group]));
const exercisePanels = new Map([...stage.querySelectorAll('[data-case]')].map(panel => [panel.dataset.case, panel]));
const searchEntries = JSON.parse(document.querySelector('#lookup').textContent);
const zoomReset = document.querySelector('#reset');
const zoomOut = document.querySelector('#smaller');
const zoomIn = document.querySelector('#larger');
const firstRoute = 'home';
let activeRoute = firstRoute;
let activeChain = [];
let zoom = 1;
let searchLinks = [];
let pan;

const normalize = text => text.normalize('NFKC').toLowerCase().replace(/\s+/g, '');
const searchable = searchEntries.map(([id, title, section, keywords]) => ({
  id, title, section, short: normalize(title), long: normalize(section + keywords),
}));

function parentRoute(id) {
  const node = nodes.get(id);
  return node?.closest('li').parentElement.dataset.owner || 'home';
}

function baseRoute(id) {
  return id.startsWith('x') ? 'e' + id.slice(1).split('-')[0] : id;
}

function isRoute(id) {
  return id === 'home' || nodes.has(id) || exercisePanels.has(id);
}

function pathFor(id) {
  const path = [];
  for (let key = baseRoute(id); nodes.has(key); key = parentRoute(key)) path.unshift(key);
  return path;
}

function crumb(text, route, current) {
  const item = document.createElement(current ? 'span' : 'a');
  item.textContent = text;
  if (current) item.setAttribute('aria-current', 'location');
  else item.href = '#' + route;
  return item;
}

function renderPath() {
  const items = [crumb('全书总图', 'home', activeRoute === 'home')];
  const add = (text, id, current) => {
    const divider = document.createElement('span');
    divider.textContent = '/';
    divider.className = 'divider';
    divider.setAttribute('aria-hidden', 'true');
    items.push(divider, crumb(text, id, current));
  };
  for (const id of activeChain) add(nodes.get(id).dataset.title, id, id === activeRoute);
  if (activeRoute.startsWith('x')) add('当前例题', activeRoute, true);
  breadcrumb.replaceChildren(...items);
}

function scrollToRoute(route) {
  if (route === 'home') {
    viewport.scrollTo(0, 0);
    return;
  }
  const code = baseRoute(route);
  const node = nodes.get(code);
  if (!node) return;
  // On smaller windows reveal the next choices or the requested panel inside the canvas.
  const group = groups.get(code);
  const next = route.startsWith('x')
    ? exercisePanels.get(route)
    : group.querySelector(':scope > .branch > .panel') || group.querySelector(':scope > .branch > .node');
  const viewRect = viewport.getBoundingClientRect();
  const rect = (next || node).getBoundingClientRect();
  const nodeRect = node.getBoundingClientRect();
  const pendingLeft = rect.right > viewRect.right - 18 || rect.left < viewRect.left + 5;
  const pendingTop = rect.top < viewRect.top + 10 || rect.bottom > viewRect.bottom - 18;
  if (pendingLeft) {
    if (nodeRect.left >= viewRect.left + 12 && rect.right - nodeRect.left + 35 <= viewport.clientWidth) {
      viewport.scrollLeft += rect.right - viewRect.right + 24;
    } else {
      viewport.scrollLeft += rect.left - viewRect.left - 20;
    }
  }
  if (pendingTop) viewport.scrollTop += rect.top - viewRect.top - 20;
}

function loadExerciseImages(panel) {
  for (const img of panel.querySelectorAll('img[data-exercise]')) {
    if (img.hasAttribute('src')) continue;
    const pair = exerciseImages[img.dataset.exercise];
    img.src = 'data:image/webp;base64,' + pair[Number(img.dataset.imageKind)];
  }
}

function navigate(route, {write = true, scroll = true, focus = false} = {}) {
  if (!isRoute(route)) route = firstRoute;
  const before = activeRoute;
  activeRoute = route;
  activeChain = pathFor(route);
  stage.toggleAttribute('data-overview', route === 'home');
  for (const [id, group] of groups) {
    const opened = activeChain.includes(id);
    group.toggleAttribute('data-visible', opened);
    const node = nodes.get(id);
    node.setAttribute('aria-expanded', String(opened));
    if (id === baseRoute(route)) node.setAttribute('aria-current', 'location');
    else node.removeAttribute('aria-current');
  }

  for (const [code, panel] of exercisePanels) {
    panel.parentElement.hidden = code !== route;
    if (code !== route) {
      for (const disclosure of panel.querySelectorAll('details[open]')) disclosure.open = false;
    } else if (route.startsWith('x')) {
      loadExerciseImages(panel);
    }
  }
  for (const link of document.querySelectorAll('.shortcuts [href^="#"]')) {
    if (link.hash.slice(1) === route) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
  renderPath();
  if (write && (before !== route || location.hash.slice(1) !== route)) history.pushState(null, '', '#' + route);
  if (scroll) {
    scrollToRoute(route);
    const img = route.startsWith('x') && exercisePanels.get(route)?.querySelector('img');
    if (img && !img.complete) img.addEventListener('load', () => {
      if (activeRoute === route) scrollToRoute(route);
    }, {once: true});
  }
  if (focus) {
    const focusTarget = route === 'home' ? viewport : nodes.get(baseRoute(route));
    if (focusTarget && viewport.contains(focusTarget)) {
      const rect = focusTarget.getBoundingClientRect();
      const viewRect = viewport.getBoundingClientRect();
      const visible = rect.left >= viewRect.left && rect.right <= viewRect.right && rect.top >= viewRect.top && rect.bottom <= viewRect.bottom;
      (visible ? focusTarget : viewport).focus({preventScroll: true});
    }
  }
}

function closeSearch() {
  results.hidden = true;
  searchLinks = [];
}

function findMatches(value) {
  const words = value.trim().split(/\s+/).map(normalize).filter(Boolean);
  if (!words.length) return [];
  return searchable
    .map(entry => {
      const score = words.reduce((sum, word) => {
        if (sum < 0) return sum;
        if (entry.short === word || entry.id.slice(1) === word) return sum + 20;
        if (entry.short.includes(word)) return sum + 9;
        if (entry.long.includes(word)) return sum + 1;
        return -1;
      }, 0);
      return {entry, score};
    }).filter(x => x.score >= 0)
    .sort((a,b) => b.score - a.score).slice(0,12).map(x => x.entry);
}

function updateSearch() {
  const value = query.value.trim();
  results.replaceChildren();
  if (!value) {
    closeSearch();
    return;
  }
  searchLinks = findMatches(value).map(({id,title,section}) => {
    const link = document.createElement('a');
    const location = document.createElement('small');
    link.href = '#' + id;
    link.append(title, location);
    location.textContent = section;
    return link;
  });
  if (searchLinks.length) results.append(...searchLinks);
  else {
    const empty = document.createElement('p');
    empty.textContent = '没有找到这个词。可以试试“换元”或节号。';
    results.append(empty);
  }
  results.hidden = false;
}

searchForm.addEventListener('submit', event => {
  event.preventDefault();
  if (searchLinks.length) searchLinks[0].click();
});
query.addEventListener('input', updateSearch);
query.addEventListener('focus', updateSearch);
searchForm.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    closeSearch();
    query.focus();
    closeSearch();
  }
  if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && searchLinks.length) {
    event.preventDefault();
    const current = searchLinks.indexOf(document.activeElement);
    const next = (current + (event.key === 'ArrowDown' ? 1 : -1) + searchLinks.length) % searchLinks.length;
    searchLinks[next].focus();
  }
});

document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (!searchForm.contains(event.target)) closeSearch();
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const target = link.hash.slice(1);
  if (!isRoute(target)) return;
  event.preventDefault();
  if (link.hasAttribute('data-node') && activeChain.includes(target)) navigate(parentRoute(target), {focus: event.detail === 0});
  else navigate(target, {focus: event.detail === 0 || results.contains(link)});
  if (results.contains(link)) closeSearch();
});

document.addEventListener('keydown', event => {
  if (event.key === '/' && !event.metaKey && !event.ctrlKey && !event.altKey
      && !event.target.closest('input,textarea,[contenteditable]')) {
    event.preventDefault();
    query.focus();
  }
});
window.addEventListener('hashchange', () => navigate(location.hash.slice(1) || firstRoute, {write: false}));

function setZoom(value, {center = true} = {}) {
  const old = zoom;
  const midpointX = viewport.scrollLeft + viewport.clientWidth / 2;
  const midpointY = viewport.scrollTop + viewport.clientHeight / 2;
  zoom = Math.min(1.60, Math.max(.29, value));
  stage.style.zoom = zoom;
  zoomReset.textContent = Math.round(zoom * 100) + '%';
  zoomOut.disabled = zoom <= .29;
  zoomIn.disabled = zoom >= 1.60;
  if (center) {
    viewport.scrollLeft = midpointX * (zoom / old) - viewport.clientWidth / 2;
    viewport.scrollTop = midpointY * (zoom / old) - viewport.clientHeight / 2;
  }
}
zoomOut.addEventListener('click', () => setZoom(zoom - .10));
zoomIn.addEventListener('click', () => setZoom(zoom + .10));
zoomReset.addEventListener('click', () => setZoom(1));
document.querySelector('#fit').addEventListener('click', () => {
  const bounds = stage.querySelector('.tree > .branch').getBoundingClientRect();
  const fit = Math.min(1, (viewport.clientWidth - 44) / (bounds.width / zoom), (viewport.clientHeight - 44) / (bounds.height / zoom));
  setZoom(fit, {center: false});
  viewport.scrollTo(0, 0);
});

viewport.addEventListener('pointerdown', event => {
  if (event.button !== 0 || event.pointerType === 'touch' || event.target.closest('a,button,summary,article')) return;
  pan = {id: event.pointerId, x: event.clientX, y: event.clientY, left: viewport.scrollLeft, top: viewport.scrollTop};
  viewport.setPointerCapture(event.pointerId);
  viewport.classList.add('panning');
});
viewport.addEventListener('pointermove', event => {
  if (!pan || pan.id !== event.pointerId) return;
  viewport.scrollLeft = pan.left + pan.x - event.clientX;
  viewport.scrollTop = pan.top + pan.y - event.clientY;
});
function stopPan(event) {
  if (pan?.id !== event.pointerId) return;
  pan = undefined;
  viewport.classList.remove('panning');
}
viewport.addEventListener('pointerup', stopPan);
viewport.addEventListener('pointercancel', stopPan);
viewport.addEventListener('lostpointercapture', stopPan);
navigate(location.hash.slice(1) || firstRoute, {write:false, scroll:Boolean(location.hash)});
