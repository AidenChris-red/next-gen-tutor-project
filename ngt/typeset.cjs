const fs = require("node:fs");
const math = require("./vendor/math.js");
const formulas = JSON.parse(fs.readFileSync(0,"utf8"));
process.stdout.write(JSON.stringify(formulas.map(math.formula)));
