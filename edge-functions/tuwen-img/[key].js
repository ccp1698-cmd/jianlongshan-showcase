// 推文工具图床取图:/tuwen-img/<sha256>.<ext>
export async function onRequest(context) {
  const request = context.request;
  if (request.method !== "GET" && request.method !== "HEAD") return new Response("method", { status: 405 });
  if (typeof TUWEN_IMG === "undefined") return new Response(JSON.stringify({ ok: false, error: "kv_not_bound" }), { status: 503, headers: { "Content-Type": "application/json" } });
  const name = decodeURIComponent((context.params && context.params.key) || "");
  const m = name.match(/^([0-9a-f]{64})\.(jpg|png|webp|gif)$/);
  if (!m) return new Response("bad key", { status: 400 });
  const buf = await TUWEN_IMG.get(m[1] + "_" + m[2], { type: "arrayBuffer" });
  if (!buf) return new Response("not found", { status: 404 });
  const types = { jpg: "image/jpeg", png: "image/png", webp: "image/webp", gif: "image/gif" };
  return new Response(request.method === "HEAD" ? null : buf, {
    headers: {
      "Content-Type": types[m[2]],
      "Cache-Control": "public, max-age=31536000, immutable",
      "Access-Control-Allow-Origin": "*",
    },
  });
}
