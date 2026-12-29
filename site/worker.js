// Safari only plays a video if the server can send part of it, and static files are always sent whole.
export default {
  async fetch(request, env) {
    const range = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("Range") ?? "");
    const file = await env.ASSETS.fetch(new Request(request.url, { method: request.method }));
    const headers = new Headers(file.headers);
    headers.set("Accept-Ranges", "bytes");
    if (request.method !== "GET" || file.status !== 200 || !range || (!range[1] && !range[2])) return new Response(file.body, { status: file.status, headers });
    const data = await file.arrayBuffer(), size = data.byteLength;
    const start = range[1] ? Number(range[1]) : Math.max(0, size - Number(range[2]));
    const end = range[1] && range[2] ? Math.min(Number(range[2]), size - 1) : size - 1;
    if (start > end) {
      headers.set("Content-Range", `bytes */${size}`);
      return new Response(null, { status: 416, headers });
    }
    headers.set("Content-Range", `bytes ${start}-${end}/${size}`);
    headers.set("Content-Length", String(end - start + 1));
    return new Response(data.slice(start, end + 1), { status: 206, headers });
  },
};
