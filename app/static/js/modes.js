const nav = document.getElementById("modes");
const options = Array.from(nav.querySelectorAll("a"), link => ({
  key: new URL(link.href).searchParams.get("mode"),
  label: link.textContent,
}));

function Modes() {
  const [mode, setMode] = React.useState(nav.dataset.mode);

  function choose(event, key) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    clearPreview();
    nav.dataset.mode = key;
    history.replaceState(null, "", "?mode=" + key);
    for (const option of options) {
      document.getElementById(option.key).hidden = option.key !== key;
    }
    setMode(key);
  }

  return options.map(({key, label}) => React.createElement("a", {
    key,
    href: "?mode=" + key,
    "aria-current": mode === key ? "page" : "false",
    onClick: event => choose(event, key),
  }, label));
}

ReactDOM.createRoot(nav).render(React.createElement(Modes));

const button = document.getElementById("preview");
const message = document.getElementById("status");
const output = document.getElementById("result");
const upload = document.querySelector('input[type="file"]');
const logs = document.getElementById("incident-text");
const removeFile = document.getElementById("remove");
let pending;

function clearPreview() {
  pending?.abort();
  button.disabled = false;
  message.textContent = "";
  output.textContent = "";
  output.hidden = true;
}

document.querySelectorAll("textarea").forEach(field => {
  field.addEventListener("input", () => {
    clearPreview();
    upload.disabled = Boolean(logs.value);
  });
});
upload.addEventListener("change", () => {
  clearPreview();
  logs.disabled = Boolean(upload.files.length);
  removeFile.hidden = !logs.disabled;
});
removeFile.addEventListener("click", () => {
  upload.value = "";
  upload.dispatchEvent(new Event("change"));
  logs.focus();
});

button.addEventListener("click", async () => {
  clearPreview();
  const mode = nav.dataset.mode;
  const field = document.getElementById(mode + "-text");
  const file = mode === "incident" && upload.files[0];
  if (file && !/\.log$/i.test(file.name)) {
    message.textContent = "Choose a .log file.";
    return;
  }
  if (file && file.size > 2 * 1024 * 1024) {
    message.textContent = "Choose a file up to 2 MB.";
    return;
  }
  const headers = file
    ? {"Content-Type": "application/octet-stream", "X-File-Extension": ".log"}
    : {"Content-Type": "text/plain;charset=utf-8"};
  pending = new AbortController();
  const {signal} = pending;
  button.disabled = true;
  message.textContent = "Masking…";
  try {
    const response = await fetch("/preview/" + mode, {
      method: "POST", body: file || field.value, headers, signal, redirect: "error",
    });
    if (!response.ok) {
      const error = await response.json();
      if (!signal.aborted) message.textContent = error.detail;
      return;
    }
    const masked = await response.text();
    if (signal.aborted) return;
    output.textContent = masked;
    output.hidden = false;
    message.textContent = "Masked preview";
  } catch {
    if (!signal.aborted) message.textContent = "Preview unavailable. Try again.";
  } finally {
    if (!signal.aborted) button.disabled = false;
  }
});
