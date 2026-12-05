import { request, requestId, executionView } from "./api.js";
import { element, externalLink, webURL } from "./markdown.js";

const $ = id => document.getElementById(id);
let page = 1, query = "", listVersion = 0, detailVersion = 0;
let polling = false, locked = false;
let lastJob;
try { lastJob = JSON.parse(sessionStorage.getItem("jobpilot.collection")); } catch { /* Optional tab storage. */ }

function remember(job) {
  lastJob = job;
  try { sessionStorage.setItem("jobpilot.collection", JSON.stringify(job)); } catch { /* Still available in this tab. */ }
}

function setLocked(value) {
  locked = value;
  for (const id of ["collect-submit", "collect-term", "collect-limit"]) $(id).disabled = value;
}

async function openPost(id) {
  const version = ++detailVersion;
  $("post-title").textContent = "正在读取帖子…";
  $("post-meta").replaceChildren();
  $("post-body").textContent = "";
  $("post-detail").showModal();
  try {
    const post = await request("/api/posts/" + id);
    if (version !== detailVersion) return;
    $("post-title").textContent = post.title || "无标题";
    $("post-body").textContent = post.content;
    if (post.imported_at) $("post-meta").append("入库于 " + post.imported_at.slice(0,10));
    const link = webURL(post.url, true);
    if (link) $("post-meta").append(externalLink("查看牛客网原文 ↗", link));
  } catch (error) {
    if (version === detailVersion) $("post-title").textContent = error.message;
  }
}

export async function loadPosts(target = page) {
  const version = ++listVersion;
  $("list-status").textContent = "正在读取帖子…";
  $("post-list").replaceChildren();
  $("pagination").hidden = true;
  try {
    const data = await request("/api/posts?" + new URLSearchParams({q: query, page: target}));
    if (version !== listVersion) return;
    page = data.page;
    for (const post of data.items) {
      const row = element("button", undefined, "post-row");
      row.append(element("strong", post.title || "无标题"));
      if (post.imported_at) {
        const date = post.imported_at.slice(0,10);
        const time = element("time", date + " 入库");
        time.dateTime = date;
        row.append(time);
      }
      row.append(element("span", post.excerpt, "excerpt"));
      row.onclick = () => openPost(post.id);
      $("post-list").append(row);
    }
    $("list-status").textContent = data.total ? (query ? "匹配 " : "共 ") + data.total + " 篇帖子" :
      (query ? "没有匹配的帖子，请更换关键词。" : "还没有帖子，可以从采集面经开始。");
    $("page-number").textContent = page + " / " + data.pages;
    $("pagination").hidden = data.pages < 2;
    $("prev-page").disabled = page === 1;
    $("next-page").disabled = page === data.pages;
  } catch (error) {
    if (version === listVersion) $("list-status").textContent = error.message;
  }
}

function renderJob(job) {
  $("collection-output").hidden = false;
  const labels = {running:"执行中",done:"已完成",partial:"部分完成",failed:"失败"};
  $("job-status").textContent = job.error || (job.query + " · 处理上限 " + job.limit + " 篇 · " + labels[job.status]);
  const steps = $("job-steps");
  const open = steps.querySelector("details")?.open ?? true;
  steps.replaceChildren(...(job.steps?.length ? [executionView(job.steps, open)] : []));
  const report = $("job-report");
  report.replaceChildren();
  if (!job.result) return;
  const r = job.result;
  const counts = element("dl", undefined, "report-counts");
  for (const [label, key] of [["新增","新增帖子数量"],["重复","重复帖子数量"],["失败","采集失败数量"]]) {
    const item = element("div");
    item.append(element("dt", label), element("dd", String(r[key])));
    counts.append(item);
  }
  const before = r["更新前"], after = r["更新后"];
  report.append(counts, element("p", (r["采集中断"] ? "采集中断。 " : "") + "索引" + r["索引状态"] + "。"));
  report.append(element("p", ["帖子","文本块","向量"].map(name =>
    name + " " + before[name+"数量"] + " → " + after[name+"数量"]).join(" · "), "page-meta"));
}

export function setupManagement(onCompleted) {
  async function follow() {
    if (!lastJob?.id || polling) return;
    polling = true;
    setLocked(true);
    $("read-job").hidden = true;
    try {
      while (true) {
        const job = await request("/api/collections/" + lastJob.id, {cache:"no-store"});
        renderJob(job);
        if (job.status !== "running") {
          remember({id:job.id, query:job.query, limit:job.limit, finished:true});
          setLocked(false);
          onCompleted();
          break;
        }
        await new Promise(resolve => setTimeout(resolve, 650));
      }
    } catch (error) {
      $("collection-output").hidden = false;
      $("job-status").textContent = error.message;
      $("read-job").hidden = false;
      if (error.status === 404) setLocked(false);
    } finally { polling = false; }
  }

  $("collect-form").onsubmit = async event => {
    event.preventDefault();
    if (locked) return;
    const term = $("collect-term").value.trim(), limit = $("collect-limit").valueAsNumber;
    if (!term) { $("collect-term").focus(); return; }
    const same = lastJob && !lastJob.finished && lastJob.query === term && lastJob.limit === limit;
    const id = same ? lastJob.id : requestId();
    remember({id, query:term, limit});
    setLocked(true);
    $("collection-output").hidden = false;
    $("read-job").hidden = true;
    $("job-status").textContent = "正在提交采集请求…";
    $("job-report").replaceChildren();
    $("job-steps").replaceChildren();
    try {
      const job = await request("/api/collections", {method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({request_id:id, query:term, limit})});
      renderJob(job);
      await follow();
    } catch (error) {
      $("job-status").textContent = error.message;
      setLocked(false);
      $("read-job").hidden = Boolean(error.status);
    }
  };
  $("read-job").onclick = follow;
  if (lastJob?.id) {
    $("collect-term").value = lastJob.query;
    $("collect-limit").value = lastJob.limit;
    follow();
  }
  $("close-post").onclick = () => $("post-detail").close();
  $("post-detail").onclose = () => { detailVersion++; };
  $("post-search").onsubmit = event => {
    event.preventDefault();
    query = $("search-term").value.trim();
    loadPosts(1);
  };
  $("prev-page").onclick = () => loadPosts(page - 1);
  $("next-page").onclick = () => loadPosts(page + 1);
}
