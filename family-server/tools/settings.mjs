// Brings a server's settings up to date, and keeps its own name and database, so it goes on using the same recipes.
//   node settings.mjs <this server's wrangler.jsonc> <the new one>
import { readFileSync, writeFileSync } from 'node:fs';
const [mine, fresh] = process.argv.slice(2), a = readFileSync(mine, 'utf8'); let b = readFileSync(fresh, 'utf8');
const get = k => a.match(new RegExp(`"${k}"\\s*:\\s*"([^"]+)"`))?.[1], id = get('database_id'), db = get('database_name'), name = a.match(/^\s*"name"\s*:\s*"([^"]+)"/m)?.[1];
if (/"database_id"/.test(a) && !id) throw Error('The database of this server could not be found in wrangler.jsonc, so nothing was changed.');
if (name) b = b.replace(/^(\s*"name"\s*:\s*")[^"]+/m, (_, x) => x + name);
if (db) b = b.replace(/("database_name"\s*:\s*")[^"]+"/, (_, x) => x + db + '"' + (id ? `, "database_id": "${id}"` : ''));
writeFileSync(mine, b);
