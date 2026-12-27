// 推文工具图床上传:复制到公众号时本地图自动传到这里(EdgeOne KV),粘贴即原样。
// KV 命名空间绑定变量名必须是 TUWEN_IMG(控制台:存储-KV开通->建命名空间->绑定本项目,变量名填 TUWEN_IMG)
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type,X-Img-Ext",
};
function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS),
  });
}
export async function onRequest(context) {
  const request = context.request;
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  if (request.method !== "POST") return json({ ok: false, error: "method" }, 405);
  if (typeof TUWEN_IMG === "undefined") return json({ ok: false, error: "kv_not_bound", hint: "KV命名空间未绑定,变量名须为TUWEN_IMG" }, 503);
  const ct = (request.headers.get("content-type") || "").toLowerCase();
  const extMap = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif" };
  const ext = extMap[ct.split(";")[0].trim()];
  if (!ext) return json({ ok: false, error: "bad_type" }, 415);
  const buf = await request.arrayBuffer();
  if (!buf.byteLength) return json({ ok: false, error: "empty" }, 400);
  if (buf.byteLength > 950 * 1024) return json({ ok: false, error: "too_big", max: 950 * 1024 }, 413);
  const digest = await crypto.subtle.digest("SHA-256", buf);
  const hash = Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, "0")).join("");
  const key = hash + "_" + ext;
  const exist = await TUWEN_IMG.get(key, { type: "arrayBuffer" });
  if (!exist) await TUWEN_IMG.put(key, buf);
  const url = new URL(request.url).origin + "/tuwen-img/" + hash + "." + ext;
  return json({ ok: true, url: url, key: key, cached: !!exist });
}
