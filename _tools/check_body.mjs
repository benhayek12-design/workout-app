// Run from repo root on Linux with Chrome, Node 24 and a previous mesh for comparison.
// Usage: node _tools/check_body.mjs david|muscle|female|gym_girl path/to/previous-mesh.js
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
const source = name => fs.readFileSync(name, 'utf8');
const shape = name => JSON.parse(source(name).split('export default')[1].trim().replace(/;$/, ''));
const bodyId = process.argv[2];
if (!['david', 'muscle', 'female', 'gym_girl'].includes(bodyId)) throw Error('Expected david, muscle, female or gym_girl');
const density = bodyId === 'david' ? 2 : 3;
const model = 'app/src/body/' + (bodyId === 'david' ? 'mesh.js' : `mesh-${bodyId.replace('_', '-')}.js`);
const dir = fs.mkdtempSync(path.join(os.tmpdir(), bodyId + '-check-'));
const viewer = source('app/src/body/BodyViewer.js').replace("import.meta.glob('./mesh*.detail.js')", '{}');
const current = shape(model);
const previous = shape(process.argv[3] || model);
const data = {bodyId, current, previous, muscles: JSON.parse(source('app/src/data/muscles.json'))};
const html = '<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0">' +
  '<canvas id="model" style="width:390px;height:690px"></canvas><script type="module">' +
  viewer + '\nconst {current,previous,muscles,bodyId}=' + JSON.stringify(data).replaceAll('<', '\\u003c') + ';\n' +
  source('_tools/body_webgl.js') + '</script></body></html>';
let chrome;
const out = new Set();
const server = http.createServer(async (req, res) => {
  if (req.url === '/') { res.writeHead(200, {'Content-Type':'text/html'}); res.end(html); return; }
  const key = req.url.slice(1);
  if (!['pair','red','all','orbit','detail','log'].includes(key) || req.method !== 'POST' ||
      req.headers.origin !== 'http://127.0.0.1:' + server.address().port) { res.writeHead(404); res.end(); return; }
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const data = Buffer.concat(chunks);
  fs.writeFileSync(path.join(dir, key + (key === 'log' ? '.json' : '.jpg')), data);
  out.add(key);
  res.end('ok');
  if (key === 'log') {
    const results = JSON.parse(data.toString());
    console.log(bodyId + ' WebGL report', JSON.stringify(results));
    const valid = !results.error && results.correct === 28 && !results.glError && out.size === (bodyId === 'female' ? 6 : 5) &&
      results.moving.join() === '780,1380' && results.rest.join() === [390 * density, 690 * density].join() &&
      (bodyId === 'david' || (results.taps.baseTop === null && results.taps.outerBase === null)) &&
      ['plinth','leftHand','rightHand','shorts','leftKnee','rightKnee'].every(k => results.taps[k] === null) &&
      ['leftFoot','rightFoot'].every(k => results.taps[k] === 'ankles_feet');
    console.log('Review files', dir);
    if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, 'directory=' + dir + '\n');
    setTimeout(() => { chrome.kill(); server.close(); process.exit(valid ? 0 : 1); }, 100);
  }
});
server.listen(0, '127.0.0.1', () => {
  chrome = spawn('google-chrome', ['--headless=new', '--disable-background-networking', '--no-first-run',
    '--user-data-dir=' + fs.mkdtempSync(path.join(os.tmpdir(), 'chrome-body-')),
    '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--window-size=390,844', '--force-device-scale-factor=' + density, 'http://127.0.0.1:' + server.address().port + '/'],
    {stdio:['ignore','ignore','inherit']});
  chrome.on('exit', code => { if (!out.has('log')) { console.error('Chrome exited', code); process.exit(1); } });
  setTimeout(() => { chrome.kill(); console.error('WebGL timed out'); process.exit(1); }, 240000);
});
