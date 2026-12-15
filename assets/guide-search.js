(() => {
  "use strict";
  const input = document.getElementById("guide-search");
  const results = document.getElementById("guide-search-results");
  const status = document.getElementById("guide-search-status");
  if (!input || !results || !status) return;
  const links = new Map();
  document.querySelectorAll("main a[href^='/']").forEach(a => {
    const href = a.getAttribute("href");
    if (!/^\/[a-z0-9/-]+\/$/.test(href)) return;
    const card = a.closest("article");
    const title = (card?.querySelector("h2")?.textContent || a.textContent).trim();
    if (!title || /^(read guide|read solution)$/i.test(title)) return;
    const text = (title + " " + href + " " + (card?.textContent || "")).toLowerCase();
    if (!links.has(href)) links.set(href, {title, text});
  });
  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    results.replaceChildren();
    if (!query) { status.textContent = ""; return; }
    const words = query.split(/\s+/);
    const matches = [...links].filter(([,item]) => words.every(w => item.text.includes(w)));
    status.textContent = matches.length + " matching guides on this page";
    matches.slice(0,30).forEach(([href,item]) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = href;
      a.textContent = item.title;
      li.append(a);
      results.append(li);
    });
  });
})();