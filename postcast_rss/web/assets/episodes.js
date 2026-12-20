const locationUrl = new URL(location.href);
const slug = locationUrl.searchParams.get("podcast");
const page = Number(locationUrl.searchParams.get("page") ?? 1);
const pageSize = 20;
const title = document.querySelector("#podcast-title");
const author = document.querySelector("#episode-author");
const count = document.querySelector("#episode-count");
const list = document.querySelector("#episodes");
const template = document.querySelector("#episode");
const state = document.querySelector("#episode-state");
const message = document.querySelector("#episode-message");
const retry = document.querySelector("#episode-retry");
const first = document.querySelector("#first-page");
const download = document.querySelector("#download");
const pagination = document.querySelector("#episode-pagination");
const previous = document.querySelector("#previous-page");
const next = document.querySelector("#next-page");
const pageCount = document.querySelector("#page-count");
const dateFormat = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "Europe/Rome" });

function showMessage(text) {
  message.textContent = text;
  state.hidden = false;
}

function pageUrl(number) {
  const url = new URL(locationUrl);
  url.searchParams.set("page", number);
  return url.href;
}

function episodeRow(episode) {
  const row = template.content.cloneNode(true);
  const link = row.querySelector("a");
  link.textContent = episode.title;
  link.href = episode.share_url;
  const time = row.querySelector("time");
  time.dateTime = episode.date;
  time.textContent = dateFormat.format(new Date(episode.date));
  row.querySelector(".episode-duration").textContent = episode.duration;
  return row;
}

function renderPage(data, apiUrl) {
  const { items, total } = data;
  if (total === 0) {
    showMessage("No episodes are available for this podcast.");
    return;
  }
  if (items.length === 0) {
    showMessage("There are no episodes on this page.");
    first.href = pageUrl(1);
    first.hidden = false;
    return;
  }

  const podcast = items[0].parent;
  title.textContent = podcast.title;
  document.title = `${podcast.title} · Postcast RSS`;
  author.textContent = podcast.author.trim();
  author.hidden = !author.textContent;

  download.href = apiUrl.href;
  download.download = `${slug}-episodes.json`;
  download.hidden = false;

  const start = (data.page - 1) * data.page_size + 1;
  count.textContent = `${start}–${start + items.length - 1} of ${total} ${total === 1 ? "episode" : "episodes"}`;
  list.replaceChildren(...items.map(episodeRow));
  list.hidden = false;
  state.hidden = true;

  const totalPages = Math.ceil(total / data.page_size);
  if (totalPages > 1) {
    pageCount.textContent = `Page ${data.page} of ${totalPages}`;
    previous.href = pageUrl(data.page - 1);
    previous.hidden = data.page <= 1;
    next.href = pageUrl(data.page + 1);
    next.hidden = data.page >= totalPages;
    pagination.hidden = false;
  }
}

async function loadEpisodes() {
  if (!slug || slug === "." || slug === "..") {
    showMessage("Choose a podcast from the catalog to see its episodes.");
    return;
  }
  if (!Number.isSafeInteger(page) || page < 1) {
    showMessage("This page number is invalid.");
    first.href = pageUrl(1);
    first.hidden = false;
    return;
  }

  const apiUrl = new URL(encodeURIComponent(slug), new URL("../../podcasts/", locationUrl));
  const pagedUrl = new URL(apiUrl);
  pagedUrl.searchParams.set("page", page);
  pagedUrl.searchParams.set("page_size", pageSize);
  retry.hidden = true;
  showMessage("Loading episodes…");

  try {
    const response = await fetch(pagedUrl);
    const data = await response.json();
    if (response.status === 404 && data.detail === "Podcast not found") {
      showMessage("This podcast is not available in the catalog.");
    } else if (response.ok && Array.isArray(data.items)) {
      renderPage(data, apiUrl);
    } else {
      throw new Error("Unexpected episodes response");
    }
  } catch {
    showMessage("Couldn’t load the episodes.");
    retry.hidden = false;
  }
}

retry.addEventListener("click", loadEpisodes);
loadEpisodes();
