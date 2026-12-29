// 推文工具 AI 智能排版中转(2026-12-29):密钥只存 EdgeOne 环境变量 AMD_API_KEY,
// 工具端不带密钥,同事打开直接用。转发 AMD Token Factory(OpenAI 兼容),
// 默认 DeepSeek-V4.1-Flash(快),失败自动切 Qwen4-35B-A3B。
// 提示词在服务端拼,客户端只能传文章字段,不能拿中转当免费聊天接口刷。
const AMD_URL = "https://developer.amd.com.cn/radeon/api/v1/chat/completions";
const MODELS = ["DeepSeek-V4.1-Flash", "Qwen4-35B-A3B"];
const PROJECTS = {
  jianlong: "剑龙山(年轻运动时尚简约,山脊云海日出夕照,深绿白日出橙)",
  dongna: "峒那屿湾(田园清新,壮锦铜鼓纹,河湾稻田,演出热闹)",
  funa: "伏那秘境(神秘探险,深墨绿,水上森林幽静秘境)",
  general: "通用景区推文",
};
const CORS = {
  "Access-Control-Allow-Methods": "POST,OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};
function json(obj, status, origin) {
  const h = Object.assign({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }, CORS);
  if (origin) h["Access-Control-Allow-Origin"] = origin;
  return new Response(JSON.stringify(obj), { status: status || 200, headers: h });
}
function allowedOrigin(request) {
  const o = request.headers.get("origin") || "";
  if (!o) return ""; // 同源请求浏览器不带 Origin 或带本站
  try {
    const u = new URL(o);
    if (u.hostname === "jianlongshan.pvf.cc" || u.hostname.endsWith(".edgeone.dev") ||
        u.hostname === "localhost" || u.hostname === "127.0.0.1") return o;
  } catch (e) {}
  return null;
}
// 单 IP 限流(边缘实例内存,粗粒度防刷):每分钟 8 次
const hits = new Map();
function rateLimited(ip) {
  const now = Date.now();
  const arr = (hits.get(ip) || []).filter((t) => now - t < 60000);
  arr.push(now);
  hits.set(ip, arr);
  if (hits.size > 5000) hits.clear();
  return arr.length > 8;
}
async function fetchTimeout(url, opts, ms) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try { return await fetch(url, Object.assign({}, opts, { signal: ctl.signal })); }
  finally { clearTimeout(t); }
}
function buildPrompt(project, a, body) {
  body = body || {};
  const paras = (body.paragraphs || []).map((x) =>
    "[" + x.n + "|" + x.role + "] " + String(x.text || "")).join("\n");
  const packs = (body.packs || []).map((x) => x.id + "(" + x.name + ")").join("、");
  const comps = (body.components || []).map((x) => x.id + "(" + x.name + "/" + x.cat + ")").join("、");
  const heads = (body.headTpls || []).join("、");
  const decors = (body.decors || []).map((x) => x.id + "(" + x.name + ")").join("、");
  const bgs = (body.bgs || []).map((x) => x.id + "(" + x.name + ")").join("、");
  return "你是景区公众号推文的首席视觉设计师。项目:" + (PROJECTS[project] || PROJECTS.general) + "。\n" +
    "下面是全文段落,每段带编号。你的工作是真做设计决策:选整套模板、头图样式、装饰、背景," +
    "并给每一段安排最合适的组件(信息类段落进信息卡/时间表,提醒进提示框,金句进金句框,清单进打卡清单,普通叙述用 para)。\n" +
    "硬规矩:你无权改字、删段、重排段落;只回编号安排,正文由程序按编号原样填回。" +
    "assignments 必须覆盖每一个编号恰好一次,comp 只能是 para 或下面组件目录里的 id。" +
    "highlight/info 必须逐字摘自原文,没有就空字符串;不编造原文没有的数字和事实;背景只选纯色。\n" +
    "可选模板(只能选本项目+通用):" + packs + "\n" +
    "可选头图19种:" + heads + "\n" +
    "可选组件:" + comps + "\n" +
    "可选装饰:" + decors + "\n" +
    "可选纯色背景:" + bgs + "\n" +
    "只输出JSON,不要解释,不要markdown代码块:\n" +
    '{"subtitle":"副标题20字内","english_eyebrow":"英文眉题简意大写不要拼音","style":"fresh|fashion|magazine","skeleton":"poster|card|timeline|magazine|minimal|classic","headings":["每节小标题12字内"],"highlight":"逐字金句","info":"逐字信息行","reason":"一句话设计理由",' +
    '"design":{"stylePack":"模板id","headTpl":"头图id","sectionKind":"card|bar|number|plain","quoteKind":"card|plain","infoKind":"card|plain","endingKind":"card|plain","palette":"tianyuan|zhuangjin|jieqing|qiuri|daotian|jinlv|yunhai|wanxia|shilin|senxi|poshui|chaxiang|xueshan|jijian","decors":["装饰id"],"bg":"背景id","bodyPx":16,"lineHeight":1.85,"titlePx":32},' +
    '"assignments":[{"n":1,"comp":"para"}]}\n' +
    "大标题:" + String(a.title || "") + "\n现有副标题:" + String(a.subtitle || "") + "\n全文编号段落:\n" + paras;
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
  if (!key) return json({ ok: false, error: "no_key", message: "中转未配置 AMD_API_KEY 环境变量" }, 503, origin);
  let body;
  try {
    const text = await request.text();
    if (text.length > 262144) return json({ ok: false, error: "too_big" }, 413, origin);
    body = JSON.parse(text);
  } catch (e) { return json({ ok: false, error: "bad_json" }, 400, origin); }
  const article = body && body.article;
  if (!article || typeof article !== "object") return json({ ok: false, error: "no_article" }, 400, origin);
  const prompt = buildPrompt(body.project, article, body);
  if (prompt.length > 100000) return json({ ok: false, error: "article_too_long" }, 413, origin);
  const errors = [];
  // 12.29-8:用户在工具里选的模型优先,失败切另一个;只认白名单
  const want = MODELS.includes(body.model) ? body.model : MODELS[0];
  const ordered = [want].concat(MODELS.filter((m) => m !== want));
  for (const model of ordered) {
    try {
      const r = await fetchTimeout(AMD_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + key },
        body: JSON.stringify({ model, temperature: 0.3, messages: [{ role: "user", content: prompt }] }),
      }, 45000);
      if (!r.ok) { errors.push(model + ":" + r.status); continue; }
      const j = await r.json().catch(() => null);
      const content = j && j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
      if (!content) { errors.push(model + ":empty"); continue; }
      let plan = null;
      try { plan = JSON.parse(String(content).replace(/^```(?:json)?\s*|\s*```$/g, "")); }
      catch (e) {
        const m = String(content).match(/\{[\s\S]*\}/);
        if (m) try { plan = JSON.parse(m[0]); } catch (e2) {}
      }
      if (!plan || typeof plan !== "object") { errors.push(model + ":bad_plan"); continue; }
      return json({ ok: true, model, plan }, 200, origin);
    } catch (e) { errors.push(model + ":" + String((e && e.name) || e)); }
  }
  return json({ ok: false, error: "upstream_failed", detail: errors.join(";") }, 502, origin);
}
