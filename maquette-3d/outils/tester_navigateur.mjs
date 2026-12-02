import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json',
  '.css': 'text/css',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.glb': 'model/gltf-binary',
  '.ply': 'application/octet-stream',
};

const server = http.createServer((req, res) => {
  const urlPath = req.url.split('?')[0];
  let filePath = path.join(ROOT, urlPath === '/' ? 'index.html' : urlPath);
  if (!fs.existsSync(filePath)) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME_TYPES[ext] || 'application/octet-stream';
  res.writeHead(200, {
    'Content-Type': contentType,
    'Access-Control-Allow-Origin': '*'
  });
  fs.createReadStream(filePath).pipe(res);
});

await new Promise(resolve => server.listen(8089, '127.0.0.1', resolve));

const chromePath = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const userDataDir = path.join(process.env.TEMP || 'C:\\Temp', 'chrome-viewer-test-' + Date.now());
fs.mkdirSync(userDataDir, { recursive: true });

const chrome = spawn(chromePath, [
  '--headless=new',
  '--remote-debugging-port=9222',
  `--user-data-dir=${userDataDir}`,
  '--window-size=1280,800',
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-background-networking',
  '--disable-default-apps',
  '--disable-extensions',
  '--disable-sync',
  '--disable-translate',
  '--hide-scrollbars',
  '--mute-audio',
  '--use-gl=angle',
  '--use-angle=d3d11',
  'about:blank'
], { stdio: 'ignore' });

let wsUrl = null;
for (let i = 0; i < 30; i++) {
  await new Promise(r => setTimeout(r, 200));
  try {
    const res = await fetch('http://127.0.0.1:9222/json/version');
    const data = await res.json();
    wsUrl = data.webSocketDebuggerUrl;
    if (wsUrl) break;
  } catch (e) {}
}

const newTargetRes = await fetch('http://127.0.0.1:9222/json/new?http://127.0.0.1:8089/index.html', { method: 'PUT' });
const target = await newTargetRes.json();
const pageWsUrl = target.webSocketDebuggerUrl;

const ws = new WebSocket(pageWsUrl);
let id = 1;
const callbacks = new Map();

function send(method, params = {}) {
  const reqId = id++;
  return new Promise((resolve, reject) => {
    callbacks.set(reqId, { resolve, reject });
    ws.send(JSON.stringify({ id: reqId, method, params }));
  });
}

const consoleLogs = [];
const errors = [];

ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && callbacks.has(msg.id)) {
    const { resolve, reject } = callbacks.get(msg.id);
    callbacks.delete(msg.id);
    if (msg.error) reject(msg.error);
    else resolve(msg.result);
  }
  if (msg.method === 'Runtime.consoleAPICalled') {
    const text = msg.params.args.map(a => a.value || JSON.stringify(a)).join(' ');
    consoleLogs.push({ type: msg.params.type, text });
  }
  if (msg.method === 'Runtime.exceptionThrown') {
    const details = msg.params.exceptionDetails;
    errors.push(details);
    console.error('[Browser Exception]', details.text, details.exception?.description);
  }
};

await new Promise(r => ws.onopen = r);
await send('Runtime.enable');
await send('Page.enable');

// Wait 4s for Three.js initialization and initial frames
await new Promise(r => setTimeout(r, 4000));

// Test viewpoints
const vuesToTest = ['ecuries', 'chapelle', 'basse-cour', 'sud', 'nord', 'grille', 'caves', 'chenil'];
for (const v of vuesToTest) {
  await send('Runtime.evaluate', {
    expression: `(() => {
      const v = '${v}';
      if (window.__maquette.vues[v]) {
        Object.assign(window.__maquette.moi, window.__maquette.vues[v], { ciel: false });
      }
    })()`
  });
  await new Promise(r => setTimeout(r, 1000));
  const snap = await send('Runtime.evaluate', {
    expression: `({
      vue: '${v}',
      lieu: document.getElementById('lieu')?.textContent,
      ips: window.__maquette.ips,
      triangles: window.__maquette.triangles,
      pos: [Math.round(window.__maquette.moi.x), Math.round(window.__maquette.moi.z)]
    })`,
    returnByValue: true
  });
  console.log(`Vue [${v}] :`, JSON.stringify(snap.result?.value));

  const screenshot = await send('Page.captureScreenshot', { format: 'png' });
  if (screenshot.data) {
    const buf = Buffer.from(screenshot.data, 'base64');
    const scPath = path.join(ROOT, `vue-${v}.png`);
    fs.writeFileSync(scPath, buf);
    console.log(`  Screenshot sauvegardé : vue-${v}.png (${buf.length} octets)`);
  }
}

// Scene materials inspection (traverse scene via Three.js)
const sceneStats = await send('Runtime.evaluate', {
  expression: `(() => {
    // We can find meshes by querying scene or canvas context
    // In index.html, scene is in module scope, but we can inspect through renderer
    const m = window.__maquette;
    return {
      triangles: m.triangles,
      ips: m.ips,
      qualite: m.qualite,
      arbres: m.arbres,
      herbes: m.herbes
    };
  })()`,
  returnByValue: true
});

console.log('Scene stats finales :', JSON.stringify(sceneStats.result?.value, null, 2));
console.log('Total console logs :', consoleLogs.length);
console.log('Total JS errors :', errors.length);

ws.close();
chrome.kill();
server.close();
process.exit(0);
