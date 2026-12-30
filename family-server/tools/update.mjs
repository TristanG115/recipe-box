// Puts the newest release of the family server into the copy it runs from. Cloudflare then puts it online by itself.
//   node update.mjs <the copy> <the release>
// Everything is checked first. If anything is not right, nothing is changed and the server goes on as it is.
import { cpSync, existsSync, readFileSync, readdirSync, rmSync, writeFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const version = d => { try { return readFileSync(join(d, 'src/version.js'), 'utf8').match(/VERSION = '([\d.]+)'/)[1]; } catch { return '0'; } };
export const newer = (a, b) => { const [x, y] = [a, b].map(v => v.split('.').map(Number)); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
const plain = s => s.replace(/^\s*\/\/.*$/gm, '');
/** Anything in the server's code that could throw recipes away. The list is short on purpose. */
export function dangers(code) {
  const out = [], bad = (re, why) => { for (const m of plain(code).matchAll(re)) out.push(`${why}: ${m[0].slice(0, 90)}`); };
  bad(/\bDROP\s+(?:TABLE|INDEX|TRIGGER|VIEW|COLUMN)\b[^`'"\n]*/gi, 'takes something out of the database');
  bad(/\bALTER\s+TABLE\s+\w+\s+(?!ADD\b)[^`'"\n]*/gi, 'changes a table');
  bad(/\bVACUUM\b|\bPRAGMA\s+writable_schema\b/gi, 'clears storage');
  bad(/\bUPDATE\s+(?:OR\s+\w+\s+)?(?:versions|cooks|pictures)\b[^`'"\n]*/gi, 'changes an earlier version');
  bad(/\bREPLACE\s+INTO\s+(?!creators\b)[^`'"\n]*/gi, 'writes over something');
  for (const m of plain(code).matchAll(/\bDELETE\s+FROM\s+(\$\{\w+\}|\w+)([^`"\n]*)/gi)) if (/^(?:versions|cooks|pictures|families|members|shelf|\$)/i.test(m[1]) && !/\b(?:until <= \?\d)/.test(m[2])) out.push('deletes without the 30 days: ' + m[0].slice(0, 90));
  return out;
}
const read = f => readFileSync(f, 'utf8'), pick = (s, k) => s.match(new RegExp(`"${k}"\\s*:\\s*"([^"]+)"`))?.[1];
const list = s => JSON.parse((s.match(/"migrations"\s*:\s*(\[[\s\S]*?\}\s*\])/) || [, '[]'])[1]);
export function check(mine, fresh) {
  const a = version(mine), b = version(fresh); if (b === '0') throw Error('The new version has no number.');
  if (a === b) return { same: true, a, b }; if (newer(a, b)) throw Object.assign(Error(`This server has ${a}, which is newer than ${b}. It never goes back by itself.`), { ahead: true });
  for (const f of ['src/index.js', 'src/extras.js', 'public/app/index.html', 'public/app/sw.js', 'wrangler.jsonc']) if (!existsSync(join(fresh, f))) throw Error(`The new version is not complete. ${f} is missing.`);
  const D = readdirSync(join(fresh, 'src')).filter(f => f.endsWith('.js')).flatMap(f => dangers(read(join(fresh, 'src', f))).map(x => `${f} ${x}`)); if (D.length) throw Error('The new version could lose recipes, so it was refused.\n' + D.join('\n'));
  // the settings, with this server's own name and database
  const was = read(join(mine, 'wrangler.jsonc')), t = join(mkdtempSync(join(tmpdir(), 'rb-')), 'wrangler.jsonc'); writeFileSync(t, was);
  execFileSync(process.execPath, [join(fresh, 'tools/settings.mjs'), t, join(fresh, 'wrangler.jsonc')]); const now = read(t);
  for (const k of ['database_id', 'database_name', 'name']) if (pick(was, k) !== pick(now, k)) throw Error(`The ${k} of this server would change, and it would no longer find its recipes. Nothing was changed.`);
  if (!pick(now, 'database_name') || !/"binding"\s*:\s*"DB"/.test(now)) throw Error('The database of this server could not be found. Nothing was changed.');
  const M = list(was), N = list(now); if (JSON.stringify(N.slice(0, M.length)) !== JSON.stringify(M) || /"(?:deleted|renamed|transferred)_classes"/.test(now)) throw Error('The new version would take away storage that is in use. Nothing was changed.');
  return { a, b, settings: now };
}
export function put(mine, fresh, settings) {
  for (const d of ['src', 'public']) { rmSync(join(mine, d), { recursive: true, force: true }); cpSync(join(fresh, d), join(mine, d), { recursive: true }); }
  writeFileSync(join(mine, 'wrangler.jsonc'), settings);
}
function main() {
  const [mine, release] = process.argv.slice(2), fresh = join(release, 'family-server'), E = process.env, git = (...a) => execFileSync('git', a, { cwd: mine, encoding: 'utf8' }).trim();
  git('config', 'user.name', 'github-actions[bot]'); git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com');
  let r; try { r = check(mine, fresh); } catch (e) { if (e.ahead) return console.log(`Nothing to do. ${e.message}`); throw e; }
  if (r.same) {
    // GitHub stops a timer in a public project where nothing has happened for 60 days
    if (Date.now() / 1000 - Number(git('log', '-1', '--format=%ct')) > 40 * 86400) { writeFileSync(join(mine, 'last-check.txt'), `${new Date().toISOString().slice(0, 10)}: version ${r.a} is still the newest.\n`); git('add', 'last-check.txt'); git('commit', '-qm', `Still up to date, ${r.a}`); git('push', '-q'); }
    return console.log(`Up to date: ${r.a}`);
  }
  // the server of the person who makes the app goes first, and the others follow a day later. Running it by hand does not wait.
  const hours = (Date.now() - Date.parse(E.PUBLISHED || 0)) / 36e5; if (E.GITHUB_EVENT_NAME === 'schedule' && E.GITHUB_REPOSITORY_OWNER !== 'TristanG115' && hours < 24) return console.log(`${r.b} is ${Math.floor(hours)} hours old. This server gets it after a day.`);
  put(mine, fresh, r.settings); git('add', '-A', 'src', 'public', 'wrangler.jsonc'); git('commit', '-qm', `Recipe Box ${r.b}`); git('push', '-q'); console.log(`${r.a} -> ${r.b}`);
}
if (import.meta.url === pathToFileURL(process.argv[1] || '').href) try { main(); } catch (e) { console.log('::error::' + String(e.message).replace(/\n/g, '%0A')); process.exit(1); }
