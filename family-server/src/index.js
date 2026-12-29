// Shared family recipes. One server can hold many families, each closed to the others.
// Every person has their own key, made when they accept a one-time invitation. An owner can remove a person,
// and their key stops working at once. Only fingerprints of keys and invitations are stored, never the real ones.
// Recipes are add-only: every save is a new version, and there is no code here that changes or deletes one.
const MAX_SIZE = 100_000, PER_DAY = 3000, MAX_FAMILIES = 500, MAX_PEOPLE = 200, DAYS = 7;
const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
const fail = (status, error, more) => json({ error, ...more }, status);
const page = (text, status = 200) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>Family recipes</title><body style="font:20px/1.5 sans-serif;max-width:640px;margin:60px auto;padding:0 20px">${text}`, { status, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store' } });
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
  `CREATE INDEX IF NOT EXISTS members_family ON members (family)`,
  `CREATE INDEX IF NOT EXISTS versions_family ON versions (family, seq)`,
  `CREATE INDEX IF NOT EXISTS cooks_family ON cooks (family, seq)`,
  `CREATE INDEX IF NOT EXISTS cooks_cook ON cooks (family, cook, seq)`];
let ready;
const prepare = db => ready ??= db.batch(TABLES.map(t => db.prepare(t))).catch(e => { ready = undefined; throw e; });

async function invite(db, { kind, family = null, role = 'member', by, note = '' }) {
  const code = secret(18), until = new Date(Date.now() + DAYS * 864e5).toISOString();
  await db.prepare('INSERT INTO invites (code, kind, family, role, by, note, at, until) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8)').bind(await print(code), kind, family, role, by, note, now(), until).run();
  return { code, until };
}
async function join(db, family, me, role, admin) {
  const key = secret(32), id = newId();
  await db.prepare('INSERT INTO members (id, family, name, key, role, admin, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)').bind(id, family.id, me, await print(key), role, admin ? 1 : 0, now()).run();
  return json({ family, key, role, admin: !!admin, me });
}
const out = r => ({ id: r.id, rev: r.rev, seq: r.seq, at: r.at, by: r.by, data: JSON.parse(r.data) });

export default {
  async fetch(req, env) {
    try { return await handle(req, env); } catch (e) { console.error(e); return fail(500, 'The family server had a problem. Try again in a while.'); }
  }
};
async function handle(req, env) {
  const url = new URL(req.url), p = url.pathname, db = env.DB, get = req.method === 'GET', post = req.method === 'POST';
  if (!env.START_CODE || env.START_CODE.length < 16) return page('<h1>Almost ready</h1><p>Add a secret named START_CODE with at least 16 characters.</p>', 503);
  if (p === '/') return page('<h1>Family recipes</h1><p>This server is running. It is private: you need an invitation from the family to get in.</p>');
  // opening the link must not use it up, because chat apps open links to preview them
  if (/^\/(join|start)\//.test(p)) return page('<h1>You have an invitation</h1><p>In Recipe Box, open <b>Settings</b>, find <b>Families</b>, and paste this page\u2019s address there. It works once.</p>');
  if (!p.startsWith('/v2/')) return fail(404, 'Not found');
  const text = req.body ? await req.text() : '';
  if (text.length > MAX_SIZE) return fail(413, 'That is too long to share.');
  let b = {}; if (text) { try { b = JSON.parse(text); } catch { return fail(400, 'That could not be read.'); } if (!b || typeof b !== 'object') return fail(400, 'That could not be read.'); }
  await prepare(db);

  if (post && (p === '/v2/start' || p === '/v2/join')) {
    const me = clean(b.me), kind = p.slice(4), code = clean(b.code, 200), fp = await print(code), t = now();
    if (!me) return fail(400, 'Type your name first.');
    const admin = kind === 'start' && fp === await print(env.START_CODE), name = clean(b.name);
    if (kind === 'start') {
      if (!name) return fail(400, 'Give the family a name.');
      if ((await db.prepare('SELECT COUNT(*) AS n FROM families').first()).n >= MAX_FAMILIES) return fail(403, 'This server is full.');
    }
    const inv = admin ? null : await db.prepare('SELECT * FROM invites WHERE code = ?1 AND kind = ?2 AND used IS NULL AND until > ?3').bind(fp, kind, t).first();
    if (!admin && !inv) return fail(403, 'That invitation has been used, has run out, or is not right. Ask for a new one.');
    if (kind === 'join') {
      const { results: M } = await db.prepare('SELECT name FROM members WHERE family = ?1 AND gone IS NULL').bind(inv.family).all();
      if (M.length >= MAX_PEOPLE) return fail(403, 'This family is full.');
      if (M.some(m => m.name.toLowerCase() === me.toLowerCase())) return fail(409, `Someone in this family is already called ${me}. Add a last initial, or a word such as "laptop" if this is your second computer.`);
    }
    // one use only, even if two people try at the same moment
    if (inv && !(await db.prepare('UPDATE invites SET used = ?2 WHERE code = ?1 AND used IS NULL').bind(fp, t).run()).meta.changes) return fail(403, 'That invitation has already been used.');
    if (kind === 'join') return join(db, await db.prepare('SELECT id, name FROM families WHERE id = ?1').bind(inv.family).first(), me, inv.role, false);
    const f = { id: newId(), name }; await db.prepare('INSERT INTO families (id, name, at) VALUES (?1, ?2, ?3)').bind(f.id, name, t).run();
    return join(db, f, me, 'owner', admin);
  }
  // for the person who runs the server, if a family loses its only owner
  if (post && p === '/v2/recover') {
    if (await print(clean(b.code, 200)) !== await print(env.START_CODE)) return fail(403, 'Not allowed');
    const f = await db.prepare('SELECT id, name FROM families WHERE id = ?1').bind(clean(b.family)).first();
    return f ? json({ family: f, ...await invite(db, { kind: 'join', family: f.id, role: 'owner', by: 'server' }) }) : fail(404, 'No such family');
  }

  const key = (req.headers.get('Authorization') || '').replace(/^Bearer /, '');
  const me = key.length > 20 && await db.prepare('SELECT m.*, f.name AS family_name FROM members m JOIN families f ON f.id = m.family WHERE m.key = ?1 AND m.gone IS NULL').bind(await print(key)).first();
  if (!me) return fail(401, 'You are not in this family any more. Ask an owner for a new invitation.', { gone: true });
  const F = me.family, owner = me.role === 'owner', people = async () => (await db.prepare('SELECT id, name, role, at FROM members WHERE family = ?1 AND gone IS NULL ORDER BY at').bind(F).all()).results;

  if (get && p === '/v2/me') return json({ family: { id: F, name: me.family_name }, me: me.name, role: me.role, admin: !!me.admin });
  if (get && p === '/v2/people') return json({ you: me.id, people: await people(), invites: owner ? (await db.prepare('SELECT substr(code, 1, 16) AS id, note, by, until FROM invites WHERE family = ?1 AND kind = \'join\' AND used IS NULL AND until > ?2 ORDER BY at').bind(F, now()).all()).results : [] });
  if (post && p === '/v2/invites') {
    if (b.kind === 'start') return me.admin ? json(await invite(db, { kind: 'start', by: me.name, note: clean(b.note) })) : fail(403, 'Only the person who runs this server can do that.');
    return owner ? json(await invite(db, { kind: 'join', family: F, by: me.name, note: clean(b.note) })) : fail(403, 'Only an owner can invite people.');
  }
  if (post && ['/v2/invites/cancel', '/v2/people/remove', '/v2/people/owner', '/v2/name'].includes(p) && !owner) return fail(403, 'Only an owner can do that.');
  if (post && p === '/v2/invites/cancel') { await db.prepare('UPDATE invites SET used = ?3 WHERE family = ?1 AND substr(code, 1, 16) = ?2 AND used IS NULL').bind(F, clean(b.id), 'cancelled').run(); return json({}); }
  if (post && p === '/v2/name') { const n = clean(b.name); if (!n) return fail(400, 'Give the family a name.'); await db.prepare('UPDATE families SET name = ?2 WHERE id = ?1').bind(F, n).run(); return json({}); }
  if (post && p === '/v2/people/owner') { await db.prepare("UPDATE members SET role = 'owner' WHERE family = ?1 AND id = ?2 AND gone IS NULL").bind(F, clean(b.id)).run(); return json({}); }
  if (post && (p === '/v2/people/remove' || p === '/v2/leave')) {
    const who = p === '/v2/leave' ? me.id : clean(b.id), all = await people();
    if (all.length > 1 && !all.some(m => m.role === 'owner' && m.id !== who)) return fail(409, 'Make someone else an owner first, so the family still has one.');
    await db.prepare('UPDATE members SET gone = ?3 WHERE family = ?1 AND id = ?2 AND gone IS NULL').bind(F, who, now()).run(); return json({});
  }

  const busy = async table => {     // looks at when this family's change 3,000 places back happened
    const old = await db.prepare(`SELECT at FROM ${table} WHERE family = ?1 ORDER BY seq DESC LIMIT 1 OFFSET ${PER_DAY}`).bind(F).first();
    return old && old.at > new Date(Date.now() - 864e5).toISOString();
  };
  const after = Math.max(0, parseInt(url.searchParams.get('after')) || 0);
  if (get && p === '/v2/recipes') {
    const { results } = await db.prepare(`SELECT * FROM versions r WHERE family = ?1 AND seq > ?2
      AND NOT EXISTS (SELECT 1 FROM versions n WHERE n.family = r.family AND n.id = r.id AND n.rev > r.rev) ORDER BY seq LIMIT 50`).bind(F, after).all();
    return json({ recipes: results.map(out), more: results.length === 50 });
  }
  const m = p.match(/^\/v2\/recipes\/([a-z0-9]{6,40})(\/versions)?$/);
  if (m && m[2] && get) return json({ versions: (await db.prepare('SELECT * FROM versions WHERE family = ?1 AND id = ?2 ORDER BY rev DESC LIMIT 200').bind(F, m[1]).all()).results.map(out) });
  if (m && !m[2] && req.method === 'PUT') {
    const d = b.data, base = b.base;
    if (!d || typeof d !== 'object' || Array.isArray(d) || typeof d.title !== 'string' || !d.title.trim() || !Number.isInteger(base) || base < 0) return fail(400, 'Not a recipe');
    if (await busy('versions')) return fail(429, 'Too many changes today. Try again tomorrow.');
    // only goes in when it builds on the newest version, so two people cannot overwrite each other
    let done = { meta: { changes: 0 } };
    try {
      done = await db.prepare(`INSERT INTO versions (family, id, rev, at, by, member, data) SELECT ?1, ?2, ?3 + 1, ?4, ?5, ?6, ?7
        WHERE COALESCE((SELECT MAX(rev) FROM versions WHERE family = ?1 AND id = ?2), 0) = ?3`).bind(F, m[1], base, now(), me.name, me.id, JSON.stringify(d)).run();
    } catch (e) { if (!/UNIQUE/.test(String(e))) throw e; }
    const top = await db.prepare('SELECT * FROM versions WHERE family = ?1 AND id = ?2 ORDER BY rev DESC LIMIT 1').bind(F, m[1]).first();
    return done.meta.changes ? json(out(top)) : fail(409, 'Someone else changed this first.', { current: top && out(top) });
  }

  // the log of times a recipe was made
  if (get && p === '/v2/cooks') {
    const { results } = await db.prepare(`SELECT * FROM cooks c WHERE family = ?1 AND seq > ?2
      AND NOT EXISTS (SELECT 1 FROM cooks n WHERE n.family = c.family AND n.cook = c.cook AND n.seq > c.seq) ORDER BY seq LIMIT 100`).bind(F, after).all();
    return json({ cooks: results.map(c => ({ id: c.cook, recipe: c.recipe, seq: c.seq, by: c.by, you: c.member === me.id, data: JSON.parse(c.data) })), more: results.length === 100 });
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
