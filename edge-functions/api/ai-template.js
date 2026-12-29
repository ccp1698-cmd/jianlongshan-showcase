// 推文工具 AI 发明新模板中转(2026-12-29 小样):密钥只读环境变量 AMD_API_KEY。
// AI 只输出骨架方案 JSON(骨架/风格包/装饰/背景/字号行距档位),不写代码;
// 工具用现有组件渲染,公众号兼容由工具现有复制层保证。
const AMD_URL = "https://developer.amd.com.cn/radeon/api/v1/chat/completions";
const MODELS = ["DeepSeek-V4.1-Flash", "Qwen4-35B-A3B"];
const SKELETONS = ["poster", "card", "timeline", "magazine", "minimal", "classic"];
const DECORS = ["proj", "ridge", "drum", "diamond", "wave", "flower", "star", "dot", "sun", "line", "none"];
const PROJECTS = {
  jianlong: "剑龙山(年轻运动时尚简约,深绿白日出橙)",
  dongna: "峒那屿湾(田园清新,壮锦铜鼓纹,河湾稻田,演出热闹)",
  funa: "伏那秘境(神秘探险,深墨绿水上森林)",
  general: "通用景区推文",
};
const CORS = { "Access-Control-Allow-Methods": "POST,OPTIONS", "Access-Control-Allow-Headers": "Content-Type" };
function json(obj, status, origin) {
  const h = Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS);
  if (origin) h["Access-Control-Allow-Origin"] = origin;
  return new Response(JSON.stringify(obj), { status: status || 200, headers: h });
}
function allowedOrigin(request) {
  const o = request.headers.get("origin") || "";
  if (!o) return "";
  try {
    const u = new URL(o);
    if (u.hostname === "jianlongshan.pvf.cc" || u.hostname.endsWith(".edgeone.dev") ||
        u.hostname === "localhost" || u.hostname === "127.0.0.1") return o;
  } catch (e) {}
  return null;
}
const hits = new Map();
function rateLimited(ip) {
  const now = Date.now();
  const arr = (hits.get(ip) || []).filter((t) => now - t < 60000);
  arr.push(now); hits.set(ip, arr);
  if (hits.size > 5000) hits.clear();
  return arr.length > 8;
}
async function fetchTimeout(url, opts, ms) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try { return await fetch(url, Object.assign({}, opts, { signal: ctl.signal })); }
  finally { clearTimeout(t); }
}
function buildPrompt(project, a, packs, bgs, avoid) {
  return "你是景区公众号模板设计师。为下面文章发明一套新模板骨架方案,只输出JSON,不要解释,不要代码块。\n" +
    "项目:" + (PROJECTS[project] || PROJECTS.general) + "\n" +
    "文章标题:" + String(a.title || "").slice(0, 100) + "\n导语:" + String(a.intro || "").slice(0, 300) +
    "\n节数:" + (a.sectionCount || 0) + " 小标题:" + (a.headings || []).slice(0, 10).join(" / ").slice(0, 300) +
    "\n有金句:" + (a.hasQuote ? "是" : "否") + " 有实用信息:" + (a.hasInfo ? "是" : "否") + "\n" +
    "可选骨架(版式结构,六选一):poster热闹海报卡/card卡片清单/timeline路线时间线/magazine杂志留白/minimal极简发丝/classic经典田园\n" +
    "可选风格包(配色字体,id:名称):" + packs.map((p) => p.id + ":" + p.name).join(";").slice(0, 1200) + "\n" +
    "可选装饰:" + DECORS.join("/") + "\n可选背景(id:名称):" + bgs.map((b) => b.id + ":" + b.name).join(";").slice(0, 800) + "\n" +
    (avoid && avoid.length ? "不要重复这些已用组合:" + avoid.slice(-5).join(";") + "\n" : "") +
    "要求:骨架结构要与内容匹配(演出时间表适合timeline或poster,清单适合card,风光散文适合magazine/classic,通知适合minimal);组合要有新意,不是只换颜色。\n" +
    '输出:{"name":"模板名(8字内)","skeleton":"六选一","stylePack":"风格包id","decor":"装饰id","bg":"背景id","titlePx":24或28或32或36,"bodyPx":15或16或17,"lineHeight":1.7或1.85或2.0,"reason":"一句话说明骨架为什么这样搭"}';
}
export async function onRequest(context) {
  const request = context.request;
  const origin = allowedOrigin(request);
  if (origin === null) return json({ ok: false, error: "bad_origin" }, 403, "");
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: Object.assign({}, CORS, origin ? { "Access-Control-Allow-Origin": origin } : {}) });
  if (request.method !== "POST") return json({ ok: false, error: "method" }, 405, origin);
  const ip = request.headers.get("x-forwarded-for") || request.headers.get("cf-connecting-ip") || "unknown";
  if (rateLimited(String(ip).split(",")[0].trim())) return json({ ok: false, error: "rate_limited" }, 429, origin);
  const env = (context && context.env) || {};
  const key = env.AMD_API_KEY || (typeof AMD_API_KEY !== "undefined" ? AMD_API_KEY : "");
  if (!key) return json({ ok: false, error: "no_key" }, 503, origin);
  let body;
  try {
    const text = await request.text();
    if (text.length > 32768) return json({ ok: false, error: "too_big" }, 413, origin);
    body = JSON.parse(text);
  } catch (e) { return json({ ok: false, error: "bad_json" }, 400, origin); }
  const a = (body && body.article) || {};
  const packs = (Array.isArray(body.packs) ? body.packs : []).slice(0, 40)
    .map((p) => ({ id: String(p.id || "").slice(0, 40), name: String(p.name || "").slice(0, 30) })).filter((p) => p.id);
  const bgs = (Array.isArray(body.bgs) ? body.bgs : []).slice(0, 60)
    .map((b) => ({ id: String(b.id || "").slice(0, 40), name: String(b.name || "").slice(0, 30) })).filter((b) => b.id);
  if (!packs.length) return json({ ok: false, error: "no_packs" }, 400, origin);
  const prompt = buildPrompt(body.project, a, packs, bgs, Array.isArray(body.avoid) ? body.avoid.map(String) : []);
  const errors = [];
  for (const model of MODELS) {
    try {
      const r = await fetchTimeout(AMD_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + key },
        body: JSON.stringify({ model, temperature: 0.8, messages: [{ role: "user", content: prompt }] }),
      }, 45000);
      if (!r.ok) { errors.push(model + ":" + r.status); continue; }
      const j = await r.json().catch(() => null);
      const content = j && j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
      if (!content) { errors.push(model + ":empty"); continue; }
      let p = null;
      try { p = JSON.parse(content.replace(/```json|```/g, "").trim()); } catch (e) {}
      if (!p) { errors.push(model + ":bad_json"); continue; }
      const plan = {
        name: String(p.name || "AI新模板").slice(0, 16),
        skeleton: SKELETONS.includes(p.skeleton) ? p.skeleton : "classic",
        stylePack: packs.some((x) => x.id === p.stylePack) ? p.stylePack : packs[0].id,
        decor: DECORS.includes(p.decor) ? p.decor : "proj",
        bg: bgs.some((x) => x.id === p.bg) ? p.bg : "proj",
        titlePx: [24, 28, 32, 36].includes(+p.titlePx) ? +p.titlePx : 28,
        bodyPx: [15, 16, 17].includes(+p.bodyPx) ? +p.bodyPx : 16,
        lineHeight: [1.7, 1.85, 2].includes(+p.lineHeight) ? +p.lineHeight : 1.85,
        reason: String(p.reason || "").slice(0, 120),
      };
      return json({ ok: true, model, plan }, 200, origin);
    } catch (e) { errors.push(model + ":" + (e && e.name || "err")); }
  }
  return json({ ok: false, error: "upstream", detail: errors.join(";") }, 502, origin);
}
