import { element } from "./markdown.js";

export async function request(path, options) {
  let response;
  try { response = await fetch(path, options); }
  catch { throw new Error("无法连接 JobPilot，请检查连接后重试。"); }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const message = typeof body.detail === "string" ? body.detail : "请求失败（HTTP " + response.status + "），请稍后重试。";
    const error = new Error(message);
    error.status = response.status;
    error.steps = body.steps;
    throw error;
  }
  if (response.status !== 204) return response.json();
}

export function requestId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = [...bytes].map(b => b.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0,8),hex.slice(8,12),hex.slice(12,16),hex.slice(16,20),hex.slice(20)].join("-");
}

const names = {
  search_knowledge: "本地检索", get_database_stats: "知识库统计", update_knowledge: "更新知识库",
  collect_posts: "联网采集", build_chunks: "切分文本", build_embeddings: "生成向量"
};
const states = {running: "执行中", done: "已完成", failed: "失败", partial: "部分完成"};

export function executionView(steps, open = false) {
  const details = element("details", undefined, "trace");
  details.open = open;
  details.append(element("summary", "执行记录（" + steps.length + "）"));
  const list = element("ol");
  for (const step of steps) {
    const li = element("li");
    li.append(element("strong", names[step.tool] || step.tool), element("small", states[step.status] || step.status));
    const tool = element("div");
    tool.append(element("code", step.tool));
    li.append(tool);
    if (step.summary) li.append(element("p", step.summary));
    list.append(li);
  }
  details.append(list);
  return details;
}
