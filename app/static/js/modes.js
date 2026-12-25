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
