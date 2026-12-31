// Shared family recipes. One server can hold many families, each closed to the others.
// Every person has their own key, made when they accept a one-time invitation. An owner can remove a person,
// and their key stops working at once. Only fingerprints of keys and invitations are stored, never the real ones.
// Every save of a recipe is a new version, and versions are never changed.
// Only the person who created a family can delete a recipe. It waits 30 days in the trash first, and can be put back.
// The server owner can manage families but never sees recipes, and needs both their own key and a code from their phone.
import { VERSION } from './version.js';
import { KitchenTimer, getPage, getPicture, getVideo, pushKeys, pushHost, food, nutrition, canNote, needs, sendNote, extraOf, makerAt, passOn, missedOf, keepMissed, mailMissed, canAI, readPost, listen, readPhotos, translate, TONGUES, LINES, purse } from './extras.js';
export { KitchenTimer };
const MAX_SIZE = 100_000, SHELF_SIZE = 600_000, PER_DAY = 3000, MAX_FAMILIES = 500, MAX_PEOPLE = 200, DAYS = 7, TRASH_DAYS = 30, SERVER = 7;
// The free database holds 500 MB. The app makes a picture about 100 to 200 KB, so this is room for a few thousand. When 400 MB are in use, no more pictures go in, and recipes always still fit.
const PIC_SIZE = 900_000, PICS_PER_RECIPE = 100, PICS_PER_FAMILY = 2000, PICS_FULL = 400_000_000;
const APP = 'https://github.com/TristanG115/recipe-box/releases/latest/download/RecipeBoxSetup.exe';
const html = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), inDays = n => new Date(Date.now() + n * 864e5).toISOString();
const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
const fail = (status, error, more) => json({ error, ...more }, status);
const page = (text, status = 200) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><link rel="apple-touch-icon" href="/app/icon-180.png"><title>Family recipes</title><body style="font:20px/1.5 sans-serif;max-width:640px;margin:60px auto;padding:0 20px">${text}`, { status, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store' } });
const now = () => new Date().toISOString();
const secret = n => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(n)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
const newId = () => [...crypto.getRandomValues(new Uint8Array(8))].map(b => b.toString(16).padStart(2, '0')).join('');
const print = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const clean = (s, n = 60) => String(s ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);

const TABLES = [
  `CREATE TABLE IF NOT EXISTS families (id TEXT PRIMARY KEY, name TEXT NOT NULL, at TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, family TEXT NOT NULL, name TEXT NOT NULL, key TEXT NOT NULL UNIQUE, role TEXT NOT NULL, admin INTEGER NOT NULL DEFAULT 0, at TEXT NOT NULL, gone TEXT)`,
  `CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, kind TEXT NOT NULL, family TEXT, role TEXT NOT NULL, by TEXT NOT NULL, note TEXT NOT NULL, at TEXT NOT NULL, until TEXT NOT NULL, used TEXT)`,
  `CREATE TABLE IF NOT EXISTS versions (seq INTEGER PRIMARY KEY AUTOINCREMENT, family TEXT NOT NULL, id TEXT NOT NULL, rev INTEGER NOT NULL, at TEXT NOT NULL, by TEXT NOT NULL, member TEXT NOT NULL, data TEXT NOT NULL, UNIQUE (family, id, rev))`,
  `CREATE TABLE IF NOT EXISTS cooks (seq INTEGER PRIMARY KEY AUTOINCREMENT, family TEXT NOT NULL, cook TEXT NOT NULL, recipe TEXT NOT NULL, at TEXT NOT NULL, by TEXT NOT NULL, member TEXT NOT NULL, data TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS creators (family TEXT PRIMARY KEY, member TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS trash (family TEXT NOT NULL, id TEXT NOT NULL, title TEXT NOT NULL, by TEXT NOT NULL, at TEXT NOT NULL, until TEXT NOT NULL, PRIMARY KEY (family, id))`,
  `CREATE TABLE IF NOT EXISTS gone (family TEXT NOT NULL, id TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (family, id))`,
  `CREATE TABLE IF NOT EXISTS closing (family TEXT PRIMARY KEY, by TEXT NOT NULL, at TEXT NOT NULL, until TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS paused (family TEXT PRIMARY KEY, at TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, family TEXT NOT NULL, at TEXT NOT NULL, who TEXT NOT NULL, what TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS guard (id TEXT PRIMARY KEY, n INTEGER NOT NULL, who TEXT NOT NULL DEFAULT '', until TEXT NOT NULL DEFAULT '')`,
  `CREATE TABLE IF NOT EXISTS pictures (family TEXT NOT NULL, recipe TEXT NOT NULL, id TEXT NOT NULL, member TEXT NOT NULL, at TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY (family, recipe, id))`,
  `CREATE TABLE IF NOT EXISTS devices (id TEXT PRIMARY KEY, family TEXT NOT NULL, member TEXT NOT NULL, key TEXT NOT NULL UNIQUE, name TEXT NOT NULL, at TEXT NOT NULL, grp TEXT NOT NULL)`,
  // cookbooks, styles and shopping lists. They belong to one person, and only follow them to their other devices, unless they share one
  `CREATE TABLE IF NOT EXISTS shelf (family TEXT NOT NULL, kind TEXT NOT NULL, id TEXT NOT NULL, member TEXT NOT NULL, by TEXT NOT NULL, shared INTEGER NOT NULL, seq INTEGER NOT NULL, at TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY (family, kind, id))`,
  `CREATE TABLE IF NOT EXISTS vault (id TEXT PRIMARY KEY, data TEXT NOT NULL)`,
  // one number for each person, the same in every family on this server and on every phone or computer of theirs, so a name can change
  `CREATE TABLE IF NOT EXISTS persons (member TEXT PRIMARY KEY, person TEXT NOT NULL)`,
  // someone used a name that is taken, and says it is their own: they answer on a device that is already theirs
  `CREATE TABLE IF NOT EXISTS asks (id TEXT PRIMARY KEY, family TEXT NOT NULL, member TEXT NOT NULL, key TEXT NOT NULL UNIQUE, name TEXT NOT NULL, grp TEXT NOT NULL, at TEXT NOT NULL, until TEXT NOT NULL, answer TEXT NOT NULL DEFAULT '')`,
  // families that were started by anyone, where the owner of the server allows that. They get less room.
  `CREATE TABLE IF NOT EXISTS visitors (family TEXT PRIMARY KEY, at TEXT NOT NULL)`,
  // the last day someone used it, and nothing about what they did
  `CREATE TABLE IF NOT EXISTS lately (member TEXT PRIMARY KEY, day TEXT NOT NULL)`,
  // a computer at someone's home that opens posts for one family, the links that wait for it, and what a phone's Share button uses to add one
  `CREATE TABLE IF NOT EXISTS helpers (id TEXT PRIMARY KEY, family TEXT NOT NULL, key TEXT NOT NULL UNIQUE, name TEXT NOT NULL, at TEXT NOT NULL, seen TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS errands (id TEXT PRIMARY KEY, family TEXT NOT NULL, member TEXT NOT NULL, url TEXT NOT NULL, at TEXT NOT NULL, state TEXT NOT NULL, taken TEXT NOT NULL DEFAULT '', tries INTEGER NOT NULL DEFAULT 0, why TEXT NOT NULL DEFAULT '', page TEXT NOT NULL DEFAULT '', final TEXT NOT NULL DEFAULT '')`,
  `CREATE TABLE IF NOT EXISTS sharers (key TEXT PRIMARY KEY, family TEXT NOT NULL, member TEXT NOT NULL, at TEXT NOT NULL)`,
  // what the USDA said about a food. One copy for every family, so each food is asked for once. Nothing here says who asked.
  `CREATE TABLE IF NOT EXISTS pantry (q TEXT PRIMARY KEY, at TEXT NOT NULL, data TEXT NOT NULL)`,
  // links that did not become a recipe, for the person who makes the app. Nothing here says who had one.
  `CREATE TABLE IF NOT EXISTS missed (link TEXT PRIMARY KEY, at TEXT NOT NULL, last TEXT NOT NULL, n INTEGER NOT NULL, why TEXT NOT NULL, words TEXT NOT NULL, ver TEXT NOT NULL, how TEXT NOT NULL, sent TEXT NOT NULL DEFAULT '')`,
  `CREATE INDEX IF NOT EXISTS errands_family ON errands (family, state)`,
  `CREATE INDEX IF NOT EXISTS persons_person ON persons (person)`,
  `CREATE INDEX IF NOT EXISTS shelf_family ON shelf (family, seq)`,
  `CREATE INDEX IF NOT EXISTS events_family ON events (family, seq)`,
  `CREATE INDEX IF NOT EXISTS members_family ON members (family)`,
  `CREATE INDEX IF NOT EXISTS versions_family ON versions (family, seq)`,
  `CREATE INDEX IF NOT EXISTS cooks_family ON cooks (family, seq)`,
  `CREATE INDEX IF NOT EXISTS cooks_cook ON cooks (family, cook, seq)`];
// The database itself refuses to lose anything, whatever a future version of this file asks for. These stay for good, so never change one: add another.
// A recipe can only go when it has been 30 days in the trash, and a family only 30 days after someone asked. The extra day is for clocks that differ.
const DUE = "strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '+1 day')", LATER = "strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '+29 days')";
const guardOf = (name, what, when) => `CREATE TRIGGER IF NOT EXISTS ${name} BEFORE ${what} WHEN ${when} BEGIN SELECT RAISE(ABORT, 'Recipe Box keeps this'); END`;
const closed = f => `EXISTS (SELECT 1 FROM closing c WHERE c.family = ${f} AND c.until <= ${DUE})`, binned = id => `EXISTS (SELECT 1 FROM trash t WHERE t.family = OLD.family AND t.id = ${id} AND t.until <= ${DUE})`;
const GUARDS = [
  ...[['versions', 'OLD.id'], ['cooks', 'OLD.recipe'], ['pictures', 'OLD.recipe']].flatMap(([t, id]) => [guardOf(`keep_${t}`, `DELETE ON ${t}`, `NOT ${binned(id)} AND NOT ${closed('OLD.family')}`), guardOf(`same_${t}`, `UPDATE ON ${t}`, '1')]),
  guardOf('keep_families', 'DELETE ON families', `NOT ${closed('OLD.id')}`), guardOf('keep_members', 'DELETE ON members', `NOT ${closed('OLD.family')}`), guardOf('keep_shelf', 'DELETE ON shelf', `NOT ${closed('OLD.family')}`),
  ...['trash', 'closing'].flatMap(t => [guardOf(`wait_${t}`, `INSERT ON ${t}`, `NEW.until < ${LATER}`), guardOf(`stay_${t}`, `UPDATE ON ${t}`, 'NEW.until < OLD.until')])];
let ready;
const nameOf = s => s.match(/IF NOT EXISTS (\w+)/)[1], has = async db => new Set((await db.prepare("SELECT name FROM sqlite_master WHERE type IN ('table', 'index', 'trigger')").all()).results.map(x => x.name));
// only ever adds what is missing. All of it goes in, or none of it.
async function setUp(db) {
  const have = await has(db), T = TABLES.filter(t => !have.has(nameOf(t))), G = GUARDS.filter(t => !have.has(nameOf(t)));
  if (T.length) await db.batch(T.map(t => db.prepare(t)));
  if (G.length) await db.batch(G.map(t => db.prepare(t))).catch(e => console.error('guards', e));      // the recipes can still be used without them; /version tells
}
const prepare = db => ready ??= setUp(db).catch(e => { ready = undefined; throw e; });

const note = (db, family, who, what) => db.prepare('INSERT INTO events (family, at, who, what) VALUES (?1, ?2, ?3, ?4)').bind(family, now(), who, what).run();
// the creator is whoever started the family, or whoever they handed it to; if they have left, the longest-standing owner
const creatorOf = async (db, family) => (await db.prepare(`SELECT id FROM members WHERE family = ?1 AND gone IS NULL AND role = 'owner'
  ORDER BY (id = (SELECT member FROM creators WHERE family = ?1)) DESC, at, rowid LIMIT 1`).bind(family).first())?.id;
// the only two places where anything is really deleted, and both check that 30 days have passed
async function emptyTrash(db, family) {
  const t = now(), { results } = await db.prepare('SELECT id FROM trash WHERE family = ?1 AND until <= ?2 LIMIT 10').bind(family, t).all();
  for (const { id } of results) await db.batch([
    db.prepare('INSERT OR IGNORE INTO gone (family, id, at) SELECT family, id, ?3 FROM trash WHERE family = ?1 AND id = ?2 AND until <= ?3').bind(family, id, t),
    db.prepare('DELETE FROM versions WHERE family = ?1 AND id = ?2 AND EXISTS (SELECT 1 FROM trash WHERE family = ?1 AND id = ?2 AND until <= ?3)').bind(family, id, t),
    db.prepare('DELETE FROM cooks WHERE family = ?1 AND recipe = ?2 AND EXISTS (SELECT 1 FROM trash WHERE family = ?1 AND id = ?2 AND until <= ?3)').bind(family, id, t),
    db.prepare('DELETE FROM pictures WHERE family = ?1 AND recipe = ?2 AND EXISTS (SELECT 1 FROM trash WHERE family = ?1 AND id = ?2 AND until <= ?3)').bind(family, id, t),
    db.prepare('DELETE FROM trash WHERE family = ?1 AND id = ?2 AND until <= ?3').bind(family, id, t)]);
}
async function finishClosing(db) {
  const t = now(), { results } = await db.prepare('SELECT family FROM closing WHERE until <= ?1 LIMIT 3').bind(t).all();
  for (const { family } of results) await db.batch([
    ...['versions', 'cooks', 'pictures', 'shelf', 'devices', 'trash', 'gone', 'invites', 'events', 'creators', 'paused', 'asks', 'visitors', 'helpers', 'errands', 'sharers', 'members'].map(x => db.prepare(`DELETE FROM ${x} WHERE family = ?1 AND EXISTS (SELECT 1 FROM closing WHERE family = ?1 AND until <= ?2)`).bind(family, t)),
    db.prepare('DELETE FROM families WHERE id = ?1 AND EXISTS (SELECT 1 FROM closing WHERE family = ?1 AND until <= ?2)').bind(family, t),
    db.prepare('DELETE FROM closing WHERE family = ?1 AND until <= ?2').bind(family, t)]);
}

// ---- the server owner ----
async function phoneCode(secret32, step) {                  // the standard 6-digit code that authenticator apps show
  let bits = ''; for (const c of secret32.toUpperCase().replace(/[^A-Z2-7]/g, '')) bits += 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5, '0');
  const raw = new Uint8Array(Math.floor(bits.length / 8)).map((_, i) => parseInt(bits.slice(i * 8, i * 8 + 8), 2)), msg = new DataView(new ArrayBuffer(8)); msg.setBigUint64(0, BigInt(step));
  const k = await crypto.subtle.importKey('raw', raw, { name: 'HMAC', hash: 'SHA-1' }, false, ['sign']), h = new Uint8Array(await crypto.subtle.sign('HMAC', k, msg.buffer)), o = h[19] & 15;
  return String((((h[o] & 127) << 24) | (h[o + 1] << 16) | (h[o + 2] << 8) | h[o + 3]) % 1e6).padStart(6, '0');
}
const adminReady = env => (env.ADMIN_TOTP || '').replace(/[^A-Za-z2-7]/g, '').length >= 32;
async function admin(req, env, db, me, p, b) {
  const post = req.method === 'POST', t = now();
  // the owner of the server can look on a phone too, with the code, but changing a family needs their computer
  if (!me.admin && !(me.boss && ['/v2/admin/login', '/v2/admin/families', '/v2/admin/overview', '/v2/admin/open'].includes(p))) return fail(me.boss ? 403 : 404, me.boss ? 'Do that on your computer.' : 'Not found');
  if (!adminReady(env)) return fail(409, 'The extra lock is not set up on this server yet.', { setup: true });
  if (post && p === '/v2/admin/login') {
    const T = me.device ? 'tries-phone' : 'tries';                    // guessing on a lost phone does not lock the computer out
    await db.prepare("INSERT OR IGNORE INTO guard (id, n) VALUES (?1, 0), ('step', 0)").bind(T).run();
    const g = await db.prepare("SELECT * FROM guard WHERE id = ?1").bind(T).first();
    if (g.n >= 5 && g.until > t) return fail(429, 'Too many wrong codes. Wait 15 minutes.');
    if (g.n >= 5) await db.prepare("UPDATE guard SET n = 0 WHERE id = ?2 AND until <= ?1").bind(t, T).run();
    // counted before checking, so many guesses at once do not get around the limit
    await db.prepare("UPDATE guard SET n = n + 1, until = ?1 WHERE id = ?2").bind(new Date(Date.now() + 9e5).toISOString(), T).run();
    const step = Math.floor(Date.now() / 3e4), given = await print(clean(b.code).replace(/\s/g, ''));
    for (const s of [step, step - 1, step + 1]) if (given === await print(await phoneCode(env.ADMIN_TOTP, s))) {
      if (!(await db.prepare("UPDATE guard SET n = ?1 WHERE id = 'step' AND n < ?1").bind(s).run()).meta.changes) break;      // each code works once
      const session = secret(32), until = new Date(Date.now() + 6e5).toISOString();
      await db.batch([db.prepare("DELETE FROM guard WHERE id LIKE 's:%' AND until <= ?1").bind(t), db.prepare("UPDATE guard SET n = 0 WHERE id = ?1").bind(T),
        db.prepare('INSERT INTO guard (id, n, who, until) VALUES (?1, 0, ?2, ?3)').bind('s:' + await print(session), me.id, until)]);
      return json({ session, until });
    }
    return fail(403, 'That code is not right. Wait for the next one and try again.');
  }
  const s = await db.prepare('SELECT 1 FROM guard WHERE id = ?1 AND who = ?2 AND until > ?3').bind('s:' + await print(req.headers.get('X-Admin-Session') || '-'), me.id, t).first();
  if (!s) return fail(403, 'Enter the code from your phone.', { login: true });
  if (req.method === 'GET' && p === '/v2/admin/families') {
    await finishClosing(db);
    const { results } = await db.prepare(`SELECT f.id, f.name, f.at, (SELECT COUNT(*) FROM members m WHERE m.family = f.id AND m.gone IS NULL) AS people, (SELECT COUNT(DISTINCT v.id) FROM versions v WHERE v.family = f.id) AS recipes,
      (SELECT MAX(v.at) FROM versions v WHERE v.family = f.id) AS last, (SELECT until FROM closing c WHERE c.family = f.id) AS closing, EXISTS (SELECT 1 FROM paused x WHERE x.family = f.id) AS paused FROM families f ORDER BY f.at`).all();
    return json({ families: results });
  }
  if (req.method === 'GET' && p === '/v2/admin/overview') {
    const q = await db.prepare(`SELECT (SELECT COUNT(*) FROM families) AS families, (SELECT COUNT(DISTINCT COALESCE(p.person, m.id)) FROM members m LEFT JOIN persons p ON p.member = m.id WHERE m.gone IS NULL) AS people, (SELECT COUNT(DISTINCT grp) FROM devices) AS devices,
      (SELECT COUNT(DISTINCT COALESCE(p.person, l.member)) FROM lately l LEFT JOIN persons p ON p.member = l.member WHERE l.day >= ?1) AS week, (SELECT COUNT(DISTINCT COALESCE(p.person, l.member)) FROM lately l LEFT JOIN persons p ON p.member = l.member WHERE l.day >= ?2) AS today,
      (SELECT COUNT(DISTINCT family || id) FROM versions) AS recipes, (SELECT COUNT(*) FROM pictures) AS pictures, (SELECT COUNT(*) FROM visitors) AS visitors`).bind(inDays(-6).slice(0, 10), t.slice(0, 10)).all(), x = q.results[0];
    const days = (await db.prepare("SELECT SUBSTR(id, 3) AS day, n FROM guard WHERE id LIKE 'q:%' ORDER BY id DESC LIMIT 14").all()).results;
    return json({ ...x, bytes: q.meta?.size_after || 0, most: 5e8, requests: days.find(d => d.day === t.slice(0, 10))?.n || 0, limit: 1e5, days, open: await openTo(db, env), max: MAX_FAMILIES, version: VERSION });
  }
  if (post && p === '/v2/admin/open') {
    const n = Math.max(0, Math.min(Math.floor(Number(b.most)) || 0, MAX_FAMILIES)); await db.prepare("INSERT INTO guard (id, n) VALUES ('open', ?1) ON CONFLICT (id) DO UPDATE SET n = ?1").bind(n).run(); return json({ open: n });
  }
  const f = await db.prepare('SELECT id, name FROM families WHERE id = ?1').bind(clean(b.family)).first();
  if (!post || !f) return fail(404, 'No such family');
  if (p === '/v2/admin/people') return json({ creator: await creatorOf(db, f.id), people: (await db.prepare('SELECT m.id, m.name, m.role, m.at, COALESCE(p.person, m.id) AS person FROM members m LEFT JOIN persons p ON p.member = m.id WHERE m.family = ?1 AND m.gone IS NULL ORDER BY m.at').bind(f.id).all()).results });
  if (p === '/v2/admin/pause') { await (b.on ? db.prepare('INSERT OR IGNORE INTO paused (family, at) VALUES (?1, ?2)').bind(f.id, t) : db.prepare('DELETE FROM paused WHERE family = ?1').bind(f.id)).run(); await note(db, f.id, 'The server owner', b.on ? 'paused the family' : 'unpaused the family'); return json({}); }
  if (p === '/v2/admin/invite') { await note(db, f.id, 'The server owner', 'made a new owner invitation'); return json(await invite(db, { kind: 'join', family: f.id, role: 'creator', by: 'The server owner' })); }
  if (p === '/v2/admin/keep') { await db.prepare('DELETE FROM closing WHERE family = ?1').bind(f.id).run(); await note(db, f.id, 'The server owner', 'cancelled deleting the family'); return json({}); }
  if (p === '/v2/admin/close') {
    if (clean(b.name) !== f.name) return fail(400, 'Type the name of the family exactly.');
    if ((await db.prepare('SELECT COUNT(*) AS n FROM closing WHERE at > ?1').bind(inDays(-1)).first()).n >= 3) return fail(429, 'Only 3 families can be deleted in a day. This protects everyone if a key is ever stolen.');
    const until = inDays(TRASH_DAYS); await db.prepare('INSERT OR IGNORE INTO closing (family, by, at, until) VALUES (?1, ?2, ?3, ?4)').bind(f.id, 'The server owner', t, until).run();
    await note(db, f.id, 'The server owner', 'asked for the family to be deleted in 30 days'); return json({ until });
  }
  return fail(405, 'Not allowed');
}

// ---- email, only if the person who runs the server has set it up ----
const canMail = env => !!(env.RESEND_KEY && env.MAIL_FROM);
async function mail(env, db, F, to, me, family, link) {
  if (!/^[^\s@<>",;]+@[^\s@<>",;]+\.[^\s@<>",;]+$/.test(to) || to.length > 200) return 'That does not look like an email address.';
  const day = 'mail:' + F + now().slice(0, 10); await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(day, inDays(2)).run();
  if (!(await db.prepare('UPDATE guard SET n = n + 1 WHERE id = ?1 AND n < 20').bind(day).run()).meta.changes) return 'Only 20 invitations can be emailed in a day.';
  const say = `${me} invited you to share recipes with ${family} in Recipe Box.`;
  const r = await fetch('https://api.resend.com/emails', { method: 'POST', headers: { Authorization: 'Bearer ' + env.RESEND_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ from: env.MAIL_FROM, to: [to], subject: `${me} invited you to ${family}`,
    text: `${say}\n\nOpen this link to join:\n${link}\n\nIt works once, for ${DAYS} days. If you do not know ${me}, ignore this email.`,
    html: `<div style="font:18px/1.5 sans-serif"><p>${html(say)}</p><p><a href="${html(link)}" style="background:#3e5c22;color:#fff;padding:14px 22px;border-radius:8px;text-decoration:none;font-weight:bold">Join ${html(family)}</a></p><p>It works once, for ${DAYS} days. If you do not know ${html(me)}, ignore this email.</p></div>` }) });
  return r.ok ? '' : 'The email could not be sent. Copy the link instead.';
}

// a code that is easy to read out and type on another computer. 30 letters and numbers that do not look alike, 8 times.
// It is much shorter than a link, so it lasts a day or an hour instead of a week, and wrong ones are counted: see tooMany.
const SHORT = '23456789ABCDEFGHJKMNPQRSTVWXYZ', short = () => { let s = ''; while (s.length < 8) { const b = crypto.getRandomValues(new Uint8Array(1))[0]; if (b < 240) s += SHORT[b % 30]; } return s; };
async function invite(db, { kind, family = null, role = 'member', by, note = '', easy = false }) {
  const code = easy ? short() : secret(18), until = new Date(Date.now() + (easy ? 1 : DAYS) * 864e5).toISOString();
  await db.prepare('INSERT INTO invites (code, kind, family, role, by, note, at, until) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8)').bind(await print(code), kind, family, role, by, note, now(), until).run();
  return { code, until };
}
// "Anna  Lee", "anna lee" and "Ánna Lee" are the same name to people
const plainName = s => { const t = String(s).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), l = t.replace(/[^\p{L}\p{N}]+/gu, ''); return l || t.trim(); };
const personOf = async (db, member) => (await db.prepare('SELECT person FROM persons WHERE member = ?1').bind(member).first())?.person || member;
// whoever is already on this server shows a key of theirs, and stays the same person. A number that is already someone's cannot be taken.
async function whoIs(db, key, wish) {
  if (key.length > 20) { const k = await print(key), m = await db.prepare('SELECT id FROM members WHERE key = ?1 AND gone IS NULL UNION SELECT member FROM devices WHERE key = ?1').bind(k).first(); if (m) return personOf(db, m.id); }
  if (/^[0-9a-f]{16}$/.test(wish || '') && !await db.prepare('SELECT 1 FROM persons WHERE person = ?1 UNION SELECT 1 FROM members WHERE id = ?1').bind(wish).first()) return wish;
  return newId();
}
async function join(db, family, me, role, admin, creator, person) {
  if (role === 'creator') { role = 'owner'; creator = true; await note(db, family.id, me, 'joined, and is now in charge of the family'); }      // a replacement for someone who lost their computer
  const key = secret(32), id = newId();
  await db.prepare('INSERT INTO members (id, family, name, key, role, admin, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(id, family.id, me, await print(key), role, admin ? 1 : 0, now()).run(); await db.prepare('INSERT OR IGNORE INTO persons (member, person) VALUES (?1, ?2)').bind(id, person || id).run();
  if (creator) await db.prepare('INSERT OR REPLACE INTO creators (family, member) VALUES (?1, ?2)').bind(family.id, id).run(); else await note(db, family.id, me, 'joined');
  return json({ family, key, role, admin: !!admin, creator: !!creator, me, person: person || id });
}
const out = r => ({ id: r.id, rev: r.rev, seq: r.seq, at: r.at, by: r.now || r.by, data: JSON.parse(r.data) });

const noteProblem = b => !clean(b?.text, 4000) ? 'Type a few words first.' : b.image && !/^(\/9j\/|iVBOR)[A-Za-z0-9+/]+=*$/.test(String(b.image)) ? 'That picture could not be read.' : '';

// ---- posts that only open from a home ----
const HOMES = /^(?:[a-z0-9-]+\.)*(?:instagram\.com|threads\.net|threads\.com|facebook\.com|fb\.watch|tiktok\.com|pinterest\.com|pin\.it|youtube\.com|youtu\.be|lemon8-app\.com)$/i;
const postLink = (s, env) => { for (const m of String(s || '').slice(0, 5000).match(/https?:\/\/[^\s<>"]+/g) || []) { try { const u = new URL(m); if (env.TEST_HOSTS && env.TEST_HOSTS.split(',').includes(u.host)) return u.href; if (u.protocol === 'https:' && !u.port && !u.username && HOMES.test(u.hostname)) return u.href.slice(0, 1500); } catch {} } return ''; };
// One helper for the whole server, set up by the person who runs it and by nobody else: HELPER_KEY is a secret of the server.
// When it is quiet, links wait for it. Quiet for a month, and it counts as not there.
const homeOf = async (db, env) => { if (!env.HELPER_KEY) return ''; const s = (await db.prepare("SELECT seen FROM helpers WHERE id = 'server'").first())?.seen || ''; return s > inDays(-30) ? s : ''; };
const awake = seen => !!seen && Date.now() - Date.parse(seen) < 18e4;                // it asks every half a minute

async function errand(db, env, family, member, link, wish) {
  const url = postLink(link, env); if (!url) return fail(400, 'That is not a link to a post on Instagram, TikTok, Pinterest, Facebook, Threads or YouTube.');
  const seen = await homeOf(db, env); if (!seen) return fail(409, 'This server cannot open posts from there right now.', { none: true });
  const same = await db.prepare("SELECT id FROM errands WHERE member = ?1 AND url = ?2 AND state IN ('new', 'out', 'done')").bind(member, url).first(); if (same) return json({ id: same.id, on: awake(seen) });
  if (!await perDay(db, 'home:' + member, 40) || !await perDay(db, 'home:' + family, 120) || !await perDay(db, 'home:all', 1000)) return fail(429, 'That is a lot of posts for one day. Try again tomorrow.');
  // a link that was saved without a signal already has a number on that phone or computer
  const id = /^[a-z0-9]{12}$/.test(wish || '') && !await db.prepare('SELECT 1 FROM errands WHERE id = ?1').bind(wish).first() ? wish : newId();
  await db.batch([db.prepare("DELETE FROM errands WHERE at <= ?1 AND state <> 'new' OR at <= ?2").bind(inDays(-4), inDays(-30)), db.prepare("INSERT INTO errands (id, family, member, url, at, state) VALUES (?1, ?2, ?3, ?4, ?5, 'new')").bind(id, family, member, url, now())]); return json({ id, on: awake(seen) });
}
// it waits here for up to 25 seconds, so a link is picked up at once without asking the server all day
async function forHelper(req, env, db, p, b) {
  const t = now(), key = (req.headers.get('Authorization') || '').replace(/^Bearer /, '');
  if (String(env.HELPER_KEY || '').length < 24 || await print(key) !== await print(env.HELPER_KEY.trim())) return fail(401, 'This server does not know that key.');
  if (p === '/v2/helper/next') {
    await db.prepare("INSERT INTO helpers (id, family, key, name, at, seen) VALUES ('server', '', 'server', 'server', ?1, ?1) ON CONFLICT (id) DO UPDATE SET seen = ?1").bind(t).run();
    for (let n = 0; n < 11; n++) {
      if (n && (await db.prepare("SELECT seen FROM helpers WHERE id = 'server'").first())?.seen !== t) return json({});      // it asked again in the meantime, so nobody is listening here any more
      if (b.resting !== true) {
        const old = new Date(Date.now() - 12e4).toISOString(), e = await db.prepare("SELECT id, url, state, taken FROM errands WHERE state = 'new' OR state = 'out' AND taken <= ?1 ORDER BY at LIMIT 1").bind(old).first();
        if (e && (await db.prepare("UPDATE errands SET state = CASE WHEN tries >= 3 THEN 'no' ELSE 'out' END, taken = ?2, tries = tries + 1, why = 'The post could not be read this time.' WHERE id = ?1 AND state = ?3 AND taken = ?4").bind(e.id, now(), e.state, e.taken).run()).meta.changes) return json({ id: e.id, url: e.url });
      }
      await new Promise(k => setTimeout(k, 2300));
    }
    return json({});
  }
  if (p === '/v2/helper/done') {
    const page = typeof b.page === 'string' && b.page.length < 1_500_000 && /^[A-Za-z0-9+/=]+$/.test(b.page) ? b.page : '', final = postLink(b.url, env);
    await db.prepare("UPDATE errands SET state = ?2, page = ?3, final = ?4, why = ?5 WHERE id = ?1 AND state = 'out'").bind(clean(b.id, 40), page ? 'done' : 'no', page, final, clean(b.why, 200)).run(); return json({});
  }
  return fail(404, 'Not found');
}

// off unless the owner of the server turns it on in the app, or sets OPEN_FAMILIES to a number: then that many families can be started by anyone, without an invitation
// how many of them: what the owner chose in the app, or else what is set on the server
const openTo = async (db, env) => { const g = await db.prepare("SELECT n FROM guard WHERE id = 'open'").first(); return Math.max(0, Math.min(g ? g.n : parseInt(env.OPEN_FAMILIES) || 0, MAX_FAMILIES)); };
const room = async (db, env) => { const n = await openTo(db, env); return n > 0 && (await db.prepare('SELECT COUNT(*) AS n FROM visitors').first()).n < n; };
// takes up to n from what is left of a day's limit, and says how many it got
const some = async (db, id, n, max) => { id += now().slice(0, 10); await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(id, inDays(2)).run(); const g = await db.prepare('SELECT n FROM guard WHERE id = ?1').bind(id).first(), got = Math.max(0, Math.min(n, max - g.n)); if (got) await db.prepare('UPDATE guard SET n = n + ?2 WHERE id = ?1').bind(id, got).run(); return got; };
const perDay = async (db, id, max) => { id += now().slice(0, 10); await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(id, inDays(2)).run(); return !!(await db.prepare('UPDATE guard SET n = n + 1 WHERE id = ?1 AND n < ?2').bind(id, max).run()).meta.changes; };

export default {
  async fetch(req, env, ctx) {
    // counting every request would cost as much as the requests, so one in 20 counts for 20
    if (Math.random() < 1 / 20 || env.COUNT_ALL) ctx?.waitUntil(env.DB.prepare("INSERT INTO guard (id, n, until) VALUES (?1, ?2, ?3) ON CONFLICT (id) DO UPDATE SET n = n + ?2").bind('q:' + now().slice(0, 10), env.COUNT_ALL ? 1 : 20, inDays(40)).run().catch(() => {}));
    ctx?.waitUntil(mailMissed(env).catch(() => {}));
    try { return await handle(req, env); } catch (e) { console.error(e); return fail(500, 'The family server had a problem. Try again in a while.'); }
  }
};
async function handle(req, env) {
  const url = new URL(req.url), p = url.pathname, db = env.DB, get = req.method === 'GET', post = req.method === 'POST';
  if (!env.START_CODE || env.START_CODE.length < 16) return page('<h1>Almost ready</h1><p>Add a secret named START_CODE with at least 16 characters.</p>', 503);
  if (p === '/') return page('<h1>Family recipes</h1><p>This server is running. It is private: you need an invitation from the family to get in.</p><p><a href="/app/">Open your recipes</a></p>');
  if (p === '/version' && get) { await prepare(db); const have = await has(db); return json({ version: VERSION, guarded: GUARDS.every(g => have.has(nameOf(g))), open: await room(db, env) }); }
  // opening the link only shows it; it is used up when the person joins inside the app, because chat apps open links to preview them
  const land = p.match(/^\/(join|start)\/([A-Za-z0-9_-]{12,200})\/?$/);
  if (land && get) {
    await prepare(db); const start = land[1] === 'start';
    const i = await db.prepare('SELECT i.*, f.name FROM invites i LEFT JOIN families f ON f.id = i.family WHERE i.code = ?1 AND i.kind = ?2').bind(await print(land[2]), land[1]).first();
    if (!i && !start) return page('<h1>That link is not right</h1><p>Check that you copied all of it, or ask for a new one.</p>', 404);
    if (i && (i.used || i.until <= now())) return page('<h1>This invitation has been used or has run out</h1><p>Each one works once. Ask for a new one.</p>', 410);
    const go = `recipebox://${land[1]}/${url.host}/${land[2]}`, b1 = 'display:block;text-align:center;padding:18px;border-radius:10px;font-weight:bold;text-decoration:none;margin:14px 0;';
    if (/iPhone|iPad|iPod|Android/i.test(req.headers.get('User-Agent') || '')) return new Response(null, { status: 302, headers: { Location: `/app/#invite=${url.origin}/${land[1]}/${land[2]}`, 'Cache-Control': 'no-store' } });      // straight to the question for their name. Opening it uses nothing up.
    const web = `/app/#invite=${html(url.origin)}/${land[1]}/${land[2]}`, handy = /iPhone|iPad|iPod|Android|Macintosh|CrOS/i.test(req.headers.get('User-Agent') || '');      // these cannot open the Windows app
    return page(`<h1>${start ? 'Start your own family' : `Join ${html(i.name)}`}</h1><p>${i ? html(i.by) + ' invited you to ' : 'You can '}${start ? 'start a private place for your family\u2019s recipes.' : 'share recipes in Recipe Box.'}</p>${handy ? `
      <a href="${web}" style="${b1}background:#3e5c22;color:#fff">${start ? 'Start the family' : 'Join the family'}</a><p>It opens right here. There is nothing to install.</p><p style="color:#55604f;font-size:16px">Do you also have a Windows computer? Join here first. Then ask for another invitation, and open it on the computer.</p>` : `
      <a href="${html(go)}" style="${b1}background:#3e5c22;color:#fff">Open in Recipe Box on Windows</a><p><b>On a phone, a Mac, or anything else?</b> Use it right here in the browser. Nothing to install.</p><a href="${web}" style="${b1}border:2px solid #3e5c22;color:#2d4517">Use it in the browser</a><p><b>New to Recipe Box on Windows?</b> It is free. Install it first, then come back to this page and press the green button.</p><a href="${APP}" style="${b1}border:2px solid #3e5c22;color:#2d4517">Get Recipe Box</a>
      <p style="color:#55604f;font-size:16px">If the button does nothing, copy this page\u2019s address. In Recipe Box, press Family, then Join a family, and paste it there.</p>`}`);
  }
  // anyone who uses the app can write to its maker, also without a family. Only a server with feedback set up answers here, only its owner gets the notes, and the numbers are limited.
  if (post && p === '/feedback') {
    if (!canNote(env)) return fail(404, 'Not found'); const t = await req.text(); if (t.length > PIC_SIZE + 20_000) return fail(413, 'That is too long.'); let n; try { n = JSON.parse(t); } catch { return fail(400, 'That could not be read.'); }
    const bad = noteProblem(n); if (bad) return fail(400, bad); await prepare(db);
    for (const [id, max] of [[`fb:${await print('feedback' + now().slice(0, 10) + (req.headers.get('CF-Connecting-IP') || ''))}`, 12], [`fb:all${now().slice(0, 10)}`, 80]]) {
      await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(id, inDays(2)).run();
      if (!(await db.prepare('UPDATE guard SET n = n + 1 WHERE id = ?1 AND n < ?2').bind(id, max).run()).meta.changes) return fail(429, 'Thank you. That is enough for one day.');
    }
    const r = await sendNote(env, { text: String(n.text).trim().slice(0, 6000), info: String(n.info || '').slice(0, 3000), image: String(n.image || ''), who: clean(n.who, 60) || 'Someone', family: clean(n.family, 60) || 'no family', ...extraOf(n) });
    return r.ok ? json({ sent: true }) : fail(502, 'That could not be sent. Try again later.');
  }
  // a link that did not become a recipe. The app tells this by itself, so nothing goes along that says who it was. Every server passes it to the maker of the app, once.
  if (post && p === '/missed') {
    const t = await req.text(); if (t.length > 20_000) return fail(413, 'That is too long.'); let n; try { n = JSON.parse(t); } catch { return fail(400, 'That could not be read.'); }
    const m = missedOf(n, env); if (!m) return fail(400, 'That is not a link.'); await prepare(db); const to = await makerAt(env), passed = n.passed === true, here = canNote(env) && (passed || !to || to === url.origin);
    if (!here && (passed || !to || to === url.origin)) return fail(404, 'Not found');
    if (!await perDay(db, `miss:${await print('missed' + now().slice(0, 10) + (req.headers.get('CF-Connecting-IP') || ''))}`, 60) || !await perDay(db, 'miss:all', 400)) return fail(429, 'That is enough for one day.');
    if (!here) return await passOn(to, { ...m, passed: true }, '/missed') ? json({}) : fail(502, 'That could not be sent.');
    await keepMissed(db, m); if (env.TEST_HOSTS && n.now) return json({ mailed: await mailMissed(env, true) }); return json({});
  }
  if (!p.startsWith('/v2/')) return fail(404, 'Not found');
  const text = req.body ? await req.text() : '';
  const pic = p.match(/^\/v2\/recipes\/([a-z0-9]{6,40})\/pictures\/([0-9a-f]{32})$/);        // a picture travels as plain base64 text, not JSON
  if (text.length > (pic ? PIC_SIZE : p === '/v2/feedback' ? PIC_SIZE + 20_000 : p === '/v2/listen' ? 1_500_000 : p === '/v2/see' ? 1_600_000 : p.startsWith('/v2/shelf/') ? SHELF_SIZE : MAX_SIZE)) return fail(413, 'That is too long to share.');
  let b = {}; if (text && !pic) { try { b = JSON.parse(text); } catch { return fail(400, 'That could not be read.'); } if (!b || typeof b !== 'object') return fail(400, 'That could not be read.'); }
  // a timer is known only to the phone that made it, so its long random name is enough to stop it
  if (post && p === '/v2/timers/stop') { if (env.TIMERS && /^[A-Za-z0-9_-]{22,60}$/.test(b.id || '')) await env.TIMERS.get(env.TIMERS.idFromName(b.id)).fetch('https://timer/', { method: 'POST', body: '{"stop":true}' }); return json({}); }
  await prepare(db);

  const from = async () => (await print('net' + (req.headers.get('CF-Connecting-IP') || ''))).slice(0, 32), bearer = (req.headers.get('Authorization') || '').replace(/^Bearer /, '');
  // someone who uses the web version by themselves, without a family, may bring in recipes from websites as well. Only from this server's own page, and not many.
  if (post && p === '/v2/open/page') {
    if (req.headers.get('Origin') !== url.origin && !env.TEST_HOSTS) return fail(403, 'Not allowed');
    if (!await perDay(db, 'page1:' + await from(), 30) || !await perDay(db, 'page1:all', 400)) return fail(429, 'That is a lot of websites for one day. Try again tomorrow.');
    const r = await getPage(env, clean(b.url, 2000)); return r.res || fail(r.status, r.error, { blocked: r.blocked });
  }
  if (post && p === '/v2/open/picture') {
    if (req.headers.get('Origin') !== url.origin && !env.TEST_HOSTS) return fail(403, 'Not allowed');
    if (!await perDay(db, 'pic1:' + await from(), 150) || !await perDay(db, 'pic1:all', 2000)) return fail(429, 'That is a lot of photos for one day. Try again tomorrow.');
    return await getPicture(env, clean(b.url, 3000)) || fail(502, 'That photo could not be opened.');
  }
  // what is in a food, for people without a family on a server. What is already kept here costs nothing; new foods are few for each address.
  if (post && p === '/v2/open/nutrition') {
    const w = 'net' + await from(); if (!await perDay(db, 'eat1:' + w, 400)) return fail(429, 'That is a lot for one day. Try again tomorrow.');
    return json(await nutrition(env, db, b.foods, n => some(db, 'usda1:' + w, n, 60)));
  }
  // short codes could be guessed at, so each address gets few tries, and everyone together not many more. With 650 billion codes, that finds nothing.
  if (post && ['/v2/look', '/v2/join', '/v2/start', '/v2/link', '/v2/asks/new'].includes(p) && b.code != null && String(b.code).length < 12) {
    b.code = String(b.code).toUpperCase().replace(/[^0-9A-Z]/g, '');
    if (!await perDay(db, 'code:' + await from(), 60) || !await perDay(db, 'code:all', 4000)) return fail(429, 'Too many codes were tried today. Use the link instead, or try again tomorrow.');
  }
  // what an invitation is for, without using it up
  if (post && p === '/v2/look') {
    const i = await db.prepare('SELECT i.by, i.kind, f.name FROM invites i LEFT JOIN families f ON f.id = i.family WHERE i.code = ?1 AND i.used IS NULL AND i.until > ?2').bind(await print(clean(b.code, 200)), now()).first();
    return i ? json({ kind: i.kind, by: i.by, family: i.name || '' }) : fail(404, 'This invitation has been used or has run out. Each one works once. Ask for a new one.');
  }
  // "that is me, on another device". Whoever asks waits here, and gets in only after a yes on a device that is already theirs.
  if (post && p === '/v2/asks/new') {
    const key = clean(b.key, 100), i = await db.prepare("SELECT family FROM invites WHERE code = ?1 AND kind = 'join' AND used IS NULL AND until > ?2").bind(await print(clean(b.code, 200)), now()).first();
    if (!i || key.length < 30) return fail(403, 'That invitation has been used, has run out, or is not right. Ask for a new one.');
    const { results: M } = await db.prepare('SELECT id, name FROM members WHERE family = ?1 AND gone IS NULL').bind(i.family).all(), m = M.find(x => plainName(x.name) === plainName(clean(b.me)));
    if (!m) return fail(404, 'Nobody in this family has that name.'); if (!await perDay(db, 'ask:' + m.id, 10)) return fail(429, 'That was tried too often today. Try again tomorrow.');
    await db.prepare('INSERT INTO asks (id, family, member, key, name, grp, at, until) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8)').bind(newId(), i.family, m.id, await print(key), clean(b.name, 40) || 'Phone or browser', clean(b.group, 40) || newId(), now(), new Date(Date.now() + 9e5).toISOString()).run(); return json({});
  }
  if (post && p === '/v2/asks/state') {
    const a = await db.prepare('SELECT a.*, f.name AS fname, m.name AS mname, m.role AS mrole FROM asks a JOIN families f ON f.id = a.family JOIN members m ON m.id = a.member AND m.gone IS NULL WHERE a.key = ?1').bind(await print(clean(b.key, 100))).first();
    if (!a || a.answer === 'no' || !a.answer && a.until <= now()) return json({ state: 'no' }); if (!a.answer) return json({ state: 'wait' });
    return json({ state: 'yes', family: { id: a.family, name: a.fname }, key: clean(b.key, 100), role: a.mrole, admin: false, creator: await creatorOf(db, a.family) === a.member, me: a.mname, person: await personOf(db, a.member) });
  }

  if (post && (p === '/v2/start' || p === '/v2/join')) {
    const me = clean(b.me), kind = p.slice(4), code = clean(b.code, 200), fp = await print(code), t = now();
    if (!me) return fail(400, 'Type your name first.');
    const isStarter = kind === 'start' && fp === await print(env.START_CODE), name = clean(b.name), anyone = kind === 'start' && code === 'open-to-anyone';
    if (kind === 'start') {
      if (!name) return fail(400, 'Give the family a name.');
      if ((await db.prepare('SELECT COUNT(*) AS n FROM families').first()).n >= MAX_FAMILIES) return fail(403, 'This server is full.');
    }
    if (anyone && (!await room(db, env) || !await perDay(db, 'open:' + await from(), 3))) return fail(403, 'This server is not taking new families right now.');
    const inv = isStarter || anyone ? null : await db.prepare('SELECT * FROM invites WHERE code = ?1 AND kind = ?2 AND used IS NULL AND until > ?3').bind(fp, kind, t).first();
    if (!isStarter && !anyone && !inv) return fail(403, 'That invitation has been used, has run out, or is not right. Ask for a new one.');
    if (kind === 'join') {
      const { results: M } = await db.prepare('SELECT name FROM members WHERE family = ?1 AND gone IS NULL').bind(inv.family).all();
      if (M.length >= MAX_PEOPLE) return fail(403, 'This family is full.');
      if (M.some(m => plainName(m.name) === plainName(me))) return fail(409, `Someone in this family is already called ${me}. Add a last name or an initial.`, { same: true });
    }
    // one use only, even if two people try at the same moment
    if (inv && !(await db.prepare('UPDATE invites SET used = ?2 WHERE code = ?1 AND used IS NULL').bind(fp, t).run()).meta.changes) return fail(403, 'That invitation has already been used.');
    if (kind === 'join') return join(db, await db.prepare('SELECT id, name FROM families WHERE id = ?1').bind(inv.family).first(), me, inv.role, false, false, await whoIs(db, bearer, b.pid));
    const f = { id: newId(), name }; await db.prepare('INSERT INTO families (id, name, at) VALUES (?1, ?2, ?3)').bind(f.id, name, t).run();
    if (anyone) await db.prepare('INSERT INTO visitors (family, at) VALUES (?1, ?2)').bind(f.id, t).run();
    await note(db, f.id, me, 'started the family'); return join(db, f, me, 'owner', isStarter, true, await whoIs(db, bearer, b.pid));
  }
  // a phone or browser that belongs to someone already in the family: its own key, which can be taken away by itself
  if (post && p === '/v2/link') {
    const fp = await print(clean(b.code, 200)), t = now(), i = await db.prepare("SELECT i.*, f.name AS fname, m.name AS mname, m.role AS mrole FROM invites i JOIN families f ON f.id = i.family JOIN members m ON m.id = i.note AND m.gone IS NULL WHERE i.code = ?1 AND i.kind = 'device' AND i.used IS NULL AND i.until > ?2").bind(fp, t).first();
    if (!i || !(await db.prepare('UPDATE invites SET used = ?2 WHERE code = ?1 AND used IS NULL').bind(fp, t).run()).meta.changes) return fail(403, 'That link has been used or has run out. Make a new one on your computer.');
    const key = secret(32); await db.prepare('INSERT INTO devices (id, family, member, key, name, at, grp) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(newId(), i.family, i.note, await print(key), clean(b.name, 40) || 'Phone or browser', t, clean(b.group, 40)).run();
    const out = { family: { id: i.family, name: i.fname }, key, role: i.mrole, admin: false, creator: await creatorOf(db, i.family) === i.note, me: i.mname, person: await personOf(db, i.note) };
    if (String(b.code).length < 12) {                      // a code is for the person, so their other families on this server come along
      out.more = []; for (const m of (await db.prepare('SELECT m.id, m.family, m.name, m.role, f.name AS fname FROM persons p JOIN members m ON m.id = p.member AND m.gone IS NULL JOIN families f ON f.id = m.family WHERE p.person = ?1 AND m.id <> ?2 LIMIT 20').bind(out.person, i.note).all()).results) {
        const k = secret(32); await db.prepare('INSERT INTO devices (id, family, member, key, name, at, grp) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(newId(), m.family, m.id, await print(k), clean(b.name, 40) || 'Phone or browser', t, clean(b.group, 40)).run();
        out.more.push({ family: { id: m.family, name: m.fname }, key: k, role: m.role, admin: false, creator: await creatorOf(db, m.family) === m.id, me: m.name, person: out.person });
      }
    }
    return json(out);
  }
  // for the person who runs the server, if a family loses its only owner
  if (post && p === '/v2/recover') {
    if (await print(clean(b.code, 200)) !== await print(env.START_CODE)) return fail(403, 'Not allowed');
    const f = await db.prepare('SELECT id, name FROM families WHERE id = ?1').bind(clean(b.family)).first();
    return f ? json({ family: f, ...await invite(db, { kind: 'join', family: f.id, role: 'creator', by: 'server' }) }) : fail(404, 'No such family');
  }

  if (post && p.startsWith('/v2/helper/')) return forHelper(req, env, db, p, b);
  // the Share button of a phone. Its key can do this and nothing else.
  if (post && p === '/v2/share') {
    const s = await db.prepare('SELECT s.family, s.member FROM sharers s JOIN members m ON m.id = s.member AND m.gone IS NULL WHERE s.key = ?1').bind(await print(clean(url.searchParams.get('k') || b.key, 100))).first(); if (!s) return fail(401, 'This shortcut is not connected any more. Set it up again in Recipe Box.');
    const r = await errand(db, env, s.family, s.member, typeof b.link === 'string' ? b.link : JSON.stringify(b.link ?? '')); return r.ok ? json({ said: 'Saved. The recipe will be in Recipe Box in a moment.' }) : r;
  }

  const key = (req.headers.get('Authorization') || '').replace(/^Bearer /, '');
  const kf = await print(key), who0 = 'SELECT m.*, f.name AS family_name FROM members m JOIN families f ON f.id = m.family WHERE m.gone IS NULL AND ';
  let me = key.length > 20 && await db.prepare(who0 + 'm.key = ?1').bind(kf).first();
  if (!me && key.length > 20) {                            // a phone acts for its person, but never as the server owner
    const d = await db.prepare('SELECT id, member FROM devices WHERE key = ?1').bind(kf).first();
    me = d && await db.prepare(who0 + 'm.id = ?1').bind(d.member).first(); if (me) { me.boss = me.admin; me.admin = 0; me.device = d.id; }
  }
  if (!me) return fail(401, 'You are not in this family any more. Ask an owner for a new invitation.', { gone: true });
  const F = me.family, owner = me.role === 'owner', people = async () => (await db.prepare('SELECT m.id, m.name, m.role, m.at, COALESCE(p.person, m.id) AS person FROM members m LEFT JOIN persons p ON p.member = m.id WHERE m.family = ?1 AND m.gone IS NULL ORDER BY m.at').bind(F).all()).results;

  // phones and browsers. A lost phone cannot lock out the others, hand the family over or delete it.
  if (me.device && post && ['/v2/devices/remove', '/v2/people/creator', '/v2/close'].includes(p)) return fail(403, 'Do that on your computer.');
  if (me.device && post && p === '/v2/leave') { await db.prepare('DELETE FROM devices WHERE id = ?1').bind(me.device).run(); return json({}); }
  if (get && p === '/v2/devices') return json({ devices: (await db.prepare('SELECT name, at, grp FROM devices WHERE member = ?1 ORDER BY at').bind(me.id).all()).results });
  if (post && p === '/v2/devices') {
    if ((await db.prepare('SELECT COUNT(*) AS n FROM devices WHERE member = ?1').bind(me.id).first()).n >= 20) return fail(403, 'That is a lot of phones. Remove one you no longer use first.');
    const code = b.easy === true ? short() : secret(18), until = new Date(Date.now() + 36e5).toISOString();
    await db.prepare("INSERT INTO invites (code, kind, family, role, by, note, at, until) VALUES (?1, 'device', ?2, 'member', ?3, ?4, ?5, ?6)").bind(await print(code), F, me.name, me.id, now(), until).run(); return json({ code, until });
  }
  if (post && p === '/v2/devices/remove') { await db.prepare('DELETE FROM devices WHERE member = ?1 AND grp = ?2').bind(me.id, clean(b.group, 40)).run(); return json({}); }
  // links to posts, for the helper of this server
  if (post && p === '/v2/home') return errand(db, env, F, me.id, b.url, b.id);
  if (get && p === '/v2/home') return json({ on: awake(await homeOf(db, env)), errands: (await db.prepare('SELECT id, url, at, state, why FROM errands WHERE member = ?1 ORDER BY at LIMIT 100').bind(me.id).all()).results });
  if (get && p.startsWith('/v2/home/')) { const e = await db.prepare("SELECT url, final, page FROM errands WHERE id = ?1 AND member = ?2 AND state = 'done'").bind(p.slice(9), me.id).first(); return e ? json(e) : fail(404, 'Not found'); }
  if (post && p === '/v2/home/clear') { const r = await db.prepare("DELETE FROM errands WHERE id = ?1 AND member = ?2").bind(clean(b.id, 40), me.id).run(); return json({ cleared: r.meta.changes }); }
  if (post && p === '/v2/share/new') { const k = secret(24); await db.batch([db.prepare('DELETE FROM sharers WHERE member = ?1 AND at <= (SELECT at FROM sharers WHERE member = ?1 ORDER BY at DESC LIMIT 1 OFFSET 4)').bind(me.id), db.prepare('INSERT INTO sharers (key, family, member, at) VALUES (?1, ?2, ?3, ?4)').bind(await print(k), F, me.id, now())]); return json({ key: k }); }
  if (p.startsWith('/v2/admin/')) return admin(req, env, db, me, p, b);
  const top = await creatorOf(db, F), creator = top === me.id, paused = !!await db.prepare('SELECT 1 FROM paused WHERE family = ?1').bind(F).first();
  if (post && p === '/v2/asks/answer') {
    const a = await db.prepare("SELECT * FROM asks WHERE id = ?1 AND member = ?2 AND answer = '' AND until > ?3").bind(clean(b.id, 40), me.id, now()).first(); if (!a) return fail(404, 'That question is too old. Try again on the other device.');
    if (!(await db.prepare("UPDATE asks SET answer = ?2 WHERE id = ?1 AND answer = ''").bind(a.id, b.yes === true ? 'yes' : 'no').run()).meta.changes) return json({});
    if (b.yes === true) await db.prepare('INSERT INTO devices (id, family, member, key, name, at, grp) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(newId(), F, me.id, a.key, a.name, now(), a.grp).run(); return json({});
  }
  // a new name. What this person wrote before follows, because it is kept by number.
  if (post && p === '/v2/people/me') {
    const n = clean(b.name); if (!n) return fail(400, 'Type your name first.'); if (n === me.name) return json({ name: n });
    if ((await people()).some(m => m.id !== me.id && plainName(m.name) === plainName(n))) return fail(409, `Someone in ${me.family_name} is already called ${n}. Add a last name or an initial.`);
    await db.prepare('UPDATE members SET name = ?3 WHERE family = ?1 AND id = ?2').bind(F, me.id, n).run(); await note(db, F, me.name, 'is now called ' + n); return json({ name: n });
  }
  if (get && p === '/v2/me') {
    await db.prepare('INSERT INTO lately (member, day) VALUES (?1, ?2) ON CONFLICT (member) DO UPDATE SET day = ?2 WHERE day <> ?2').bind(me.id, now().slice(0, 10)).run();
    await finishClosing(db); const c = await db.prepare('SELECT until FROM closing WHERE family = ?1').bind(F).first();
    const all = (await db.prepare('SELECT COALESCE(p.person, m.id) AS id, m.name FROM members m LEFT JOIN persons p ON p.member = m.id WHERE m.family = ?1 ORDER BY m.gone IS NULL, m.at').bind(F).all()).results;
    const asks = (await db.prepare("SELECT id, name, at FROM asks WHERE member = ?1 AND answer = '' AND until > ?2").bind(me.id, now()).all()).results;
    return json({ person: await personOf(db, me.id), people: Object.fromEntries(all.map(x => [x.id, x.name])), asks, family: { id: F, name: me.family_name }, me: me.name, role: me.role, admin: !!me.admin, boss: !!(me.admin || me.boss), creator, server: SERVER, version: VERSION, mail: canMail(env), lock: !!(me.admin || me.boss) && adminReady(env), closing: c?.until || '', paused, timers: !!env.TIMERS, feedback: canNote(env) || await makerAt(env) ? 2 : 0, ai: canAI(env), translate: canAI(env), home: await homeOf(db, env) });
  }
  // a few things are limited to so many a day for each person, so a stolen key could not be used to bother anyone else
  const spare = async (what, max) => { const id = `${what}:${me.id}${now().slice(0, 10)}`; await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(id, inDays(2)).run(); return !!(await db.prepare('UPDATE guard SET n = n + 1 WHERE id = ?1 AND n < ?2').bind(id, max).run()).meta.changes; };
  if (post && p === '/v2/page') { if (!await spare('page', 150)) return fail(429, 'That is a lot of websites for one day. Try again tomorrow.'); const r = await getPage(env, clean(b.url, 2000)); return r.res || fail(r.status, r.error, { blocked: r.blocked }); }
  if (post && p === '/v2/picture') { if (!await spare('picture', 600)) return fail(429, 'That is a lot of photos for one day. Try again tomorrow.'); return await getPicture(env, clean(b.url, 3000)) || fail(502, 'That photo could not be opened.'); }
  if (get && p === '/v2/food') return json(await food(env, db, clean(url.searchParams.get('q'), 80), n => some(db, 'food:' + me.id, n, 300)));
  if (post && p === '/v2/nutrition') return json(await nutrition(env, db, b.foods, n => some(db, 'food:' + me.id, n, 300)));
  // reading a post a second time, and hearing what is said in a video. The day's limits are for the whole server, so it stays inside what Cloudflare gives for free.
  const shared = async (what, max) => { const id = `${what}:all${now().slice(0, 10)}`; await db.prepare('INSERT OR IGNORE INTO guard (id, n, until) VALUES (?1, 0, ?2)').bind(id, inDays(2)).run(); return !!(await db.prepare('UPDATE guard SET n = n + 1 WHERE id = ?1 AND n < ?2').bind(id, max).run()).meta.changes; };
  if (post && p === '/v2/video') { if (!canAI(env)) return fail(404, 'This server cannot do that yet.'); if (!await spare('video', 20)) return fail(429, 'That is all for today. It works again tomorrow.'); return await getVideo(env, clean(b.url, 3000)) || fail(502, 'The video could not be opened.'); }
  if (post && (p === '/v2/read' || p === '/v2/listen' || p === '/v2/see')) {
    if (!canAI(env)) return fail(404, 'This server cannot do that yet.'); const ear = p === '/v2/listen', eye = p === '/v2/see', used = 'That is all for today. It works again tomorrow.';
    if (eye ? !Array.isArray(b.images) || !b.images.length || b.images.length > 4 || !b.images.every(x => typeof x === 'string' && /^\/9j\/[A-Za-z0-9+/]{100,}=*$/.test(x)) : ear ? !/^[A-Za-z0-9+/]{200,}=*$/.test(b.audio || '') : !clean(b.written, 9000) && !clean(b.spoken, 15000)) return fail(400, 'There is nothing to read.');
    if (!await spare(eye ? 'eye' : ear ? 'ear' : 'read', eye ? 25 : 40) || !await shared(eye ? 'eye' : ear ? 'ear' : 'read', eye ? 80 : ear ? 100 : 220)) return fail(429, used);
    const pay = purse(db, now().slice(0, 10), inDays(2)), r = eye ? await readPhotos(env, pay, b.images) : ear ? await listen(env, pay, b.audio) : await readPost(env, pay, String(b.written || '').slice(0, 7000), String(b.spoken || '').slice(0, 12000));
    return r.text != null ? json({ text: r.text }) : fail(r.full ? 429 : 502, r.full ? used : 'That did not work this time.');
  }
  if (post && p === '/v2/translate') {
    if (!canAI(env)) return fail(404, 'This server cannot do that yet.'); const used = 'That is all for today. It works again tomorrow.', L = Array.isArray(b.lines) ? b.lines.slice(0, 101).map(l => ({ k: l?.k, t: typeof l?.t === 'string' ? l.t.replace(/\s+/g, ' ').trim() : '' })) : [];
    if (!Object.hasOwn(TONGUES, String(b.to)) || !L.length || L.length > 100 || !L.every(l => LINES.includes(l.k) && l.t) || L.reduce((n, l) => n + l.t.length, 0) > 7000) return fail(400, 'There is nothing to translate.');
    if (!await spare('tongue', 80) || !await shared('tongue', 250)) return fail(429, used);
    const r = await translate(env, purse(db, now().slice(0, 10), inDays(2)), b.to, L); return r.lines ? json({ lines: r.lines }) : fail(r.full ? 429 : 502, r.full ? used : 'That did not work this time. Try again.');
  }
  if (post && p === '/v2/feedback') {
    const info = [b.info, b.screen && 'Screen: ' + clean(b.screen, 200)].filter(Boolean).join('\n').slice(0, 3000), bad = noteProblem(b), to = await makerAt(env);      // "screen" is from version 1.9 and 1.10 on a phone
    if (!to && !canNote(env)) return fail(404, 'Feedback is not set up on this server.'); if (bad) return fail(400, bad); if (!await spare('note', 20)) return fail(429, 'Thank you. That is enough for one day.');
    const note = { text: String(b.text).trim().slice(0, 6000), info, image: String(b.image || ''), who: me.name, family: me.family_name, ...extraOf(b) };
    if (to && to !== url.origin && await passOn(to, note)) return json({ sent: true });
    const r = canNote(env) ? await sendNote(env, note) : { ok: false }, lacks = me.admin && to === url.origin && needs(env);
    return r.ok ? json({ sent: true }) : fail(502, lacks ? `Your server cannot send feedback yet: ${lacks}. In Cloudflare, open your server, then Settings, then Variables and Secrets.` : 'That could not be sent. Try again later.' + (me.admin && r.why ? ' The email service said: ' + r.why : ''));
  }
  if (get && p === '/v2/push') return env.TIMERS ? json({ key: (await pushKeys(db)).public }) : fail(404, 'Timers are not set up on this server.');
  if (post && p === '/v2/timers') {
    const s = b.sub, at = Number(b.at);
    if (!env.TIMERS) return fail(404, 'Timers are not set up on this server.');
    if (!/^[A-Za-z0-9_-]{22,60}$/.test(b.id || '') || !(at > Date.now() - 5000 && at < Date.now() + 864e5 * 2) || !s || !pushHost(s.endpoint, env) || String(s.endpoint).length > 1000 || !/^[A-Za-z0-9_-]{80,100}=?$/.test(s.keys?.p256dh || '') || !/^[A-Za-z0-9_-]{16,40}={0,2}$/.test(s.keys?.auth || '')) return fail(400, 'That timer could not be set.');
    if (!await spare('timer', 200)) return fail(429, 'That is a lot of timers for one day.');
    await env.TIMERS.get(env.TIMERS.idFromName(b.id)).fetch('https://timer/', { method: 'POST', body: JSON.stringify({ id: b.id, at, label: clean(b.label, 120) || 'Recipe Box timer', sub: { endpoint: s.endpoint, keys: { p256dh: s.keys.p256dh, auth: s.keys.auth } }, origin: url.origin }) }); return json({});
  }
  if (!get && paused && p !== '/v2/keep' && p !== '/v2/leave') return fail(403, 'The person who runs this server has paused this family. Your recipes are safe.');
  if (get && p === '/v2/people') return json({ you: me.id, creator: top, people: await people(), events: owner ? (await db.prepare('SELECT at, who, what FROM events WHERE family = ?1 ORDER BY seq DESC LIMIT 40').bind(F).all()).results : [], invites: owner ? (await db.prepare('SELECT substr(code, 1, 16) AS id, note, by, until FROM invites WHERE family = ?1 AND kind = \'join\' AND used IS NULL AND until > ?2 ORDER BY at').bind(F, now()).all()).results : [] });
  if (post && p === '/v2/invites') {
    if (b.kind === 'start') return me.admin ? json(await invite(db, { kind: 'start', by: me.name, note: clean(b.note), easy: b.easy === true })) : fail(403, 'Only the person who runs this server can do that.');
    if (!owner) return fail(403, 'Only an owner can invite people.');
    const v = await invite(db, { kind: 'join', family: F, by: me.name, note: clean(b.note), easy: b.easy === true }); await note(db, F, me.name, 'made an invitation'); return json(v);
  }
  if (post && p === '/v2/invites/mail') {
    if (!owner || !canMail(env)) return fail(403, 'This server does not send email.');
    if (!await db.prepare('SELECT 1 FROM invites WHERE code = ?1 AND family = ?2 AND used IS NULL AND until > ?3').bind(await print(clean(b.code, 200)), F, now()).first()) return fail(404, 'That invitation has been used or has run out.');
    const no = await mail(env, db, F, clean(b.email, 200), me.name, me.family_name, `${url.origin}/join/${clean(b.code, 200)}`); return no ? fail(400, no) : json({});
  }
  if (post && ['/v2/invites/cancel', '/v2/people/remove', '/v2/people/owner', '/v2/name'].includes(p) && !owner) return fail(403, 'Only an owner can do that.');
  if (post && p === '/v2/invites/cancel') { await db.prepare('UPDATE invites SET used = ?3 WHERE family = ?1 AND substr(code, 1, 16) = ?2 AND used IS NULL').bind(F, clean(b.id), 'cancelled').run(); return json({}); }
  if (post && p === '/v2/name') { const n = clean(b.name); if (!n) return fail(400, 'Give the family a name.'); await db.prepare('UPDATE families SET name = ?2 WHERE id = ?1').bind(F, n).run(); return json({}); }
  if (post && ['/v2/people/creator', '/v2/close', '/v2/keep'].includes(p) && !creator) return fail(403, 'Only the person who created this family can do that.');
  if (post && p === '/v2/people/creator') {
    const who = clean(b.id); if (!(await db.prepare("UPDATE members SET role = 'owner' WHERE family = ?1 AND id = ?2 AND gone IS NULL").bind(F, who).run()).meta.changes) return fail(404, 'No such person');
    await db.prepare('INSERT OR REPLACE INTO creators (family, member) VALUES (?1, ?2)').bind(F, who).run(); await note(db, F, me.name, 'handed the family to ' + ((await people()).find(m => m.id === who)?.name || '')); return json({});
  }
  if (post && p === '/v2/close') {
    if (clean(b.name) !== me.family_name) return fail(400, 'Type the name of the family exactly.');
    const until = inDays(TRASH_DAYS); await db.prepare('INSERT OR IGNORE INTO closing (family, by, at, until) VALUES (?1, ?2, ?3, ?4)').bind(F, me.name, now(), until).run(); await note(db, F, me.name, 'asked for the family to be deleted in 30 days'); return json({ until });
  }
  if (post && p === '/v2/keep') { await db.prepare('DELETE FROM closing WHERE family = ?1').bind(F).run(); await note(db, F, me.name, 'cancelled deleting the family'); return json({}); }
  if (post && p === '/v2/people/owner') { await db.prepare("UPDATE members SET role = 'owner' WHERE family = ?1 AND id = ?2 AND gone IS NULL").bind(F, clean(b.id)).run(); return json({}); }
  if (post && (p === '/v2/people/remove' || p === '/v2/leave')) {
    const who = p === '/v2/leave' ? me.id : clean(b.id), all = await people(), them = all.find(m => m.id === who);
    if (!them) return fail(404, 'No such person');
    if (who !== me.id && (who === top || (them.role === 'owner' && !creator))) return fail(403, 'Only the person who created this family can remove an owner.');
    await note(db, F, me.name, who === me.id ? 'left' : 'removed ' + them.name);
    if (all.length > 1 && !all.some(m => m.role === 'owner' && m.id !== who)) return fail(409, 'Make someone else an owner first, so the family still has one.');
    await db.prepare('UPDATE members SET gone = ?3 WHERE family = ?1 AND id = ?2 AND gone IS NULL').bind(F, who, now()).run(); await db.prepare('DELETE FROM devices WHERE member = ?1').bind(who).run(); return json({});
  }

  const busy = async table => {     // looks at when this family's change 3,000 places back happened
    const old = await db.prepare(`SELECT at FROM ${table} WHERE family = ?1 ORDER BY seq DESC LIMIT 1 OFFSET ${PER_DAY}`).bind(F).first();
    return old && old.at > new Date(Date.now() - 864e5).toISOString();
  };
  const after = Math.max(0, parseInt(url.searchParams.get('after')) || 0);
  if (get && p === '/v2/recipes') {
    const { results } = await db.prepare(`SELECT r.*, (SELECT name FROM members WHERE id = r.member) AS now FROM versions r WHERE family = ?1 AND seq > ?2
      AND NOT EXISTS (SELECT 1 FROM versions n WHERE n.family = r.family AND n.id = r.id AND n.rev > r.rev) ORDER BY seq LIMIT 50`).bind(F, after).all();
    return json({ recipes: results.map(out), more: results.length === 50 });
  }
  // the trash
  if (get && p === '/v2/trash') {
    await emptyTrash(db, F);
    return json({ trash: (await db.prepare('SELECT id, title, by, at, until FROM trash WHERE family = ?1 ORDER BY at DESC LIMIT 500').bind(F).all()).results, gone: (await db.prepare('SELECT id FROM gone WHERE family = ?1').bind(F).all()).results.map(x => x.id) });
  }
  // pictures: only JPEG, and the name is the fingerprint of what is inside, so one can never be swapped for another
  if (pic && get) {
    const r = await db.prepare('SELECT data FROM pictures WHERE family = ?1 AND recipe = ?2 AND id = ?3').bind(F, pic[1], pic[2]).first();
    return r ? new Response(r.data, { headers: { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } }) : fail(404, 'No such picture');
  }
  if (pic && req.method === 'PUT') {
    if (!text.startsWith('/9j/') || !/^[A-Za-z0-9+/]+={0,2}$/.test(text) || (await print(text)).slice(0, 32) !== pic[2]) return fail(400, 'That is not a picture this server can keep.');
    if (await db.prepare('SELECT 1 FROM trash WHERE family = ?1 AND id = ?2 UNION SELECT 1 FROM gone WHERE family = ?1 AND id = ?2').bind(F, pic[1]).first()) return fail(410, 'That recipe was deleted from this family.');
    if (await db.prepare('SELECT 1 FROM pictures WHERE family = ?1 AND recipe = ?2 AND id = ?3').bind(F, pic[1], pic[2]).first()) return json({});
    const q = await db.prepare('SELECT COUNT(*) AS f, COALESCE(SUM(recipe = ?2), 0) AS r FROM pictures WHERE family = ?1').bind(F, pic[1]).all(), n = q.results[0];
    const few = await db.prepare('SELECT 1 FROM visitors WHERE family = ?1').bind(F).first();
    if (n.f >= (few ? 120 : PICS_PER_FAMILY) || n.r >= PICS_PER_RECIPE) return fail(403, 'This family has no room for more pictures.');
    if ((q.meta?.size_after || 0) > (Number(env.TEST_PICS_FULL) || PICS_FULL)) return fail(403, 'The family’s server has no room for more pictures. Recipes still go through.');
    await db.prepare('INSERT OR IGNORE INTO pictures (family, recipe, id, member, at, data) VALUES (?1, ?2, ?3, ?4, ?5, ?6)').bind(F, pic[1], pic[2], me.id, now(), text).run(); return json({});
  }
  const x = p.match(/^\/v2\/recipes\/([a-z0-9]{6,40})\/(trash|restore)$/);
  if (x && post) {
    if (!creator) return fail(403, 'Only the person who created this family can delete a recipe or bring it back.');
    if (x[2] === 'restore') { const was = await db.prepare('SELECT title FROM trash WHERE family = ?1 AND id = ?2').bind(F, x[1]).first(); if (!was) return fail(404, 'That recipe is not in the trash.'); await db.prepare('DELETE FROM trash WHERE family = ?1 AND id = ?2').bind(F, x[1]).run(); await note(db, F, me.name, 'brought back ' + was.title); return json({}); }
    const v = await db.prepare('SELECT data FROM versions WHERE family = ?1 AND id = ?2 ORDER BY rev DESC LIMIT 1').bind(F, x[1]).first(); if (!v) return fail(404, 'No such recipe');
    const title = clean(JSON.parse(v.data).title, 200), until = inDays(TRASH_DAYS);
    if ((await db.prepare('INSERT OR IGNORE INTO trash (family, id, title, by, at, until) VALUES (?1, ?2, ?3, ?4, ?5, ?6)').bind(F, x[1], title, me.name, now(), until).run()).meta.changes) await note(db, F, me.name, 'deleted ' + title);
    return json({ until });
  }
  // cookbooks, styles and lists. Only their owner can change one. Others see it only while it is shared.
  if (get && p === '/v2/shelf') {
    const { results } = await db.prepare('SELECT * FROM shelf WHERE family = ?1 AND seq > ?2 ORDER BY seq LIMIT 20').bind(F, after).all();
    return json({ shelf: results.map(r => { const mine = r.member === me.id, see = mine || r.shared; return { kind: r.kind, id: r.id, seq: r.seq, by: r.by, mine, shared: !!r.shared, data: see ? JSON.parse(r.data) : null }; }), more: results.length === 20 });
  }
  const h = p.match(/^\/v2\/shelf\/(book|theme|list)\/([a-z0-9]{6,40})$/);
  if (h && req.method === 'PUT') {
    if (b.data !== null && (typeof b.data !== 'object' || Array.isArray(b.data))) return fail(400, 'That could not be kept.');
    const was = await db.prepare('SELECT member FROM shelf WHERE family = ?1 AND kind = ?2 AND id = ?3').bind(F, h[1], h[2]).first();
    if (was && was.member !== me.id) return fail(403, 'Only the person who made that can change it.');
    if (!was && (await db.prepare('SELECT COUNT(*) AS n FROM shelf WHERE family = ?1 AND member = ?2').bind(F, me.id).first()).n >= 300) return fail(403, 'There is no room for more. Delete a few first.');
    if (!await spare('shelf', 2000)) return fail(429, 'Too many changes today. Try again tomorrow.');
    const r = await db.prepare(`INSERT INTO shelf (family, kind, id, member, by, shared, seq, at, data) VALUES (?1, ?2, ?3, ?4, ?5, ?6, (SELECT COALESCE(MAX(seq), 0) + 1 FROM shelf WHERE family = ?1), ?7, ?8)
      ON CONFLICT (family, kind, id) DO UPDATE SET by = excluded.by, shared = excluded.shared, seq = excluded.seq, at = excluded.at, data = excluded.data WHERE member = excluded.member RETURNING seq`).bind(F, h[1], h[2], me.id, me.name, b.shared && h[1] === 'theme' ? 1 : 0, now(), JSON.stringify(b.data)).first();
    return json({ seq: r?.seq || 0 });
  }
  const m = p.match(/^\/v2\/recipes\/([a-z0-9]{6,40})(\/versions)?$/);
  if (m && m[2] && get) return json({ versions: (await db.prepare('SELECT v.*, (SELECT name FROM members WHERE id = v.member) AS now FROM versions v WHERE family = ?1 AND id = ?2 ORDER BY rev DESC LIMIT 200').bind(F, m[1]).all()).results.map(out) });
  if (m && !m[2] && req.method === 'PUT') {
    const d = b.data, base = b.base;
    if (!d || typeof d !== 'object' || Array.isArray(d) || typeof d.title !== 'string' || !d.title.trim() || !Number.isInteger(base) || base < 0) return fail(400, 'Not a recipe');
    if (await db.prepare('SELECT 1 FROM trash WHERE family = ?1 AND id = ?2 UNION SELECT 1 FROM gone WHERE family = ?1 AND id = ?2').bind(F, m[1]).first()) return fail(410, 'That recipe was deleted from this family.');
    if (await busy('versions')) return fail(429, 'Too many changes today. Try again tomorrow.');
    // only goes in when it builds on the newest version, so two people cannot overwrite each other
    let done = { meta: { changes: 0 } };
    try {
      done = await db.prepare(`INSERT INTO versions (family, id, rev, at, by, member, data) SELECT ?1, ?2, ?3 + 1, ?4, ?5, ?6, ?7
        WHERE COALESCE((SELECT MAX(rev) FROM versions WHERE family = ?1 AND id = ?2), 0) = ?3`).bind(F, m[1], base, now(), me.name, me.id, JSON.stringify(d)).run();
    } catch (e) { if (!/UNIQUE/.test(String(e))) throw e; }
    const newest = await db.prepare('SELECT * FROM versions WHERE family = ?1 AND id = ?2 ORDER BY rev DESC LIMIT 1').bind(F, m[1]).first();
    return done.meta.changes ? json(out(newest)) : fail(409, 'Someone else changed this first.', { current: newest && out(newest) });
  }

  // the log of times a recipe was made
  if (get && p === '/v2/cooks') {
    const { results } = await db.prepare(`SELECT c.*, (SELECT name FROM members WHERE id = c.member) AS now FROM cooks c WHERE family = ?1 AND seq > ?2
      AND NOT EXISTS (SELECT 1 FROM cooks n WHERE n.family = c.family AND n.cook = c.cook AND n.seq > c.seq) ORDER BY seq LIMIT 100`).bind(F, after).all();
    return json({ cooks: results.map(c => ({ id: c.cook, recipe: c.recipe, seq: c.seq, by: c.now || c.by, you: c.member === me.id, data: JSON.parse(c.data) })), more: results.length === 100 });
  }
  const k = p.match(/^\/v2\/cooks\/([a-z0-9]{6,40})$/);
  if (k && req.method === 'PUT') {
    if (!/^[a-z0-9]{6,40}$/.test(b.recipe || '') || !b.data || typeof b.data !== 'object' || text.length > 5000) return fail(400, 'Not a log entry');
    if (await busy('cooks')) return fail(429, 'Too many changes today. Try again tomorrow.');
    const first = await db.prepare('SELECT member FROM cooks WHERE family = ?1 AND cook = ?2 ORDER BY seq LIMIT 1').bind(F, k[1]).first();
    if (first && first.member !== me.id) return fail(403, 'Only the person who wrote that can change it.');
    await db.prepare('INSERT INTO cooks (family, cook, recipe, at, by, member, data) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(F, k[1], b.recipe, now(), me.name, me.id, JSON.stringify(b.data)).run();
    return json({});
  }
  return fail(405, 'Not allowed');
}
