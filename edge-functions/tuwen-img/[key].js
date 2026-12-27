// 推文工具取图:/tuwen-img/<编码>.<ext>
// 编码是公开图床直链的 base64url;函数转发取图,公众号只抓自家域名 jianlongshan.pvf.cc。
// 兼容旧KV链接 /tuwen-img/<sha256>.<ext>(绑了KV才有)。
const ALLOW_HOSTS = [
  "basepic.com",
  "files.catbox.moe",
  "uguu.se",
  "a.uguu.se",
  "telegra.ph",
  "imgdrop.dev",
];
const ALLOW_SUFFIX = [".pixhost.to", ".imgdrop.dev"];
function b64urlDecode(s) {
  let b = s.replace(/-/g, "+").replace(/_/g, "/");
  while (b.length % 4) b += "=";
  const bin = atob(b);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}
export async function onRequest(context) {
  const request = context.request;
  if (request.method !== "GET" && request.method !== "HEAD") return new Response("method", { status: 405 });
  const name = decodeURIComponent((context.params && context.params.key) || "");
  const m = name.match(/^([A-Za-z0-9_-]+)\.(jpg|png|webp|gif)$/);
  if (!m) return new Response("bad key", { status: 400 });
  const types = { jpg: "image/jpeg", png: "image/png", webp: "image/webp", gif: "image/gif" };
  const headers = {
    "Content-Type": types[m[2]],
    "Cache-Control": "public, max-age=31536000, immutable",
    "Access-Control-Allow-Origin": "*",
  };
  // 旧KV链接
  if (/^[0-9a-f]{64}$/.test(m[1]) && typeof TUWEN_IMG !== "undefined") {
    const buf = await TUWEN_IMG.get(m[1] + "_" + m[2], { type: "arrayBuffer" });
    if (!buf) return new Response("not found", { status: 404 });
    return new Response(request.method === "HEAD" ? null : buf, { headers });
  }
  let hostUrl;
  try { hostUrl = b64urlDecode(m[1]); } catch (e) { return new Response("bad key", { status: 400 }); }
  let u;
  try { u = new URL(hostUrl); } catch (e) { return new Response("bad key", { status: 400 }); }
  if (u.protocol !== "https:" || (ALLOW_HOSTS.indexOf(u.hostname) < 0 && !ALLOW_SUFFIX.some((x) => u.hostname.endsWith(x)))) return new Response("host not allowed", { status: 403 });
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 25000);
  let r;
  try {
    r = await fetch(u.toString(), { signal: ctl.signal, headers: { "User-Agent": "Mozilla/5.0 tuwen-img-proxy" } });
  } catch (e) {
    return new Response("upstream failed", { status: 502 });
  } finally { clearTimeout(t); }
  if (!r.ok) return new Response("upstream " + r.status, { status: 502 });
  const buf = await r.arrayBuffer();
  const upstreamType = (r.headers.get("content-type") || "").split(";")[0].trim();
  if (upstreamType.indexOf("image/") === 0) headers["Content-Type"] = upstreamType;
  return new Response(request.method === "HEAD" ? null : buf, { headers });
}
