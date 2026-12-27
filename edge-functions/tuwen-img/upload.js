// 推文工具图床上传(2026-12-27用户取消EdgeOne控制台KV绑定,只动导入图片):
// 点复制→本地图POST到这里→转发到免注册公开图床(多家兜底)→返回自家域名取图链接
// /tuwen-img/<编码>.<ext>,公众号从 jianlongshan.pvf.cc 抓图转存,国内能开。
// 不用注册、不用密钥、不用控制台。图是公开链接(和秀米一样),别传不能公开的图。
// 若以后绑了KV(TUWEN_IMG)则优先存KV;没绑自动走公开图床,不提示用户绑。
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
function b64urlEncode(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
async function fetchTimeout(url, opts, ms) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms || 20000);
  try { return await fetch(url, Object.assign({}, opts, { signal: ctl.signal })); }
  finally { clearTimeout(t); }
}

function multipartBody(fields, fileField, buf, type, name) {
  const boundary = "----tuwen" + Math.random().toString(36).slice(2) + Date.now().toString(36);
  const enc = new TextEncoder();
  const parts = [];
  for (const k in fields) parts.push(enc.encode("--" + boundary + "\r\nContent-Disposition: form-data; name=\"" + k + "\"\r\n\r\n" + fields[k] + "\r\n"));
  parts.push(enc.encode("--" + boundary + "\r\nContent-Disposition: form-data; name=\"" + fileField + "\"; filename=\"" + name + "\"\r\nContent-Type: " + type + "\r\n\r\n"));
  parts.push(new Uint8Array(buf));
  parts.push(enc.encode("\r\n--" + boundary + "--\r\n"));
  let len = 0; parts.forEach((x) => { len += x.length; });
  const body = new Uint8Array(len);
  let off = 0; parts.forEach((x) => { body.set(x, off); off += x.length; });
  return { body, contentType: "multipart/form-data; boundary=" + boundary };
}
async function postMultipart(url, fields, fileField, buf, type, name) {
  const mp = multipartBody(fields, fileField, buf, type, name);
  return fetchTimeout(url, { method: "POST", headers: { "Content-Type": mp.contentType, "User-Agent": "Mozilla/5.0 tuwen-tool" }, body: mp.body }, 25000);
}
// 各家免注册图床:真上传实测过的排前面(BasePic 2026-12-27实测成功、无过期、热链无防盗链)
const HOSTS = [
  {
    name: "basepic",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://basepic.com/api/v1/images", {}, "image", buf, type, name);
      const j = await r.json().catch(() => null);
      if (!r.ok || !j || !j.image_url) throw new Error("basepic " + r.status);
      return j.image_url;
    },
  },
  {
    name: "catbox",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://catbox.moe/user/api.php", { reqtype: "fileupload" }, "fileToUpload", buf, type, name);
      const t = (await r.text()).trim();
      if (!r.ok || !/^https:\/\/files\.catbox\.moe\//.test(t)) throw new Error("catbox " + r.status);
      return t;
    },
  },
  {
    name: "uguu",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://uguu.se/upload.php?output=json", {}, "files[]", buf, type, name);
      const j = await r.json().catch(() => null);
      const u = j && j.files && j.files[0] && j.files[0].url;
      if (!r.ok || !u) throw new Error("uguu " + r.status);
      return u;
    },
  },
  {
    name: "telegraph",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://telegra.ph/upload", {}, "file", buf, type, name);
      const j = await r.json().catch(() => null);
      const p = Array.isArray(j) && j[0] && j[0].src;
      if (!r.ok || !p) throw new Error("telegraph " + r.status);
      return "https://telegra.ph" + p;
    },
  },
  {
    name: "imgdrop",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://imgdrop.dev/api/img/upload", { expiry: "30d" }, "file", buf, type, name);
      const j = await r.json().catch(() => null);
      const u = j && (j.url || j.direct_url || j.image_url || (j.data && (j.data.url || j.data.direct_url)));
      if (!r.ok || !u) throw new Error("imgdrop " + r.status + " " + JSON.stringify(j).slice(0, 60));
      return u;
    },
  },
  {
    name: "pixhost",
    async up(buf, type, ext, name) {
      const r = await postMultipart("https://api.pixhost.to/images", { content_type: "0" }, "img", buf, type, name);
      const j = await r.json().catch(() => null);
      const u = j && (j.th_url || j.show_url);
      if (!r.ok || !u) throw new Error("pixhost " + r.status);
      // th_url 是缩略图域名 tN.pixhost.to,原图在 imgN.pixhost.to 同路径
      return u.replace(/^https:\/\/t(\d+)\.pixhost\.to\//, "https://img$1.pixhost.to/");
    },
  },
];
export async function onRequest(context) {
  const request = context.request;
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  if (request.method !== "POST") return json({ ok: false, error: "method" }, 405);
  const ct = (request.headers.get("content-type") || "").toLowerCase();
  const extMap = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif" };
  const type = ct.split(";")[0].trim();
  const ext = extMap[type];
  if (!ext) return json({ ok: false, error: "bad_type" }, 415);
  const buf = await request.arrayBuffer();
  if (!buf.byteLength) return json({ ok: false, error: "empty" }, 400);
  if (buf.byteLength > 8 * 1024 * 1024) return json({ ok: false, error: "too_big", max: 8 * 1024 * 1024 }, 413);
  const digest = await crypto.subtle.digest("SHA-256", buf);
  const hash = Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, "0")).join("");
  const origin = new URL(request.url).origin;
  // 以后若绑了KV优先自家存;没绑不报错,直接走公开图床
  if (typeof TUWEN_IMG !== "undefined") {
    try {
      const key = hash + "_" + ext;
      const exist = await TUWEN_IMG.get(key, { type: "arrayBuffer" });
      if (!exist) await TUWEN_IMG.put(key, buf);
      return json({ ok: true, url: origin + "/tuwen-img/" + hash + "." + ext, host: "kv", cached: !!exist });
    } catch (e) { /* KV出错落到公开图床 */ }
  }
  const name = "tuwen-" + hash.slice(0, 16) + "." + ext;
  const errors = [];
  for (const h of HOSTS) {
    try {
      const hostUrl = await h.up(buf, type, ext, name);
      // 返回自家域名链接:公众号抓 jianlongshan.pvf.cc(国内能开),函数再去图床取图
      return json({ ok: true, url: origin + "/tuwen-img/" + b64urlEncode(hostUrl) + "." + ext, host: h.name });
    } catch (e) { errors.push(h.name + ":" + String((e && e.message) || e).slice(0, 80)); }
  }
  return json({ ok: false, error: "all_hosts_failed", detail: errors.join("; ") }, 502);
}
