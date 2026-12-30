try {
  if (localStorage.getItem("arenax-theme") === "light") document.documentElement.dataset.theme = "light";
} catch {
  // The default dark theme remains active when storage is unavailable.
}
