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
// ===== AI 设计方案字段(2026-12-29 加强版,ai-template/ai-layout 共用同一标准) =====
// AI 只选字段不写代码;服务端白名单校验,工具现有组件渲染,公众号兼容由复制层保证。
const DESIGN_HEAD_TPLS = ["default","overlay","poster","circle","arch","ticket","magazine","newspaper","center","leftbar","darkcard","colorblock","diagonal","frame","floatcard"]; /* 头图由AI自选,工具现有头图全开放,不默认渐变(2026-12-29用户定) */
const DESIGN_SOLID_BGS = ["white","cream","mint","sky","pink","deepgreen","magbg-coral","magbg-sky","magbg-berry","magbg-mint","magbg-cobalt","magbg-lavender","magbg-french","magbg-gzh-moyu","magbg-gzh-redwhite","magbg-gzh-graphite","magbg-gzh-zen","magbg-gzh-ticket","magbg-gzh-olive","magbg-jl-ridge","magbg-jl-cloud","magbg-dn-zhuang","magbg-dn-rice","magbg-jl-fashion-d","magbg-jl-ridge-d","magbg-jl-cloud-d","magbg-dn-field-d","magbg-dn-zhuang-d","magbg-dn-rice-d","magbg-fn-quiet-d","magbg-fn-water-d","magbg-fn-explore-d"]; /* AI背景只许模板调好的浅色纯色,花纹/渐变/深色纸禁用(深色纸需杂志版式配字,AI骨架正文深字压上去看不见) */
const DESIGN_SECTIONS = ["sk-badge","sk-bignum","sk-bar","card","ed-center","sk-underline","sk-timeline","fresh","fashion","magazine"];
const DESIGN_QUOTES = ["dn-card","card","dark","magazine","minimal","fashion","fresh","editorial","jl-dark"];
const DESIGN_INFOS = ["chip","table","card","plain"];
const DESIGN_ENDINGS = ["pill","card","small"];
const DESIGN_ORNAMENTS = ["motif","lotus","drum","wave","none"];
const DESIGN_RHYTHMS = ["airy","regular","compact"];
const DESIGN_DECORS = ["ridge","drum","diamond","wave","flower","star","dot","sun","line"];
const DESIGN_PALETTES = {
  dongna: ["zhuangjin:壮锦红蓝金","tianyuan:田园绿金","jieqing:节庆红金","qiuri:金秋暖棕","daotian:稻田生机绿"],
  jianlong: ["jinlv:深绿日出橙","yunhai:云海蓝","wanxia:夕照橙金","shilin:石林灰绿"],
  funa: ["senxi:深墨绿","poshui:溪流青","chaxiang:茶香雾绿","xueshan:雪山雾蓝"],
  general: ["tianyuan:田园绿金","jieqing:节庆红金","jijian:极简灰金","chaxiang:茶香雾绿"],
};
function designPromptLines(project, packs, bgs, avoid) {
  const pal = DESIGN_PALETTES[project] || DESIGN_PALETTES.general;
  return "设计方案字段(必须全选,不许素版):\n" +
    "headTpl头图模板(按文章内容和项目风格自己选最合适的,不默认渐变:default默认/overlay标题压大图/poster演出海报/circle圆形/arch拱形/ticket票根/magazine杂志大图/newspaper报纸/center居中/leftbar左色条/darkcard深色卡/colorblock色块/diagonal斜切/frame画框/floatcard浮卡):" + DESIGN_HEAD_TPLS.join("/") + "\n" +
    "skeleton骨架:poster热闹海报/card卡片清单/timeline路线时间线/magazine杂志留白/minimal极简/classic经典田园\n" +
    "stylePack风格包(id:名称):" + packs.map((p) => p.id + ":" + p.name).join(";").slice(0, 1200) + "\n" +
    "palette配色(项目色板内,id:名称):" + pal.join(";") + "\n" +
    "sectionKind节题:sk-badge药丸/sk-bignum大序号/sk-bar色条/card卡片节题/ed-center居中/sk-underline发丝线/sk-timeline时间线/fresh清新/fashion时尚/magazine杂志\n" +
    "quoteKind金句:dn-card壮锦卡/card卡片/dark深色/magazine发丝线/minimal极简/fashion时尚/fresh清新/editorial编辑/jl-dark深绿\n" +
    "infoKind实用信息:chip标签/table信息表/card信息卡/plain纯文字\n" +
    "endingKind结尾:pill药丸/card卡片/small小字\n" +
    "ornament纹样:motif◆◎◆/lotus❦/drum铜鼓圆纹/wave∿溪流/none无(除极简通知外不许none)\n" +
    "decors装饰素材数组(选2到3个组合):" + DESIGN_DECORS.join("/") + "\n" +
    "bg背景(只许模板调好的纯色,花纹/纹样/渐变背景一律不许,id:名称):" + bgs.filter((b) => DESIGN_SOLID_BGS.includes(b.id)).map((b) => b.id + ":" + b.name).join(";").slice(0, 800) + "\n" +
    "rhythm疏密:airy宽松/regular标准/compact紧凑\n" +
    (avoid && avoid.length ? "不要重复这些已用组合(骨架+头图+节题+金句+信息+装饰必须明显不同,不是只换色):" + avoid.slice(-6).join(" ; ") + "\n" : "") +
    "硬要求:按项目风格真正组合元素——峒那田园壮锦铜鼓(铜鼓/菱格/花饰/壮锦配色),剑龙山年轻运动(山脊/日出/深绿橙),伏那深绿秘境(溪流/深墨绿/留白);头图必须用上,装饰至少2个,节题金句信息样式要成套呼应,组合要有新意;背景必须纯色不许花纹,头图按内容自选不默认渐变。\n";
}
function designComboKey(d) {
  return [d.skeleton, d.headTpl, d.sectionKind, d.quoteKind, d.infoKind, (d.decors || []).join("+")].join("|");
}
function sanitizeDesign(p, project, packs, bgs) {
  p = p || {};
  const palIds = (DESIGN_PALETTES[project] || DESIGN_PALETTES.general).map((x) => x.split(":")[0]);
  let decors = Array.isArray(p.decors) ? p.decors.filter((x) => DESIGN_DECORS.includes(x)) : [];
  decors = [...new Set(decors)].slice(0, 3);
  const fallbackDecor = { dongna: ["drum", "diamond"], jianlong: ["ridge", "sun"], funa: ["wave", "line"], general: ["flower", "dot"] }[project] || ["flower", "dot"];
  if (decors.length < 2) decors = [...new Set(decors.concat(fallbackDecor))].slice(0, 3);
  return {
    headTpl: DESIGN_HEAD_TPLS.includes(p.headTpl) ? p.headTpl : "overlay",
    skeleton: ["poster","card","timeline","magazine","minimal","classic"].includes(p.skeleton) ? p.skeleton : "classic",
    stylePack: packs && packs.some((x) => x.id === p.stylePack) ? p.stylePack : (packs && packs[0] ? packs[0].id : ""),
    palette: palIds.includes(p.palette) ? p.palette : palIds[0],
    sectionKind: DESIGN_SECTIONS.includes(p.sectionKind) ? p.sectionKind : "sk-badge",
    quoteKind: DESIGN_QUOTES.includes(p.quoteKind) ? p.quoteKind : "card",
    infoKind: DESIGN_INFOS.includes(p.infoKind) ? p.infoKind : "chip",
    endingKind: DESIGN_ENDINGS.includes(p.endingKind) ? p.endingKind : "pill",
    ornament: DESIGN_ORNAMENTS.includes(p.ornament) ? p.ornament : "motif",
    decors,
    decor: decors[0],
    bg: DESIGN_SOLID_BGS.includes(p.bg) ? p.bg : "cream",
    rhythm: DESIGN_RHYTHMS.includes(p.rhythm) ? p.rhythm : "regular",
    titlePx: [24,28,32,36].includes(+p.titlePx) ? +p.titlePx : 32,
    bodyPx: [15,16,17].includes(+p.bodyPx) ? +p.bodyPx : 16,
    lineHeight: [1.7,1.85,2].includes(+p.lineHeight) ? +p.lineHeight : 1.85,
  };
}
const DESIGN_JSON_HINT = '"headTpl":"头图模板","skeleton":"骨架","stylePack":"风格包id","palette":"配色id","sectionKind":"节题","quoteKind":"金句","infoKind":"信息","endingKind":"结尾","ornament":"纹样","decors":["装饰1","装饰2"],"bg":"背景id","rhythm":"疏密","titlePx":32,"bodyPx":16,"lineHeight":1.85';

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
function buildPrompt(project, a, designCtx) {
  const secs = (a.sections || []).slice(0, 30).map((s, i) =>
    "【节" + (i + 1) + "】标题:" + String(s.h || "(无)") + "\n正文:" + String(s.body || "")).join("\n");
  return "你是景区公众号排版助手。项目:" + (PROJECTS[project] || PROJECTS.general) + "。\n" +
    "按项目属性×文章内容×结构做智能排版规划,只输出JSON,不要解释,不要markdown代码块:\n" +
    '{"subtitle":"副标题(20字内)","english_eyebrow":"英文眉题简意(大写英文,不要拼音)","style":"fresh|fashion|magazine三选一","skeleton":"poster|card|timeline|magazine|minimal|classic六选一","headings":["每节小标题,与节数相同,12字内"],"highlight":"金句,必须逐字摘自原文","info":"实用信息行,逐字摘自原文,没有就空字符串","reason":"一句话说明为什么这样排"}\n' +
    "硬规矩:highlight和info必须与原文逐字一致;原文没有的信息不编造;小标题不编造原文没有的数字和事实。\n" +
    (designCtx ? designPromptLines(project, designCtx.packs, designCtx.bgs, designCtx.avoid) +
      '另外在JSON里加"design":{'+DESIGN_JSON_HINT+'} 设计方案,头图和组件必须用上,不许素版。\n' : "") +
    "大标题:" + String(a.title || "") + "\n现有副标题:" + String(a.subtitle || "") +
    "\n导语:" + String(a.intro || "") + "\n" + secs +
    "\n金句现有:" + String(a.quote || "") + "\n结尾:" + String(a.ending || "");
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
    if (text.length > 65536) return json({ ok: false, error: "too_big" }, 413, origin);
    body = JSON.parse(text);
  } catch (e) { return json({ ok: false, error: "bad_json" }, 400, origin); }
  const article = body && body.article;
  if (!article || typeof article !== "object") return json({ ok: false, error: "no_article" }, 400, origin);
  const designCtx = body.design ? {
    packs: (Array.isArray(body.packs) ? body.packs : []).slice(0, 40)
      .map((p) => ({ id: String(p.id || "").slice(0, 40), name: String(p.name || "").slice(0, 30) })).filter((p) => p.id),
    bgs: (Array.isArray(body.bgs) ? body.bgs : []).slice(0, 60)
      .map((b) => ({ id: String(b.id || "").slice(0, 40), name: String(b.name || "").slice(0, 30) })).filter((b) => b.id),
    avoid: Array.isArray(body.avoid) ? body.avoid.map(String) : [],
  } : null;
  const prompt = buildPrompt(body.project, article, designCtx);
  if (prompt.length > 24000) return json({ ok: false, error: "article_too_long" }, 413, origin);
  const errors = [];
  for (const model of MODELS) {
    try {
      const r = await fetchTimeout(AMD_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + key },
        body: JSON.stringify({ model, temperature: 0.3, max_tokens: 1200, messages: [{ role: "user", content: prompt }] }),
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
      if (designCtx) plan.design = sanitizeDesign(plan.design || plan, body.project, designCtx.packs, designCtx.bgs);
      return json({ ok: true, model, plan }, 200, origin);
    } catch (e) { errors.push(model + ":" + String((e && e.name) || e)); }
  }
  return json({ ok: false, error: "upstream_failed", detail: errors.join(";") }, 502, origin);
}
