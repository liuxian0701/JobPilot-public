// A double-click opens a file URL. The workspace and its APIs share the FastAPI origin.
if (location.protocol === "file:") {
  location.replace("http://127.0.0.1:8000/" + location.hash);
}

function preferredTheme() {
  try {
    const saved = localStorage.getItem("jobpilot.theme");
    if (saved === "dark" || saved === "light") return saved;
  } catch { /* Storage can be disabled in private browsing. */ }
  return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
document.documentElement.dataset.theme = preferredTheme();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  document.documentElement.dataset.theme = preferredTheme();
  document.dispatchEvent(new Event("themechange"));
});
