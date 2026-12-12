const site = 'https://quangng14.github.io';

export default {
  async fetch(request, env) {
    const reply = (status) => Response.json({ ok: status === 201 }, {
      status,
      headers: { 'Access-Control-Allow-Origin': site, 'Cache-Control': 'no-store' },
    });
    if (new URL(request.url).pathname !== '/invitations') return reply(404);
    if (request.method !== 'POST') return reply(405);
    if (request.headers.get('Origin') !== site) return reply(403);
    const ct = request.headers.get('Content-Type') || '';
    if (!ct.startsWith('application/x-www-form-urlencoded') && !ct.startsWith('multipart/form-data;')) return reply(415);
    if (Number(request.headers.get('Content-Length')) > 16384) return reply(413);

    let fields;
    try {
      fields = await request.formData();
    } catch {
      return reply(400);
    }
    const value = (key) => {
      const field = fields.get(key);
      return typeof field === 'string' ? field.replace(/\r\n/g, '\n').trim() : '';
    };
    const name = value('name'), address = value('address'), contact = value('contact');
    if (!name || !address || name.length > 200 || address.length > 1500 || contact.length > 500) return reply(422);

    const result = await env.DB.prepare(
      'INSERT INTO invitations (name, mailing_address, preferred_contact) VALUES (?, ?, ?)'
    ).bind(name, address, contact || null).run();
    return reply(result.success ? 201 : 503);
  },
};
