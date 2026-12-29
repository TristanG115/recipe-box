// Shared family recipes. Every save adds a new version. There is deliberately no code here
// that changes or deletes a stored version, so nothing anyone does in the app can lose a recipe.
const MAX_SIZE = 100_000, MAX_PER_DAY = 3000;
const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
const page = (text, status = 200) => new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Family recipes</title><body style="font:20px/1.5 sans-serif;max-width:640px;margin:60px auto;padding:0 20px">${text}`, { status, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store' } });

async function same(a, b) {
  const h = s => crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return crypto.subtle.timingSafeEqual(await h(a), await h(b));
}
let ready;
const prepare = db => ready ??= db.prepare(`CREATE TABLE IF NOT EXISTS revisions (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL, rev INTEGER NOT NULL, at TEXT NOT NULL, by TEXT NOT NULL, data TEXT NOT NULL, UNIQUE (id, rev))`).run().catch(e => { ready = undefined; throw e; });
const out = r => ({ id: r.id, rev: r.rev, seq: r.seq, at: r.at, by: r.by, data: JSON.parse(r.data) });

export default {
  async fetch(req, env) {
    const url = new URL(req.url), p = url.pathname;
    if (!env.FAMILY_CODE || env.FAMILY_CODE.length < 12) return page('<h1>Almost ready</h1><p>Add a secret named FAMILY_CODE with at least 12 characters.</p>', 503);
    if (p === '/') return page('<h1>Family recipes</h1><p>This server is running. Ask your family for the link that lets you in.</p>');
    const join = p.match(/^\/join\/([^/]+)$/);
    if (join) return await same(decodeURIComponent(join[1]), env.FAMILY_CODE)
      ? page('<h1>You have the right link</h1><p>In Recipe Box, open <b>Settings</b>, find <b>Family recipes</b>, and paste this page\u2019s address there.</p>')
      : page('<h1>That link is not right</h1><p>Ask your family for the link again.</p>', 403);
    if (!p.startsWith('/v1/')) return json({ error: 'Not found' }, 404);
    if (!await same((req.headers.get('Authorization') || '').replace(/^Bearer /, ''), env.FAMILY_CODE)) return json({ error: 'The family link is not right.' }, 403);
    await prepare(env.DB);

    if (p === '/v1/recipes' && req.method === 'GET') {
      const after = Math.max(0, parseInt(url.searchParams.get('after')) || 0);
      const { results } = await env.DB.prepare(`SELECT * FROM revisions r WHERE seq > ?1
        AND NOT EXISTS (SELECT 1 FROM revisions n WHERE n.id = r.id AND n.rev > r.rev) ORDER BY seq LIMIT 50`).bind(after).all();
      return json({ recipes: results.map(out), more: results.length === 50 });
    }
    const m = p.match(/^\/v1\/recipes\/([a-z0-9]{6,40})(\/versions)?$/);
    if (m && m[2] && req.method === 'GET') {
      const { results } = await env.DB.prepare('SELECT * FROM revisions WHERE id = ?1 ORDER BY rev DESC LIMIT 200').bind(m[1]).all();
      return json({ versions: results.map(out) });
    }
    if (m && !m[2] && req.method === 'PUT') {
      const text = await req.text();
      if (text.length > MAX_SIZE) return json({ error: 'That recipe is too long to share.' }, 413);
      let b; try { b = JSON.parse(text); } catch { return json({ error: 'Not a recipe' }, 400); }
      const d = b.data, by = String(b.by || '').trim().slice(0, 60), base = b.base;
      if (!d || typeof d !== 'object' || Array.isArray(d) || typeof d.title !== 'string' || !d.title.trim() || !Number.isInteger(base) || base < 0 || !by) return json({ error: 'Not a recipe' }, 400);
      // a runaway computer cannot fill the database: look at when the change 3,000 places back happened
      const old = await env.DB.prepare('SELECT at FROM revisions WHERE seq = (SELECT MAX(seq) FROM revisions) - ?1').bind(MAX_PER_DAY).first();
      if (old && old.at > new Date(Date.now() - 864e5).toISOString()) return json({ error: 'Too many changes today. Try again tomorrow.' }, 429);
      // only goes in when it builds on the newest version, so two people cannot overwrite each other
      let done = { meta: { changes: 0 } };
      try {
        done = await env.DB.prepare(`INSERT INTO revisions (id, rev, at, by, data) SELECT ?1, ?2 + 1, ?3, ?4, ?5
          WHERE COALESCE((SELECT MAX(rev) FROM revisions WHERE id = ?1), 0) = ?2`).bind(m[1], base, new Date().toISOString(), by, JSON.stringify(d)).run();
      } catch (e) { if (!/UNIQUE/.test(String(e))) throw e; }
      const now = await env.DB.prepare('SELECT * FROM revisions WHERE id = ?1 ORDER BY rev DESC LIMIT 1').bind(m[1]).first();
      return done.meta.changes ? json(out(now)) : json({ error: 'Someone else changed this first.', current: now && out(now) }, 409);
    }
    return json({ error: 'Not allowed' }, 405);
  }
};
