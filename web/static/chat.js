import { element, externalLink, renderMarkdown, webURL } from "./markdown.js";

import { request, requestId, executionView } from "./api.js";
import { loadPosts, setupManagement } from "./knowledge.js";

const $ = id => document.getElementById(id);
const storageKey = "jobpilot.conversations.v1";
const mobile = matchMedia("(max-width: 800px)");
let noticeTimer;
let statsVersion = 0;
let view = "chat";
const makeChat = () => ({ key: crypto.randomUUID?.() || String(Date.now()), session: null, turns: [], draft: "" });

function restore() {
  try {
    const data = JSON.parse(sessionStorage.getItem(storageKey));
    if (data?.chats?.length && data.chats.every(chat =>
      typeof chat.key === "string" && Array.isArray(chat.turns)) &&
      data.chats.some(chat => chat.key === data.active)) return data;
  } catch { /* Open a new workspace if the saved tab data is unavailable. */ }
  const chat = makeChat();
  return { active: chat.key, chats: [chat] };
}

const state = restore();
const active = () => state.chats.find(chat => chat.key === state.active);
const pending = new Set();
for (const chat of state.chats) {
  for (const turn of chat.turns) {
    if (turn.answer === undefined && !turn.error) turn.error = "页面已重新载入，未收到这次请求的结果。";
  }
}

function notify(text) {
  clearTimeout(noticeTimer);
  $("notice").textContent = text;
  noticeTimer = setTimeout(() => { $("notice").textContent = ""; }, 3600);
}

function save() {
  try { sessionStorage.setItem(storageKey, JSON.stringify(state)); }
  catch { notify("浏览器暂时无法保存记录，刷新可能丢失本页对话。"); }
}

function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", "/static/icons.svg#" + name);
  svg.append(use);
  return svg;
}

async function refreshStats() {
  const version = ++statsVersion;
  $("refresh").disabled = true;
  $("stat-status").textContent = "正在读取统计…";
  try {
    const counts = await request("/api/stats", { cache: "no-store" });
    if (version !== statsVersion) return;
    const fields = { posts: "帖子数量", chunks: "文本块数量", vectors: "向量数量" };
    if (Object.values(fields).some(key => !Number.isSafeInteger(counts[key]) || counts[key] < 0))
      throw new Error("统计数据格式异常");
    for (const [id, key] of Object.entries(fields)) $(id).textContent = counts[key].toLocaleString("zh-CN");
    $("library-counts").textContent = counts["帖子数量"] + " 篇帖子 · " + counts["文本块数量"] + " 个文本块 · " + counts["向量数量"] + " 个向量";
    $("stat-status").textContent = "";
  } catch {
    if (version !== statsVersion) return;
    for (const id of ["posts", "chunks", "vectors"]) $(id).textContent = "—";
    $("library-counts").textContent = "知识库统计暂不可用";
    $("stat-status").textContent = "统计暂不可用，可点击刷新重试。";
  } finally {
    if (version === statsVersion) $("refresh").disabled = false;
  }
}

function renderNav() {
  const buttons = state.chats.map(chat => {
    const title = chat.turns[0]?.question || "新对话";
    const button = element("button", undefined, "thread");
    button.append(icon("chat"), element("span", title));
    button.title = title;
    if (chat === active() && view === "chat") button.setAttribute("aria-current", "page");
    button.onclick = () => activate(chat);
    return button;
  });
  $("chats").replaceChildren(...buttons);
}

function drawer(open, restoreFocus = true) {
  const wasOpen = document.body.classList.contains("nav-open");
  open = mobile.matches && open;
  document.body.classList.toggle("nav-open", open);
  document.querySelector("main").inert = open;
  $("scrim").hidden = !open;
  $("open-nav").setAttribute("aria-expanded", String(open));
  if (open) $("close-nav").focus();
  else if (wasOpen && restoreFocus && mobile.matches) $("open-nav").focus();
}

function activate(chat) {
  if (view !== "chat") location.hash = "chat";
  active().draft = $("question").value;
  state.active = chat.key;
  drawer(false, false);
  $("question").value = chat.draft || "";
  render();
  save();
  $("scroll-area").scrollTop = $("scroll-area").scrollHeight;
  if (!mobile.matches) $("question").focus();
  else $("open-nav").focus();
}

function newChat() {
  let chat = state.chats.find(item => !item.turns.length && !item.draft.trim());
  if (!chat) {
    chat = makeChat();
    state.chats.unshift(chat);
  }
  activate(chat);
}

function showReferences(turn) {
  const details = element("details", undefined, "sources");
  const posts = new Map();
  for (const ref of turn.references) {
    const link = webURL(ref["来源"], true);
    const key = link?.split(/[?#]/)[0].replace(/\/$/, "") ??
      (ref.post_id != null ? "post-" + ref.post_id : "ref-" + ref["编号"]);
    if (!posts.has(key)) posts.set(key, { title: ref["标题"], link, excerpts: new Map() });
    const excerpts = posts.get(key).excerpts;
    const content = ref["正文"];
    if (!excerpts.has(content)) excerpts.set(content, []);
    excerpts.get(content).push("[" + ref["编号"] + "]");
  }
  details.append(element("summary", "参考资料（" + posts.size + " 篇 · " + turn.references.length + " 条引用）"));
  for (const post of posts.values()) {
    const block = element("article", undefined, "source");
    block.append(element("strong", post.title));
    for (const [content, ids] of post.excerpts) block.append(element("p", ids.join("") + " " + content));
    if (post.link) block.append(externalLink("查看牛客网原文 ↗", post.link));
    details.append(block);
  }
  return details;
}

function action(label, name, onClick) {
  const btn = element("button", undefined, "quiet");
  btn.append(icon(name), label);
  btn.onclick = onClick;
  return btn;
}

async function copyAnswer(text, button) {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      notify("回答已复制");
      return;
    } catch { /* Fall back when clipboard permission is unavailable. */ }
  }
  const field = element("textarea");
  field.value = text;
  field.readOnly = true;
  button.after(field);
  try {
    field.select();
    if (!document.execCommand("copy")) throw new Error();
    notify("回答已复制");
  } catch { notify("复制失败，请选中回答后手动复制。"); }
  finally {
    field.remove();
    button.focus({ preventScroll: true });
  }
}

function renderTurn(chat, turn) {
  const article = element("article", undefined, "turn");
  article.append(element("div", turn.question, "question"));
  const reply = element("div", undefined, "reply");
  const author = element("div", undefined, "author");
  const mark = element("img");
  mark.src = "/static/mark.svg";
  mark.alt = "";
  author.append(mark, "JobPilot");
  const steps = element("div", undefined, "turn-steps");
  if (turn.steps?.length) steps.append(executionView(turn.steps, turn.answer === undefined));
  reply.append(author, steps);
  if (turn.error) {
    const error = element("p", turn.error, "error");
    error.setAttribute("role", "alert");
    reply.append(error);
    if (!chat.expired && turn === chat.turns.at(-1)) {
      reply.append(action("重试", "refresh", () => send(chat, turn.question, turn)));
    } else if (chat.expired && turn === chat.turns.at(-1)) {
      reply.append(action("开启新对话", "plus", newChat));
    }
  } else if (turn.answer === undefined) {
    const status = element("p", "正在等待 Agent 回答…", "pending");
    status.setAttribute("role", "status");
    reply.append(status);
  } else {
    reply.append(renderMarkdown(turn.answer || "Agent 本次未返回正文。"));
    if (turn.references?.length) reply.append(showReferences(turn));
    if (turn.invalid?.length) reply.append(element("p", "未找到对应来源的引用：" + turn.invalid.map(id => "[" + id + "]").join(" "), "invalid"));
    if (turn.answer) reply.append(action("复制回答", "copy", e => copyAnswer(turn.answer, e.currentTarget)));
  }
  article.append(reply);
  return article;
}

function updateButtons() {
  const chat = active();
  $("send").disabled = pending.has(chat.key) || chat.expired || !$("question").value.trim();
  $("question").disabled = Boolean(chat.expired);
  $("question").placeholder = chat.expired ? "会话已失效，请开启新对话" : "输入你的求职问题…";
  $("clear").disabled = pending.has(chat.key);
  $("clear").hidden = view !== "chat" || !chat.turns.length;
}

function render() {
  const chat = active();
  renderNav();
  $("welcome").hidden = Boolean(chat.turns.length);
  $("messages").hidden = !chat.turns.length;
  $("messages").replaceChildren(...chat.turns.map(turn => renderTurn(chat, turn)));
  updateButtons();
}

async function send(chat, question, retry) {
  if (!question || chat.expired || pending.has(chat.key)) return;
  const turn = retry || { question };
  if (!retry) {
    chat.turns.push(turn);
    $("question").value = "";
    chat.draft = "";
  }
  delete turn.error;
  delete turn.steps;
  pending.add(chat.key);
  $("reply-status").textContent = "";
  render();
  save();
  const scroll = $("scroll-area");
  scroll.scrollTop = scroll.scrollHeight;
  const executionId = requestId();
  let watching = true;
  let timer;
  async function pollSteps() {
    try {
      const data = await request("/api/executions/" + executionId, {cache:"no-store"});
      if (watching && data.steps.length && JSON.stringify(data.steps) !== JSON.stringify(turn.steps)) {
        turn.steps = data.steps;
        if (chat === active()) {
          const box = $("messages").querySelector(".turn:last-child .turn-steps");
          if (box) box.replaceChildren(executionView(turn.steps, box.firstChild?.open ?? true));
        }
      }
    } catch { /* The final chat response also carries the complete trace. */ }
    if (watching) timer = setTimeout(pollSteps, 650);
  }
  timer = setTimeout(pollSteps, 300);
  try {
    const result = await request("/api/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, session_id: chat.session, execution_id: executionId })
    });
    if (typeof result.answer !== "string" || !result.session_id) throw new Error("未能读取 Agent 的回答，请重试。");
    chat.session = result.session_id;
    turn.answer = result.answer;
    turn.references = result.references;
    turn.invalid = result.invalid_citations;
    turn.steps = result.steps;
    if (view === "library") loadPosts();
    refreshStats();
  } catch (error) {
    turn.error = error.message;
    if (error.steps) turn.steps = error.steps;
    if (chat.session && error.status === 404) chat.expired = true;
  } finally {
    watching = false;
    clearTimeout(timer);
    pending.delete(chat.key);
    save();
    if (chat === active()) {
      const nearBottom = scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 96;
      render();
      if (!turn.error) $("reply-status").textContent = "JobPilot 已回答，可在对话内容中阅读。";
      if (nearBottom && view === "chat") $("messages").lastElementChild?.scrollIntoView({ block: "start" });
    }
  }
}

$("composer").onsubmit = event => {
  event.preventDefault();
  send(active(), $("question").value.trim());
};
$("question").addEventListener("input", () => {
  active().draft = $("question").value;
  save();
  updateButtons();
});
$("question").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
    event.preventDefault();
    $("composer").requestSubmit();
  }
});
document.querySelectorAll("[data-prompt]").forEach(button => {
  button.onclick = () => {
    $("question").value = button.dataset.prompt;
    $("question").dispatchEvent(new Event("input"));
    $("question").focus();
  };
});
$("new-chat").onclick = newChat;
$("open-nav").onclick = () => drawer(true);
$("close-nav").onclick = $("scrim").onclick = () => drawer(false);
mobile.addEventListener("change", () => drawer(false));
document.addEventListener("keydown", event => {
  if (!document.body.classList.contains("nav-open")) return;
  if (event.key === "Escape") drawer(false);
  if (event.key === "Tab") {
    const focusable = [...$("sidebar").querySelectorAll("button:not(:disabled),a[href]")];
    const first = focusable[0], last = focusable.at(-1);
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }
});
$("refresh").onclick = refreshStats;
$("clear").onclick = () => {
  $("confirm-clear").returnValue = "";
  $("confirm-clear").showModal();
};
$("confirm-clear").addEventListener("close", async () => {
  if ($("confirm-clear").returnValue !== "clear") return;
  const chat = active();
  pending.add(chat.key);
  updateButtons();
  try {
    if (chat.session) await request("/api/sessions/" + encodeURIComponent(chat.session), { method: "DELETE" });
    Object.assign(chat, { turns: [], draft: "", session: null, expired: false });
    if (chat === active()) $("question").value = "";
    save();
    notify("对话记录和记忆已清空");
  } catch (error) { notify(error.message); }
  finally {
    pending.delete(chat.key);
    render();
    if (chat === active()) $("question").focus();
  }
});

function themeIcon() {
  const dark = document.documentElement.dataset.theme === "dark";
  const label = dark ? "切换为浅色模式" : "切换为深色模式";
  $("theme").replaceChildren(icon(dark ? "sun" : "moon"));
  $("theme").title = label;
  $("theme").setAttribute("aria-label", label);
}
$("theme").onclick = () => {
  const mode = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = mode;
  try { localStorage.setItem("jobpilot.theme", mode); } catch { /* Tab-only preference. */ }
  themeIcon();
};
document.addEventListener("themechange", themeIcon);
function switchView(focus = true) {
  const routes = {library:"面经知识库", collect:"数据采集", chat:"智能对话"};
  const hash = location.hash.slice(1);
  view = Object.hasOwn(routes, hash) ? hash : "chat";
  drawer(false, false);
  $("management").hidden = view === "chat";
  $("library-view").hidden = view !== "library";
  $("collect-view").hidden = view !== "collect";
  $("scroll-area").hidden = view !== "chat";
  document.querySelector("footer").hidden = view !== "chat";
  document.querySelector(".crumb strong").textContent = routes[view];
  for (const link of document.querySelectorAll(".workspace-nav a")) {
    if (link.hash === "#" + view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (view === "library") { loadPosts(); refreshStats(); }
  renderNav();
  updateButtons();
  $("management").scrollTop = 0;
  if (focus) {
    const target = view === "chat" ? (mobile.matches ? $("open-nav") : $("question")) : $(view + "-title");
    target.focus();
  }
}

setupManagement(() => {
  refreshStats();
  if (view === "library") loadPosts();
});
window.addEventListener("hashchange", () => switchView());
document.querySelectorAll(".workspace-nav a").forEach(link => {
  link.addEventListener("click", () => drawer(false));
});
switchView(false);
themeIcon();
$("question").value = active().draft || "";
render();
$("scroll-area").scrollTop = $("scroll-area").scrollHeight;
refreshStats();
