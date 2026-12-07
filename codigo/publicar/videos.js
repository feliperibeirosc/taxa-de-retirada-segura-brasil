// Entrega os vídeos em partes (HTTP 206). O Safari do iPhone só reproduz vídeo assim, e os arquivos estáticos do Cloudflare não fazem isso sozinhos.
export default {
  async fetch(req, env) {
    const res = await env.ASSETS.fetch(new Request(req.url));
    const h = new Headers(res.headers);
    if (res.status !== 200) return res;
    h.set('Accept-Ranges', 'bytes');
    h.set('Cache-Control', 'public, max-age=3600');
    const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.get('Range') || '');
    if (!m || (!m[1] && !m[2])) return new Response(req.method === 'HEAD' ? null : res.body, { headers: h });
    const b = new Uint8Array(await res.arrayBuffer()), n = b.length;
    const ini = m[1] ? +m[1] : Math.max(0, n - +m[2]), fim = m[1] && m[2] ? Math.min(+m[2], n - 1) : n - 1;
    if (ini > fim || ini >= n) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${n}` } });
    h.set('Content-Range', `bytes ${ini}-${fim}/${n}`);
    h.set('Content-Length', String(fim - ini + 1));
    return new Response(req.method === 'HEAD' ? null : b.subarray(ini, fim + 1), { status: 206, headers: h });
  },
};
