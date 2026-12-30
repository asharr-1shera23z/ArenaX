// Compile the reviewed local mongosh definitions to driver-neutral operations.
// Run from any directory after editing database/mongodb/04_queries.js.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const filename = path.join(__dirname, "../database/mongodb/04_queries.js");
const source = fs.readFileSync(filename, "utf8");
const definitions = source.slice(source.indexOf("const games="), source.indexOf("for (const [query,run]"));
const p = new Proxy({}, {get: (_, key) => ({$parameter: key})});
const db = new Proxy({}, {get: (_, collection) => ({
  find(filter, projection) {
    const spec = {collection, filter, projection};
    return {spec, sort(value) { spec.sort = value; return this; },
      limit(value) { spec.limit = value; return this; }};
  },
  aggregate(pipeline) { return {spec: {collection, pipeline}}; }
})});
const result = vm.runInNewContext(definitions + "\nObject.fromEntries(Object.entries(queries).map(([id, run]) => [id,run().spec]))", {p,db});
fs.writeFileSync(path.join(__dirname,"mongo_queries.json"), JSON.stringify(result,null,2)+"\n");
