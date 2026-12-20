const catalogUrl = new URL("../podcasts/", location.href);
const filters = document.querySelector("#filters");
const search = document.querySelector("#query");
const facets = [
  { select: document.querySelector("#author"), values: podcast => podcast.author.split(",") },
  {
    select: document.querySelector("#cadence"),
    values: podcast => [podcast.meta.cyclicality],
    format: cadenceLabel,
  },
  {
    select: document.querySelector("#access"),
    values: podcast => [podcast.access_level],
    format: accessLabel,
  },
];
const reset = document.querySelector("#reset");
const state = document.querySelector("#catalog-state");
const message = document.querySelector("#catalog-message");
const retry = document.querySelector("#retry");
const resultsCount = document.querySelector("#results-count");
const grid = document.querySelector("#podcasts");
const cardTemplate = document.querySelector("#podcast-card");
const copyStatus = document.querySelector("#copy-status");
const copyDialog = document.querySelector("#copy-dialog");
const feedInput = document.querySelector("#feed-url");
const collator = new Intl.Collator("it", { sensitivity: "base", numeric: true });
const feedbackTimers = new WeakMap();
const entityDecoder = document.createElement("textarea");
const accessLabels = new Map([
  ["all", "Everyone"],
  ["registered", "Registered users"],
  ["subscriber", "Subscribers"],
]);
let podcasts = [];

function normalize(text) {
  return text.trim().normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}

function cadenceLabel(cadence) {
  return cadence.replaceAll("-", " ").replace(/\b(lune|marte|mercole|giove|vener)di\b/g, "$1dì");
}

function accessLabel(access) {
  return accessLabels.get(normalize(access)) ?? access;
}

function decodeCharacterReferences(text) {
  return text.replace(/&(?:#\d+|#x[\da-f]+|[a-z][\da-z]+);/gi, reference => {
    entityDecoder.innerHTML = reference;
    return entityDecoder.value;
  });
}

function populateFilters() {
  for (const { select, values, format = value => value } of facets) {
    const options = new Map();
    for (const podcast of podcasts) {
      for (const value of values(podcast)) {
        const key = normalize(value);
        if (key && !options.has(key)) options.set(key, format(value.trim()));
      }
    }
    const sorted = [...options].sort(([, a], [, b]) => collator.compare(a, b));
    select.append(...sorted.map(([key, label]) => new Option(label, key)));
  }
}

function renderCatalog() {
  const terms = normalize(search.value).split(/\s+/).filter(Boolean);
  const active = facets.filter(({ select }) => select.value);
  const visible = podcasts.filter(podcast => {
    if (!active.every(({ select, values }) => values(podcast).some(value => normalize(value) === select.value))) {
      return false;
    }
    const text = normalize(`${podcast.title} ${podcast.author} ${podcast.description}`);
    return terms.every(term => text.includes(term));
  });

  grid.replaceChildren(...visible.map(createCard));
  const noun = podcasts.length === 1 ? "podcast" : "podcasts";
  resultsCount.textContent = visible.length === podcasts.length
    ? `${podcasts.length} ${noun}`
    : `${visible.length} of ${podcasts.length} ${noun}`;
  reset.hidden = !terms.length && !active.length;
  state.hidden = visible.length > 0;
  message.textContent = podcasts.length
    ? "No podcasts match these filters."
    : "No podcasts are available in the catalog yet.";
}

function createCard(podcast) {
  const card = cardTemplate.content.cloneNode(true);
  card.querySelector(".podcast-title").textContent = podcast.title;
  card.querySelector(".podcast-author").textContent = podcast.author.trim() || "Author not listed";
  card.querySelector(".podcast-description").textContent = podcast.description.trim();

  const image = card.querySelector("img");
  if (podcast.image) {
    image.addEventListener("error", () => image.remove(), { once: true });
    image.src = podcast.image;
  } else {
    image.remove();
  }

  const details = [cadenceLabel(podcast.meta.cyclicality.trim()), accessLabel(podcast.access_level.trim())];
  if (Number.isInteger(podcast.count)) {
    details.push(`${podcast.count} ${podcast.count === 1 ? "episode" : "episodes"}`);
  }
  const metadata = card.querySelector(".podcast-meta");
  for (const detail of details.filter(Boolean)) {
    const item = document.createElement("li");
    item.textContent = detail;
    metadata.append(item);
  }

  const episodesPage = new URL("episodes/", location.href);
  episodesPage.searchParams.set("podcast", podcast.slug);
  const browse = card.querySelector(".browse-episodes");
  browse.href = episodesPage.href;
  browse.setAttribute("aria-label", `Browse episodes for ${podcast.title}`);

  const slug = encodeURIComponent(podcast.slug);
  bindCopy(card.querySelector(".copy-latest"), podcast.title, `${slug}/rss`);
  bindCopy(card.querySelector(".copy-archive"), podcast.title, `${slug}/rss?complete=true`);
  return card;
}

function bindCopy(button, title, path) {
  const label = button.querySelector("span");
  const original = label.textContent;
  const url = new URL(path, catalogUrl).href;
  button.setAttribute("aria-label", `${original} for ${title}`);
  button.addEventListener("click", async () => {
    if (await copyLink(url)) {
      copyStatus.textContent = `RSS link copied for ${title}.`;
      label.textContent = "Copied!";
      clearTimeout(feedbackTimers.get(button));
      feedbackTimers.set(button, setTimeout(() => { label.textContent = original; }, 1800));
    } else {
      feedInput.value = url;
      copyDialog.showModal();
      feedInput.focus();
      feedInput.select();
    }
  });
}

async function copyLink(url) {
  if (navigator.clipboard) {
    try {
      await navigator.clipboard.writeText(url);
      return true;
    } catch {
      // Clipboard access may be disabled even on HTTPS.
    }
  }

  const previousFocus = document.activeElement;
  const buffer = document.createElement("textarea");
  buffer.className = "visually-hidden";
  buffer.value = url;
  buffer.readOnly = true;
  document.body.append(buffer);
  buffer.select();
  try {
    return document.execCommand("copy");
  } catch {
    return false;
  } finally {
    buffer.remove();
    previousFocus?.focus({ preventScroll: true });
  }
}

async function loadCatalog() {
  state.hidden = false;
  message.textContent = "Loading podcasts…";
  retry.hidden = true;

  try {
    const response = await fetch(catalogUrl);
    const data = await response.json();
    if (response.status === 404 && data.detail === "No podcasts found") {
      podcasts = [];
    } else if (response.ok && Array.isArray(data)) {
      for (const podcast of data) podcast.description = decodeCharacterReferences(podcast.description);
      podcasts = data.sort((a, b) => collator.compare(a.title, b.title));
    } else {
      throw new Error("Unexpected catalog response");
    }
    populateFilters();
    renderCatalog();
    filters.querySelector("fieldset").disabled = podcasts.length === 0;
  } catch {
    state.hidden = false;
    message.textContent = "Couldn’t load the podcast catalog.";
    retry.hidden = false;
  }
}

filters.addEventListener("submit", event => event.preventDefault());
search.addEventListener("input", renderCatalog);
for (const { select } of facets) select.addEventListener("change", renderCatalog);
reset.addEventListener("click", () => {
  filters.reset();
  renderCatalog();
  search.focus();
});
retry.addEventListener("click", loadCatalog);
loadCatalog();
