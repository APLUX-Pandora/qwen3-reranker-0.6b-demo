"use strict";

const byId = (id) => document.getElementById(id);

const rerankExamples = [
  ["Chinese query, English documents", "怎样让正在运行的推理马上停下来？", [
    "Cancel an inference request", "Save a local copy", "Resume a conversation", "Language settings",
    "Keyboard shortcuts", "Clear a conversation", "Help and examples", "Check train departures",
  ]],
  ["Paraphrased query", "推理跑到一半不想要了，怎么叫停？", [
    "Cancel an inference request", "Clear a conversation", "查看诊断日志", "安装更新",
    "Keyboard shortcuts", "深色外观",
  ]],
  ["Relevant and irrelevant mixed", "Why is it hotter in summer than in winter?", [
    "Why Earth has seasons", "Summer heat", "月相变化", "马拉松距离", "Store fresh herbs",
    "Keep an emergency kit", "Check train departures",
  ]],
  ["Renew a library book", "这本书还没看完，怎么晚几天再还？", [
    "图书馆续借", "音乐会电子票", "办公室访客登记", "办理宠物登记", "Check train departures",
    "Find the parcel locker",
  ]],
  ["Whole library", "How do I keep herbs fresh in the fridge?", null],
];

let documents = [];
let limit = 200;
let busy = true;

function libraryEntry({ title, text }, id, checked) {
  const row = document.createElement("div");
  row.className = "doc";
  const box = document.createElement("input");
  box.type = "checkbox";
  box.value = String(id);
  box.checked = checked;
  box.setAttribute("aria-label", "Rank " + title);
  box.addEventListener("change", updateSelection);
  const item = document.createElement("details");
  const heading = document.createElement("summary");
  const body = document.createElement("p");
  heading.textContent = title;
  body.textContent = text;
  item.append(heading, body);
  row.append(box, item);
  return row;
}

function checkboxes() {
  return Array.from(byId("library").querySelectorAll('input[type="checkbox"]'));
}

function updateSelection() {
  const selected = checkboxes().filter((box) => box.checked).length;
  byId("library-status").textContent =
    `${selected} of ${documents.length} documents selected for ranking (library limit ${limit}).`;
}

function registerExamples(container, examples, onSelect) {
  for (const [label, ...values] of examples) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "example";
    button.textContent = label;
    button.disabled = true;
    button.addEventListener("click", () => onSelect(...values));
    container.append(button);
  }
}

function clearResults() {
  byId("rerank-error").hidden = true;
  byId("results-status").hidden = true;
  byId("results").replaceChildren();
}

// An example only fills the query and document selection; select Rerank to run it.
registerExamples(byId("query-examples"), rerankExamples, (query, titles) => {
  byId("query").value = query;
  checkboxes().forEach((box) => {
    box.checked = titles === null || titles.includes(documents[Number(box.value)].title);
  });
  updateSelection();
  clearResults();
});

byId("select-all").addEventListener("click", () => {
  checkboxes().forEach((box) => { box.checked = true; });
  updateSelection();
});
byId("select-none").addEventListener("click", () => {
  checkboxes().forEach((box) => { box.checked = false; });
  updateSelection();
});

function renderResults(results, scored) {
  const rows = results.map(({ rank, title, snippet, score }) => {
    const item = document.createElement("li");
    item.className = "match";
    const heading = document.createElement("div");
    heading.className = "score-heading";
    const titleNode = document.createElement("h3");
    titleNode.textContent = `#${rank} · ${title}`;
    const value = document.createElement("output");
    value.textContent = score.toFixed(3);
    heading.append(titleNode, value);
    const original = document.createElement("p");
    original.textContent = snippet;
    const meter = document.createElement("meter");
    meter.min = 0;
    meter.max = 1;
    meter.value = score;
    meter.setAttribute("aria-label", "Relevance score");
    item.append(heading, original, meter);
    return item;
  });
  byId("results").replaceChildren(...rows);
  const status = byId("results-status");
  status.textContent = results.length === scored
    ? `${scored} documents ranked by relevance.`
    : `Top ${results.length} of ${scored} documents ranked by relevance.`;
  status.hidden = false;
}

function showTiming(timing) {
  byId("score-time").textContent = timing.score_ms.toFixed(2) + " ms";
  byId("scored").textContent = String(timing.documents);
  byId("average-time").textContent = timing.average_ms.toFixed(2) + " ms";
  byId("input-tokens").textContent = String(timing.input_tokens);
}

const rerankForm = byId("rerank-form");
rerankForm.addEventListener("submit", (event) => {
  event.preventDefault();
  clearResults();
  runOperation(rerankForm, byId("rerank-error"), "/api/rerank", () => {
    const ids = checkboxes().filter((box) => box.checked).map((box) => Number(box.value));
    if (!byId("query").value.trim()) throw new Error("Enter a query.");
    if (!ids.length) throw new Error("Select at least one document.");
    const payload = { query: byId("query").value, instruction: byId("instruction").value, documents: ids };
    const topN = byId("top-n").value.trim();
    if (topN) {
      if (!/^[1-9][0-9]*$/.test(topN)) throw new Error("Top N must be a whole number of 1 or more.");
      payload.top_n = Number(topN);
    }
    return payload;
  }, ({ results, timing }) => {
    renderResults(results, timing.documents);
    showTiming(timing);
  });
});

const documentForm = byId("document-form");
documentForm.addEventListener("submit", (event) => {
  event.preventDefault();
  runOperation(documentForm, byId("document-error"), "/api/documents", async () => {
    const pasted = byId("document-body").value;
    const file = byId("document-file").files[0];
    let title = byId("document-title").value.trim();
    if (!file) return { title, text: pasted };
    if (pasted.trim()) throw new Error("Paste text or upload a file.");
    if (!/\.txt$/i.test(file.name)) throw new Error("Choose a .txt file.");
    if (file.size > 128 * 1024) throw new Error("The file must be 128 KiB or smaller.");
    let text;
    try {
      text = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
    } catch {
      throw new Error("Could not read the file. Upload a UTF-8 .txt file.");
    }
    title = title || Array.from(file.name.slice(0, -4)).slice(0, 80).join("");
    return { title, text };
  }, ({ id, document: added, count }) => {
    documents[id] = added;
    byId("library").prepend(libraryEntry(added, id, true));
    byId("library").scrollTop = 0;
    documentForm.reset();
    documentForm.dataset.full = String(count >= limit);
    updateSelection();
  });
});

function setBusy(value) {
  busy = value;
  document.querySelectorAll(".example, .primary, .link").forEach((button) => { button.disabled = value; });
  if (documentForm.dataset.full === "true") documentForm.querySelector("button").disabled = true;
}

async function readJson(path, options) {
  let response, result;
  try {
    response = await fetch(path, options);
    result = await response.json();
  } catch {
    throw new Error("Request failed. Try again.");
  }
  if (!response.ok) throw new Error(result.error || "Request failed. Try again.");
  return result;
}

async function runOperation(form, error, path, payload, onSuccess) {
  if (busy) return;
  setBusy(true);
  form.setAttribute("aria-busy", "true");
  error.hidden = true;
  try {
    const value = typeof payload === "function" ? await payload() : payload;
    const result = await readJson(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(value),
    });
    onSuccess(result);
  } catch (problem) {
    error.textContent = problem.message;
    error.hidden = false;
  } finally {
    form.removeAttribute("aria-busy");
    setBusy(false);
  }
}

async function start() {
  try {
    const data = await readJson("/api/library");
    byId("chip").textContent = data.chip;
    byId("indicator").classList.add("ready");
    byId("model-status").textContent = "Model loaded";
    byId("load-time").textContent = data.load_s === null ? "API already running" : data.load_s.toFixed(2) + " s";
    byId("first-rerank").textContent = data.first_rerank_ms.toFixed(2) + " ms";
    byId("max-input").textContent = data.max_input_tokens + " tokens";
    byId("default-instruction").textContent = data.default_instruction;
    documents = data.documents;
    limit = data.limit;
    byId("library").replaceChildren(...documents.map((doc, id) => libraryEntry(doc, id, true)));
    documentForm.dataset.full = String(documents.length >= limit);
    updateSelection();
    setBusy(false);
  } catch {
    byId("model-status").textContent = "Could not load model status. Refresh the page.";
  }
}

start();
