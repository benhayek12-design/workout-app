// Executed inside the local Chrome page built by check_body.mjs.
const canvas = document.getElementById('model');
const report = {};
const bodyName = ({ david: 'Modern David', muscle: 'Hercules', female: 'Skinny Strong Girl', gym_girl: 'Muscular Female' })[bodyId];
const send = (key, body) => fetch('/' + key, { method: 'POST', body });

async function save(sheet, key) {
  const blob = await new Promise(resolve => sheet.canvas.toBlob(resolve, 'image/jpeg', 0.951));
  if (!blob || !(await send(key, blob)).ok) throw Error('Failed to save ' + key);
}

function panel(cols, rows, width, height) {
  const sheet = document.createElement('canvas');
  sheet.width = cols * width;
  sheet.height = rows * height;
  const ctx = sheet.getContext('2d');
  ctx.fillStyle = '#DDE1E4';
  ctx.fillRect(0, 0, sheet.width, sheet.height);
  ctx.font = '600 ' + (width > 300 ? 23 : 16) + 'px Arial';
  ctx.textAlign = 'center';
  ctx.fillStyle = '#27313a';
  return {
    canvas: sheet,
    paint(index, source, name) {
      const x = index % cols * width, y = Math.floor(index / cols) * height;
      ctx.drawImage(source, x, y, width, height - 48);
      ctx.fillText(name, x + width / 2, y + height - 21);
    },
  };
}

// Find the largest solid red square, using one row of the previous results.
// Its centre is a visible tap target even for split or curved muscle regions.
function redTarget(image) {
  const { width, height } = image;
  const pixels = image.getContext('2d').getImageData(0, 0, width, height).data;
  const row = new Uint16Array(width);
  let count = 0, best = 0, cx = 0, cy = 0;
  for (let y = 0; y < height; y++) {
    let diagonal = 0;
    for (let x = 0; x < width; x++) {
      const k = 4 * (x + y * width);
      const above = row[x];
      const red = pixels[k] > pixels[k+1] * 2 && pixels[k] > pixels[k+1] + 18 && pixels[k+3] > 200;
      row[x] = red ? 1 + Math.min(above, diagonal, x ? row[x-1] : 0) : 0;
      diagonal = above;
      if (!red) continue;
      count++;
      if (row[x] > best) {
        best = row[x];
        cx = x - (best - 1) / 2;
        cy = y - (best - 1) / 2;
      }
    }
  }
  if (!count) throw Error('Highlight has no visible pixels');
  return { count, best, x: (cx + .5) / width * canvas.clientWidth, y: (cy + .5) / height * canvas.clientHeight };
}

function pointer(type, x, y) {
  canvas.dispatchEvent(new PointerEvent(type, {
    pointerId: 1, pointerType: 'touch', clientX: x, clientY: y, bubbles: true,
  }));
}

let picked = null;
const onPick = id => { picked = id; };
function tap(x, y) {
  picked = null;
  pointer('pointerdown', x, y);
  pointer('pointerup', x, y);
  return picked;
}

const targets = bodyId === 'gym_girl' ? {
  plinth: [0,.024], leftHand: [-.292,.905], rightHand: [.292,.905], shorts: [0,.981],
  leftKnee: [-.111,.58], rightKnee: [.111,.58], leftFoot: [-.151,.102], rightFoot: [.151,.102],
  baseTop: [0,.05], outerBase: [.285,.038],
} : bodyId === 'female' ? {
  plinth: [0,.042], leftHand: [-.335,.88], rightHand: [.335,.88], shorts: [0,.981],
  leftKnee: [-.109,.613], rightKnee: [.109,.613], leftFoot: [-.15,.126], rightFoot: [.15,.126],
  baseTop: [0,.086], outerBase: [.29,.074],
} : bodyId === 'muscle' ? {
  plinth: [0,.045], leftHand: [-.308,.84], rightHand: [.305,.84], shorts: [0,.92],
  leftKnee: [-.13,.585], rightKnee: [.13,.585], leftFoot: [-.185,.129], rightFoot: [.185,.129],
  baseTop: [0,.094], outerBase: [.33,.087],
} : {
  plinth: [0,.045], leftHand: [-.315,.81], rightHand: [.216,.848], shorts: [-.079,.924],
  leftKnee: [-.153,.55], rightKnee: [.107,.551], leftFoot: [-.11,.125], rightFoot: [.256,.127],
};

try {
  const gl = canvas.getContext('webgl', { antialias: false, alpha: true });
  let view = createBodyViewer(canvas, await prepare(previous), { onPick });
  function snap(yaw, name = null) {
    // Set an exact camera angle and return to Body mode for red overlays and taps.
    view.setReview({ yaw, zoom: 1, x: 0, y: .9 });
    view.setReview(null);
    view.setLevels(name ? { [name]: 1 } : {});
    return view.snapshot();
  }
  const details = bodyId === 'female' ? panel(4,1,480,897) : null;
  function closeups(offset, name) {
    if (!details) return;
    for (const [i, y, zoom, label] of [[0,1.618,4.45,'Face and hair'], [1,1.18,2.52,'Clothing']]) {
      view.setReview({yaw:0,zoom,x:0,y});
      details.paint(i*2+offset,view.snapshot(),name+' · '+label);
    }
    view.setReview(null);
  }
  closeups(0, 'Previous');
  const pair = panel(4, 1, 425, 800);
  pair.paint(0, snap(0), 'Previous · Front');
  pair.paint(3, snap(Math.PI), 'Previous · Back');
  view.destroy();
  const ready = await prepare(current);
  if (current.normalMap) {
    if (!ready.normalImage) throw Error('Normal map did not decode');
    view = createBodyViewer(canvas, current, { onPick });
    const fallback = snap(0);
    const pixel = c => c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    const before = pixel(fallback);
    view.destroy();
    view = createBodyViewer(canvas, ready, { onPick });
    const after = pixel(snap(0));
    let changed = 0;
    for (let i=0; i<after.length; i+=4) if (Math.abs(after[i]-before[i]) > 5) changed++;
    report.normalDetail = [ready.normalImage.width, ready.normalImage.height, changed];
    if (gl.getParameter(gl.MAX_VARYING_VECTORS) >= 10 && gl.getParameter(gl.MAX_VERTEX_ATTRIBS) >= 8 && changed < 500)
      throw Error('Normal map did not affect the rendered statue');
  } else view = createBodyViewer(canvas, ready, { onPick });
  closeups(1, 'New');
  if (details) await save(details, 'detail');
  pair.paint(1, snap(0), bodyName + ' · Front');
  pair.paint(2, snap(Math.PI), bodyName + ' · Back');
  await save(pair, 'pair');

  const all = panel(7, 4, 244, 474);
  const red = panel(4, 1, 425, 800);
  report.tests = [];
  for (const [index, muscle] of muscles.entries()) {
    const image = snap(muscle.faceAngle[bodyId], muscle.id);
    all.paint(index, image, muscle.name);
    const spot = ['chest', 'brachialis', 'lats', 'ankles_feet'].indexOf(muscle.id);
    if (spot >= 0) red.paint(spot, image, muscle.name);
    const {count, best, x, y} = redTarget(image);
    const actual = tap(x, y);
    report.tests.push([muscle.id, count, best, actual === muscle.id ? 'ok' : actual]);
  }
  report.correct = report.tests.filter(test => test[3] === 'ok').length;
  await save(all, 'all');
  await save(red, 'red');

  const orbit = panel(6, 2, 270, 526);
  for (let j = 0; j < 12; j++) orbit.paint(j, snap(j * Math.PI / 6), j * 30 + '°');
  await save(orbit, 'orbit');
  snap(0);
  const scale = pixelsPerUnit(canvas.clientWidth, canvas.clientHeight, 1);
  report.taps = Object.fromEntries(Object.entries(targets).map(([key, [x, y]]) => [
    key, tap(canvas.clientWidth / 2 + x * scale, canvas.clientHeight / 2 - (y - .9) * scale),
  ]));

  pointer('pointerdown', 90, 340);
  pointer('pointermove', 180, 340);
  view.snapshot();
  report.moving = [gl.drawingBufferWidth, gl.drawingBufferHeight];
  pointer('pointerup', 180, 340);
  view.snapshot();
  report.rest = [gl.drawingBufferWidth, gl.drawingBufferHeight];
  report.glError = gl.getError();
  view.destroy();
} catch (error) {
  report.error = String(error);
  report.stack = error.stack;
}
await send('log', JSON.stringify(report));
