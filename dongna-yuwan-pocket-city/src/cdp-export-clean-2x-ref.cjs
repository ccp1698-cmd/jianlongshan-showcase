// 2x clean map export, REFERENCE-STYLE edition (2026-11-28): same as cdp-export-clean-2x.cjs but the blue P parking signs and WC icons ARE part of the base map (they are map symbols in the reference panorama), so drawParking is NOT overridden to strip the P. Also hides the new top-bar locate button and assistant button. 
// usage: node cdp-export-clean-2x-ref.cjs <url> <out.png>
// Same cleaning as cdp-export-clean.cjs (hide text/dots/cars/boats/boat-route/UI,
// snap to fit-all) but at 4800x1660, and prints the EXACT plane rect of the
// captured viewport (full precision) so the bitmap can be placed back into
// plane coordinates without any alignment drift. Does NOT modify the map file.
const { execFile } = require('child_process');
const fs = require('fs');
const CHROME = process.env.HOME + '/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome';
const PORT = 9226;
const [url, out] = process.argv.slice(2);
const width = 4800, height = 1660;
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJson(path) {
  const res = await fetch(`http://127.0.0.1:${PORT}${path}`);
  return res.json();
}
(async () => {
  const chrome = execFile(CHROME, ['--headless=new', '--no-sandbox', '--disable-gpu',
    `--remote-debugging-port=${PORT}`, `--window-size=${width},${height}`, 'about:blank'],
    () => {});
  let targets;
  for (let i = 0; i < 40; i++) {
    await sleep(500);
    try { targets = await getJson('/json/list'); break; } catch (e) {}
  }
  if (!targets) { console.error('chrome did not start'); process.exit(1); }
  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0; const pending = new Map();
  const send = (method, params = {}) => new Promise((res, rej) => {
    const mid = ++id; pending.set(mid, { res, rej });
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const consoleErrors = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id).res(m.result || m.error); pending.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown')
      consoleErrors.push('EXCEPTION: ' + JSON.stringify(m.params.exceptionDetails).slice(0, 400));
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error')
      consoleErrors.push('CONSOLE: ' + JSON.stringify(m.params.args).slice(0, 400));
  };
  await new Promise(r => ws.onopen = r);
  await send('Runtime.enable');
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  await sleep(9000); // let the map load and render
  const evalJsFn = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r && r.exceptionDetails) return 'EVAL-EXC: ' + JSON.stringify(r.exceptionDetails).slice(0, 400);
    return r && r.result ? r.result.value : JSON.stringify(r);
  };
  // --- clean the map (same as cdp-export-clean.cjs) ---
  const clean = await evalJsFn(`(function(){
    ['.topbar','#hint','.dock','#card','#list','#nearby','#markers','#asstBtn','#asst','#locToast','#rotctl'].forEach(s=>{
      document.querySelectorAll(s).forEach(el=>{el.style.display='none';});
    });
    window.paintCar = function(){};
    window.paintBoat = function(){};
    // reference-style export: drawParking is NOT overridden — the blue
    // P signs are map symbols (like the reference panorama) and belong
    // in the base map. (The old override stripped the P letter.)
    window.drawChevrons = function(){};
    const _sp = window.strokePath;
    window.strokePath = function(pts,color,w,dash){
      if(pts===D.ring || pts===D.ring2 || pts===D.ring3) return;
      return _sp(pts,color,w,dash);
    };
    groundValid = false;
    fitAll(false);
    // exact plane rect of this viewport (full precision, for re-placement)
    // NOTE: CW/CH are the page's own viewport vars (4800x1660 here).
    const z=cam.z, cx=cam.cx, cy=cam.cy;
    const rect={x0:cx-(CW/2)/z, x1:cx+(CW/2)/z, y0:cy-(CH/2)/z, y1:cy+(CH/2)/z};
    return JSON.stringify({cam:{cx,cy,z}, cb:{x0:_cb.x0,x1:_cb.x1,y0:_cb.y0,y1:_cb.y1}, rect, vw:CW, vh:CH});
  })()`);
  console.log('clean:', clean);
  await sleep(2500); // let tick re-render the ground and draw a few frames
  const after = await evalJsFn(`JSON.stringify({groundValid: groundValid, cam:{cx:cam.cx,cy:cam.cy,z:cam.z}, markersHidden: getComputedStyle(document.querySelector('#markers')).display, dockHidden: getComputedStyle(document.querySelector('.dock')).display})`);
  console.log('after:', after);
  const r = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(out, Buffer.from(r.data, 'base64'));
  console.log(JSON.stringify({ out, consoleErrors }, null, 1));
  chrome.kill('SIGKILL');
  process.exit(0);
})().catch(e => { console.error('ERR', e); process.exit(1); });
