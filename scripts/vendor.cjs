const { copyFileSync, mkdirSync } = require("node:fs");
const target = "app/static/vendor";
mkdirSync(target, { recursive: true });
for (const name of ["react", "react-dom"]) {
  const root = "node_modules/" + name;
  copyFileSync(root + "/umd/" + name + ".production.min.js", target + "/" + name + ".js");
  copyFileSync(root + "/LICENSE", target + "/" + name + ".LICENSE");
}
