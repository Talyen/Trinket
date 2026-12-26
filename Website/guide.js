const finder = document.querySelector(".finder");
const input = finder.querySelector("input");
const matches = finder.querySelector("#matches");
const language = document.documentElement.lang;
const normalize = text => text.toLocaleLowerCase(language).normalize("NFKC");
const indexURL = document.currentScript.dataset.index;

fetch(indexURL).then(response => {
  if (!response.ok) throw new Error("Index unavailable");
  return response.json();
}).then(entries => {
  finder.hidden = false;
  function search() {
    const query = normalize(input.value.trim());
    matches.replaceChildren();
    if (!query) return;
    const results = entries.filter(([name, , category]) => normalize(name + " " + category).includes(query));
    results.sort(([a], [b]) => Number(normalize(b).startsWith(query)) - Number(normalize(a).startsWith(query)));
    for (const [name, href, category] of results.slice(0, 30)) {
      const link = document.createElement("a");
      link.textContent = category ? name + " · " + category : name;
      link.href = href;
      matches.append(link);
    }
    if (!results.length) matches.textContent = matches.dataset.empty;
  }
  input.addEventListener("focus", search);
  input.addEventListener("input", search);
  input.addEventListener("keydown", event => {
    if (event.key === "Enter") matches.querySelector("a")?.click();
    if (event.key === "ArrowDown") matches.querySelector("a")?.focus();
  });
  finder.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      input.focus();
      matches.replaceChildren();
    }
  });
  matches.addEventListener("click", () => {
    input.value = "";
    matches.replaceChildren();
  });
  finder.addEventListener("focusout", event => {
    if (!finder.contains(event.relatedTarget)) matches.replaceChildren();
  });
}).catch(() => { finder.hidden = true; });
