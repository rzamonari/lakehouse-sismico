// Executa o JavaScript isoladamente com os controles mínimos do relatório.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync("docs/index.html", "utf8");
const controls = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]));
controls.mag.value = "0";
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], {
  document: { getElementById: id => controls[id] }
}, {timeout:3000});
assert.match(controls.conta.textContent, /29\.093/);
assert.match(controls.ranking.innerHTML, /Russia<\/td><td>4\.094/);
assert.equal((controls.ranking.innerHTML.match(/<tr>/g)||[]).length,5);
controls.mag.value = "1";
controls.mag.onchange();
assert.match(controls.conta.textContent, /2\.128/);
assert.match(controls.ranking.innerHTML, /Russia<\/td><td>508/);
assert.match(controls.pico.textContent, /413 eventos/);
assert.equal((controls.barras.innerHTML.match(/<rect/g)||[]).length,12);
console.log("Filtros validados.");
