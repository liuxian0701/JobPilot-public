// Build a small Markdown subset using DOM nodes. Model output and source excerpts
// always enter the DOM as text, including unsupported Markdown and raw HTML.
export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

export function webURL(value, nowcoderOnly = false) {
  try {
    const url = new URL(value);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) return null;
    if (nowcoderOnly && !/(^|\.)nowcoder\.com$/i.test(url.hostname)) return null;
    return url.href;
  } catch {
    return null;
  }
}

export function externalLink(text, url) {
  const link = element("a", text);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function inline(node, text) {
  const tokens = /(\x60[^\x60\n]+\x60|\*\*[^*\n]+\*\*|\*[^*\n]+\*|\[[^\]\n]+\]\([^\s()]+\))/g;
  let end = 0;
  for (const match of text.matchAll(tokens)) {
    node.append(text.slice(end, match.index));
    const token = match[0];
    if (token.startsWith("[")) {
      const split = token.indexOf("](");
      const label = token.slice(1, split);
      const href = webURL(token.slice(split + 2, -1));
      node.append(href ? externalLink(label, href) : label);
    } else if (token.startsWith("**")) {
      node.append(element("strong", token.slice(2, -2)));
    } else {
      node.append(element(token.startsWith("*") ? "em" : "code", token.slice(1, -1)));
    }
    end = match.index + token.length;
  }
  node.append(text.slice(end));
}

const listItem = /^(\s*)([-+*]|\d+[.)])\s+(.+)$/;
const fence = /^ {0,3}(\x60{3,}|~{3,})(.*)$/;
const heading = /^ {0,3}(#{1,6})\s+(.+)$/;
const cells = line => line.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, "|"));
function startsTable(lines, i) {
  return lines[i].includes("|") && Boolean(lines[i + 1]?.includes("|"))
    && cells(lines[i + 1]).every(c => /^:?-{3,}:?$/.test(c));
}

function readList(lines, i, parent) {
  const levels = [];
  while (i < lines.length) {
    const match = listItem.exec(lines[i]);
    if (!match) break;
    const depth = match[1].replace(/\t/g, "    ").length;
    const tag = /^\d/.test(match[2]) ? "ol" : "ul";
    while (levels.length && (levels.at(-1).depth > depth ||
      (levels.at(-1).depth === depth && levels.at(-1).tag !== tag))) levels.pop();
    if (!levels.length || levels.at(-1).depth < depth) {
      const list = element(tag);
      if (tag === "ol") list.start = parseInt(match[2], 10);
      (levels.at(-1)?.list.lastElementChild || parent).append(list);
      levels.push({ depth, tag, list });
    }
    const li = element("li");
    inline(li, match[3]);
    levels.at(-1).list.append(li);
    i++;
  }
  return i;
}

export function renderMarkdown(text) {
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const root = element("div", undefined, "markdown");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    const start = fence.exec(line);
    const title = heading.exec(line);
    if (start) {
      const body = [];
      const close = new RegExp("^ {0,3}" + start[1][0] + "{" + start[1].length + ",}\\s*$");
      for (i++; i < lines.length && !close.test(lines[i]); i++) body.push(lines[i]);
      const pre = element("pre");
      pre.append(element("code", body.join("\n")));
      root.append(pre);
      i++;
    } else if (startsTable(lines, i)) {
      const wrap = element("div", undefined, "table-scroll");
      const table = element("table");
      const headers = cells(line);
      const rows = table.createTHead().insertRow();
      for (const label of headers) {
        const th = element("th");
        th.scope = "col";
        inline(th, label);
        rows.append(th);
      }
      const body = table.createTBody();
      i += 2;
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
        const row = body.insertRow();
        const values = cells(lines[i++]);
        headers.forEach((_, index) => inline(row.insertCell(), values[index] || ""));
      }
      wrap.append(table);
      root.append(wrap);
    } else if (listItem.test(line)) {
      i = readList(lines, i, root);
    } else if (title) {
      const h = element("h" + Math.min(6, title[1].length + 1));
      inline(h, title[2]);
      root.append(h);
      i++;
    } else if (/^\s*(---+|\*\*\*+)\s*$/.test(line)) {
      root.append(element("hr"));
      i++;
    } else if (/^>\s?/.test(line)) {
      const quote = element("blockquote");
      inline(quote, line.replace(/^>\s?/, ""));
      root.append(quote);
      i++;
    } else {
      const p = element("p");
      inline(p, line);
      // Preserve soft line breaks in Chinese answers.
      i++;
      while (i < lines.length && lines[i].trim() && !fence.test(lines[i]) &&
          !heading.test(lines[i]) && !listItem.test(lines[i]) && !startsTable(lines, i) &&
          !/^>|^\s*(---+|\*\*\*+)\s*$/.test(lines[i])) {
        p.append(element("br"));
        inline(p, lines[i++]);
      }
      root.append(p);
    }
  }
  return root;
}
