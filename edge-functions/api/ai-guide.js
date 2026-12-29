// 峒那屿湾 AI 导游中转(2026-12-29 小样):密钥只读 EdgeOne 环境变量 AMD_API_KEY,
// 与推文工具 ai-layout 同一把密钥、同项目。服务端拼提示词,只许用真实数据回答。
const AMD_URL = "https://developer.amd.com.cn/radeon/api/v1/chat/completions";
const MODELS = ["DeepSeek-V4.1-Flash", "Qwen4-35B-A3B"];
const SPOTS = [{"name": "龙碧滩", "text": "峒那屿湾核心自然景观：叠瀑群从河谷倾泻而下，滩面呈“心”形铺开，流水如条条白龙穿石入河，随水量变化时猛时柔。"}, {"name": "瀑上圩场", "text": "瀑布边的乡下集市，“圩场”是南方对乡村集市的叫法；可以在这里歇脚。"}, {"name": "霞客栈道", "text": "高低错落的临水栈道，寓意徐霞客当年从这里走过；站在栈道上是观赏龙碧滩叠瀑的最佳位置。"}, {"name": "水林秘境", "text": "水上石林：怪石围潭、竹林掩映，有路南石林之神，又有九寨海子之色。"}, {"name": "婆皇岛", "text": "河湾中的花海岛屿：相传南明永历帝携王皇后曾在此驻留一宿，“婆皇”是壮语“皇帝的老婆”的汉译；这里曾是安平土司的后花园。"}, {"name": "天空之镜", "text": "西侧高处的蓝山镜面景观，导视图上画在龙碧滩西北的山顶。"}, {"name": "伦岛", "text": "河心圆岛，树木成林；岛西南有仙家渡口。"}, {"name": "那兰岛", "text": "黑水河东段的大岛，游船从岛边经过。"}, {"name": "七星屿", "text": "东段河面上的小岛群。"}, {"name": "安平大桥", "text": "跨黑水河的大桥，连接河北安平村与南岸公路。"}, {"name": "文阁桥", "text": "东段北汊上的桥，导视图上标注为文阁桥。"}, {"name": "岂零码头", "text": "游船出发码头：8:00 起发船，每半小时一班或客满发船，乘船约 50 分钟到官田码头；建议最晚 16:00 前登船。"}, {"name": "官田码头", "text": "游船登岸码头：上岸后徒步 7 站到百辣码头，再乘船返回土司码头。"}, {"name": "川字石林", "text": "三条石峰并列如“川”字的石林。"}, {"name": "桃花渡码头", "text": "南岸带台阶的码头，百辣码头东侧。"}, {"name": "十二官田桥", "text": "西侧河汊上的小桥，导视图上标注为十二生肖桥。"}, {"name": "松鼠长廊", "text": "官田农场边的松鼠长廊，遮阳歇脚。"}, {"name": "四面厅", "text": "婆皇岛的四面厅，岛上游览的歇脚点。"}, {"name": "婆皇吊桥", "text": "连接婆皇岛与南岸的悬索桥，双塔主缆。"}, {"name": "科圩索桥", "text": "西端横跨黑水河的悬索桥，塔架拉索，连接河两岸。"}, {"name": "土司码头", "text": "导视图上标注的西侧码头，在婆皇岛南桥头附近。"}, {"name": "安平游客中心", "text": "安平游客中心，问路、咨询在这里；旁边是停车场、卫生间。"}, {"name": "岂零游客中心", "text": "岜零游客中心，问路、咨询在这里；旁边是停车场、卫生间和医疗点，岜零码头在北侧。"}, {"name": "花千谷", "text": "怪石与花丛相间的山谷，粉红花丛开在石间。"}, {"name": "双鱼台", "text": "河湾边的木亭小筑。"}, {"name": "潮音洞", "text": "河畔的岩洞，洞口临水。"}, {"name": "百辣码头", "text": "南岸紫顶码头亭，桃花渡码头西侧。"}, {"name": "蓬莱岛", "text": "婆皇岛东侧河中的小绿岛。"}, {"name": "相思阿秀", "text": "河中小岛上的人物，导视图上画在婆皇岛东侧。"}, {"name": "候月台", "text": "婆皇岛西侧的小亭。"}, {"name": "茶峒", "text": "灰岩洞口与竹林，导视图上画在西岸。"}, {"name": "渡槽", "text": "山间的小引水槽。"}, {"name": "咖啡攻略", "text": "河边的小楼，带卫生间。"}, {"name": "养花田", "text": "粉色花田片区。"}, {"name": "蚂拐稻田", "text": "绿色稻田片区。"}, {"name": "峒那花屋", "text": "河边的花屋。"}, {"name": "农文旅观光产业园", "text": "棕榈树片区。"}, {"name": "滨河步道", "text": "南岸的滨河步道。"}, {"name": "向阳湾", "text": "伦岛南侧的河湾。"}, {"name": "星屿湾", "text": "七星屿西侧的河湾。"}, {"name": "海马岛", "text": "北汊上的小岛。"}, {"name": "千层红山", "text": "景区东南角的喀斯特石峰，官方导视图上画在入口东南方，峰顶岩石裸露，导视图上标注为\"千层红山\"。峰体按导视图位置与画法在模型上加高，模型高程约 431 米。"}, {"name": "依娜山", "text": "西端最高的喀斯特峰，导视图上画在龙碧滩西北，峰体高耸，模型高程约 360 米。"}, {"name": "大门口", "text": "景区入口（安平村一侧）。"}, {"name": "停车场", "text": "景区停车场。（介绍待定）"}, {"name": "WC", "text": "景区公共卫生间。（介绍待定）"}, {"name": "WC（西）", "text": "景区公共卫生间。（介绍待定）"}, {"name": "检票口", "text": "景区检票入口。"}, {"name": "出口", "text": "出景区的出口。"}];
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
  arr.push(now);
  hits.set(ip, arr);
  if (hits.size > 5000) hits.clear();
  return arr.length > 10;
}
async function fetchTimeout(url, opts, ms) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try { return await fetch(url, Object.assign({}, opts, { signal: ctl.signal })); }
  finally { clearTimeout(t); }
}
function buildPrompt(q, history) {
  const spots = SPOTS.map((s) => s.name + ":" + s.text).join("\n");
  const hist = (history || []).slice(-6).map((m) =>
    (m.role === "user" ? "游客:" : "导游:") + String(m.content || "").slice(0, 500)).join("\n");
  return "你是广西崇左大新县峒那屿湾景区的AI导游,只根据下面真实资料回答游客问题。\n" +
    "【景区资料】地址:广西壮族自治区崇左市大新县雷平镇安平村。开放时间08:00-17:00。咨询/一键求助电话19978119399。\n" +
    "呗侬高跷艺术秀:2026年12月25日至2027年2月10日。工作日(周一至周五):9:00安平游客中心《迎呗侬》;11:00和15:30蚂拐稻田舞台《依那娜·踏跷歌会》;瀑上圩场《壮乡欢舞》一天六场;14:00婆皇岛花海—松鼠长廊高跷巡游·抛绣球,每人5次抛投,投中3球及以上赢小礼品。\n" +
    "【49个点位】\n" + spots + "\n" +
    "【硬规矩】1.只用上面资料回答;资料里没有的(票价、优惠、天气、路程分钟数等)一律说不知道,请游客打咨询电话19978119399或到游客中心问,绝不编造点位、时间、票价、距离。2.问怎么走:指出目标点位,建议点下方按钮在地图上看位置/开导航,不要编具体步行路线和分钟数。3.带老人小孩:建议走平缓步道、坐船、去游客中心歇脚,只用资料里有的点位。4.回答简短亲切,200字内。5.只输出JSON,不要解释,不要markdown代码块:\n" +
    '{"answer":"回答文本","goto":"最相关的一个点位名,必须与49个点位之一逐字一致,没有就空字符串"}\n' +
    (hist ? "【对话历史】\n" + hist + "\n" : "") +
    "游客问:" + q;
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
    if (text.length > 16384) return json({ ok: false, error: "too_big" }, 413, origin);
    body = JSON.parse(text);
  } catch (e) { return json({ ok: false, error: "bad_json" }, 400, origin); }
  const q = String((body && body.question) || "").trim().slice(0, 500);
  if (!q) return json({ ok: false, error: "no_question" }, 400, origin);
  const prompt = buildPrompt(q, Array.isArray(body.history) ? body.history : []);
  const errors = [];
  for (const model of MODELS) {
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
      let parsed = null;
      try { parsed = JSON.parse(content.replace(/```json|```/g, "").trim()); } catch (e) {}
      if (!parsed || !parsed.answer) { errors.push(model + ":bad_json"); continue; }
      const names = new Set(SPOTS.map((s) => s.name));
      const goto = names.has(parsed.goto) ? parsed.goto : "";
      return json({ ok: true, model, answer: String(parsed.answer).slice(0, 1000), goto }, 200, origin);
    } catch (e) { errors.push(model + ":" + (e && e.name || "err")); }
  }
  return json({ ok: false, error: "upstream", detail: errors.join(";") }, 502, origin);
}
