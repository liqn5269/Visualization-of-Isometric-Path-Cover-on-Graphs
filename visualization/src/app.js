const $ = (selector) => document.querySelector(selector);
const svg = $('#graph');
const SVG_NS = 'http://www.w3.org/2000/svg';
const COLORS = ['#e65745', '#2f7dec', '#169579', '#a75dd2', '#e49318', '#0c8caa'];
const EXAMPLES = {
  tree: 'a b\na c\nb d\nb e\nc f\nc g\nf h\nf i',
  general: 'a c\na d\na e\nb c\nb d\nb e',
  block: 'a b\na c\nb c\nc d\nc e\nd e',
  cactus: 'a b\nb c\nc d\nd a\na e\ne f\nf a',
  'clique-cycle': 'a b\na c\na x\nb c\nb x\nc x\nc d\nd e\ne f\nf c',
  oracle: 'a b\na c\nb d\nc d\nb c',
  blank: ''
};
const EXAMPLE_ALGORITHMS = { tree: 'tree-dfs', general: 'general-bfs-dag', block: 'block-graph', cactus: 'cactus', 'clique-cycle': 'clique-cycle', oracle: 'exhaustive-oracle' };

let graph = { nodes: [], edges: [], positions: {} };
let mode = 'node';
let edgeStart = null;
let draggedNode = null;
let result = null;
let traceStep = 0;
let selectedPath = null;
let timer = null;
let recommendationTimer = null;
let latestReport = null;
let camera = { x: 0, y: 0, width: 900, height: 560 };
let spaceHeld = false;
let panStart = null;
const WORLD = { minX: -1800, maxX: 2700, minY: -1120, maxY: 1680 };

function applyCamera() {
  svg.setAttribute('viewBox', camera.x + ' ' + camera.y + ' ' + camera.width + ' ' + camera.height);
}

function clampCamera() {
  camera.width = Math.max(260, Math.min(3600, camera.width));
  camera.height = Math.max(162, Math.min(2240, camera.height));
  camera.x = Math.max(WORLD.minX, Math.min(WORLD.maxX - camera.width, camera.x));
  camera.y = Math.max(WORLD.minY, Math.min(WORLD.maxY - camera.height, camera.y));
}

function zoomAt(factor, clientX, clientY) {
  const focus = clientX === undefined ? { x: camera.x + camera.width / 2, y: camera.y + camera.height / 2 } : pointFromEvent({ clientX, clientY });
  const oldWidth = camera.width;
  const oldHeight = camera.height;
  camera.width *= factor;
  camera.height *= factor;
  camera.x = focus.x - (focus.x - camera.x) * camera.width / oldWidth;
  camera.y = focus.y - (focus.y - camera.y) * camera.height / oldHeight;
  clampCamera(); applyCamera();
}

function resetCamera() {
  camera = { x: 0, y: 0, width: 900, height: 560 };
  applyCamera();
}

function uniqueNodeName() {
  let number = graph.nodes.length;
  let label = '';
  do {
    label = String.fromCharCode(97 + (number % 26)) + label;
    number = Math.floor(number / 26) - 1;
  } while (number >= 0);
  return graph.nodes.includes(label) ? 'v' + (graph.nodes.length + 1) : label;
}

function updateCounts() {
  $('#node-count').textContent = graph.nodes.length + ' nodes';
  $('#metric-vertices').textContent = graph.nodes.length;
  $('#metric-edges').textContent = graph.edges.length;
}

function formatBytes(bytes) {
  const value = Number(bytes);
  if (!Number.isFinite(value) || value < 0) return '—';
  if (value < 1024) return Math.round(value) + ' B';
  if (value < 1024 * 1024) return (value / 1024).toFixed(1) + ' KiB';
  return (value / (1024 * 1024)).toFixed(2) + ' MiB';
}

function updateRootSelect() {
  const prior = $('#root').value;
  $('#root').innerHTML = graph.nodes.map((node) => '<option value="' + node + '">' + node + '</option>').join('');
  if (graph.nodes.includes(prior)) $('#root').value = prior;
}

function writeEdgeList() {
  $('#edges').value = graph.edges.map((edge) => edge[0] + ' ' + edge[1]).join('\n');
}

function ensurePositions() {
  graph.nodes.forEach((node, index) => {
    if (graph.positions[node]) return;
    const angle = (index / Math.max(graph.nodes.length, 1)) * Math.PI * 2 - Math.PI / 2;
    graph.positions[node] = { x: 450 + 250 * Math.cos(angle), y: 280 + 185 * Math.sin(angle) };
  });
}

function readEdgeList() {
  const edges = [];
  $('#edges').value.split('\n').forEach((line) => {
    const clean = line.trim();
    if (!clean || clean.startsWith('#')) return;
    const parts = clean.replace(/[,—–-]/g, ' ').split(/\s+/);
    if (parts.length > 1 && parts[0] !== parts[1]) edges.push([parts[0], parts[1]].sort());
  });
  const deDuplicated = new Map();
  edges.forEach((edge) => deDuplicated.set(edge.join('\0'), edge));
  graph.edges = Array.from(deDuplicated.values());
  graph.nodes = Array.from(new Set(graph.edges.flat())).sort();
  ensurePositions();
  updateRootSelect();
  updateCounts();
  renderGraph();
  scheduleRecommendation();
}

function makeSvgElement(name, attributes) {
  const element = document.createElementNS(SVG_NS, name);
  Object.entries(attributes).forEach(([key, value]) => element.setAttribute(key, value));
  return element;
}

function edgeExists(a, b) {
  return graph.edges.some((edge) => edge.includes(a) && edge.includes(b));
}

function pathColorForEdge(a, b) {
  if (!result) return null;
  const key = [a, b].sort().join('\0');
  for (let i = 0; i < result.paths.length; i += 1) {
    if (selectedPath !== null && selectedPath !== i) continue;
    const path = result.paths[i];
    for (let j = 0; j < path.length - 1; j += 1) {
      if ([path[j], path[j + 1]].sort().join('\0') === key) return COLORS[i % COLORS.length];
    }
  }
  return null;
}

function renderGraph() {
  svg.innerHTML = '';
  const event = result && result.trace[traceStep] ? result.trace[traceStep] : null;
  const active = new Set(event ? event.activeNodes : []);
  graph.edges.forEach(([a, b]) => {
    const from = graph.positions[a];
    const to = graph.positions[b];
    const color = pathColorForEdge(a, b);
    const line = makeSvgElement('line', { x1: from.x, y1: from.y, x2: to.x, y2: to.y, class: 'edge' + (color ? ' covered' : '') });
    line.dataset.edge = a + '\0' + b;
    if (color) line.style.stroke = color;
    svg.append(line);
  });
  graph.nodes.forEach((node) => {
    const point = graph.positions[node];
    const group = makeSvgElement('g', { 'data-node': node });
    const circle = makeSvgElement('circle', { cx: point.x, cy: point.y, r: 25, class: 'node' + (edgeStart === node ? ' selected' : '') + (active.has(node) ? ' active' : '') });
    const label = makeSvgElement('text', { x: point.x, y: point.y, class: 'node-label' });
    label.textContent = node;
    group.append(circle, label);
    if (event && event.data && event.data.layers && event.data.layers[node] !== undefined) {
      const distance = makeSvgElement('text', { x: point.x, y: point.y + 46, class: 'distance' });
      distance.textContent = 'd=' + event.data.layers[node];
      group.append(distance);
    }
    svg.append(group);
  });
  updateCounts();
}

function pointFromEvent(event) {
  const box = svg.getBoundingClientRect();
  const scale = Math.min(box.width / camera.width, box.height / camera.height);
  const contentWidth = camera.width * scale;
  const contentHeight = camera.height * scale;
  const offsetX = (box.width - contentWidth) / 2;
  const offsetY = (box.height - contentHeight) / 2;
  const graphPoint = {
    x: camera.x + (event.clientX - box.left - offsetX) / scale,
    y: camera.y + (event.clientY - box.top - offsetY) / scale
  };
  return {
    x: Math.max(WORLD.minX + 30, Math.min(WORLD.maxX - 30, graphPoint.x)),
    y: Math.max(WORLD.minY + 30, Math.min(WORLD.maxY - 30, graphPoint.y))
  };
}

function setMode(nextMode) {
  mode = nextMode;
  edgeStart = null;
  document.querySelectorAll('.tool').forEach((button) => button.classList.toggle('active', button.dataset.mode === mode));
  const messages = { node: 'Click blank space to add a vertex; drag nodes to move them.', edge: 'Click a first vertex, then a second vertex to add an edge.', delete: 'Click a vertex or edge to delete it.' };
  $('#legend-text').textContent = messages[mode];
  renderGraph();
}

svg.addEventListener('pointerdown', (event) => {
  const nodeElement = event.target.closest('[data-node]');
  const edgeElement = event.target.closest('[data-edge]');
  if (nodeElement) {
    const node = nodeElement.dataset.node;
    if (mode === 'delete') {
      graph.nodes = graph.nodes.filter((value) => value !== node);
      graph.edges = graph.edges.filter((edge) => !edge.includes(node));
      delete graph.positions[node];
      writeEdgeList(); updateRootSelect(); renderGraph(); scheduleRecommendation();
      return;
    }
    if (mode === 'edge') {
      if (edgeStart && edgeStart !== node) {
        if (!edgeExists(edgeStart, node)) graph.edges.push([edgeStart, node]);
        edgeStart = null; writeEdgeList(); renderGraph(); scheduleRecommendation();
      } else { edgeStart = node; renderGraph(); }
      return;
    }
    draggedNode = node;
    svg.setPointerCapture(event.pointerId);
    return;
  }
  if (edgeElement && mode === 'delete') {
    const [a, b] = edgeElement.dataset.edge.split('\0');
    graph.edges = graph.edges.filter((edge) => edge[0] !== a || edge[1] !== b);
    writeEdgeList(); renderGraph(); scheduleRecommendation();
    return;
  }
  if (spaceHeld) {
    panStart = { clientX: event.clientX, clientY: event.clientY, x: camera.x, y: camera.y };
    svg.setPointerCapture(event.pointerId);
    return;
  }
  if (mode === 'node') {
    const point = pointFromEvent(event);
    const node = uniqueNodeName();
    graph.nodes.push(node);
    graph.positions[node] = point;
    updateRootSelect(); writeEdgeList(); renderGraph(); scheduleRecommendation();
  }
});

svg.addEventListener('pointermove', (event) => {
  if (panStart) {
    const box = svg.getBoundingClientRect();
    const scale = Math.min(box.width / camera.width, box.height / camera.height);
    camera.x = panStart.x - (event.clientX - panStart.clientX) / scale;
    camera.y = panStart.y - (event.clientY - panStart.clientY) / scale;
    clampCamera(); applyCamera();
    return;
  }
  if (!draggedNode) return;
  graph.positions[draggedNode] = pointFromEvent(event);
  renderGraph();
});
svg.addEventListener('pointerup', () => { draggedNode = null; panStart = null; });
svg.addEventListener('contextmenu', (event) => event.preventDefault());
svg.addEventListener('wheel', (event) => {
  event.preventDefault();
  zoomAt(event.deltaY < 0 ? 0.85 : 1 / 0.85, event.clientX, event.clientY);
}, { passive: false });

function renderPaths() {
  const box = $('#path-results');
  if (!result) {
    box.innerHTML = '<h3>Recovered isometric paths</h3><p class="muted">Run an algorithm to list and colour its paths.</p>';
    return;
  }
  const heading = result.maturity === 'literature-backed-approximation'
    ? 'BFS/DAG path-cover size (upper bound) · ' + result.ipc_number
    : 'Recovered isometric paths · IPC number ' + result.ipc_number;
  box.innerHTML = '<h3>' + heading + '</h3>' + result.paths.map((path, index) =>
    '<button class="path-chip ' + (selectedPath === index ? 'focus' : '') + '" data-path="' + index + '" style="--path:' + COLORS[index % COLORS.length] + '">P' + (index + 1) + ': ' + path.join(' → ') + '</button>'
  ).join('');
  box.querySelectorAll('[data-path]').forEach((button) => {
    button.onclick = () => { selectedPath = selectedPath === Number(button.dataset.path) ? null : Number(button.dataset.path); renderPaths(); renderGraph(); };
  });
}

function currentPhases() {
  if (!result) return [];
  return Array.from(new Map(result.trace.map((event) => [event.phase, event])).values()).slice(0, 4);
}

function renderTimeline() {
  const phases = currentPhases();
  if (!phases.length) { $('#timeline').innerHTML = '<li class="empty">Run an algorithm to generate its trace.</li>'; $('#phase-badges').innerHTML = ''; return; }
  const activePhase = result.trace[traceStep].phase;
  $('#timeline').innerHTML = phases.map((event, index) => '<li data-n="' + (index + 1) + '" class="' + (event.phase === activePhase ? 'active' : '') + '"><strong>' + event.phase + '</strong><br><span>' + event.description + '</span></li>').join('');
  $('#phase-badges').innerHTML = phases.map((event, index) => '<span class="' + (event.phase === activePhase ? 'active' : '') + '">' + (index + 1) + '</span>').join('');
}

function describeReport(report) {
  const labels = [];
  if (report.is_tree) labels.push('Tree');
  else if (report.is_block_graph) labels.push('Block graph');
  else if (report.is_cactus) labels.push('Cactus');
  else if (report.is_clique_cycle_block_graph) labels.push('Clique-cycle block graph');
  else labels.push('General graph');
  return labels.join(' · ');
}

function recommendedAlgorithm(report) {
  if (report.is_tree) return 'tree-dfs';
  if (report.is_block_graph) return 'block-graph';
  if (report.is_cactus) return report.cactus_exact_issues.length ? 'general-bfs-dag' : 'cactus';
  if (report.is_clique_cycle_block_graph) return report.clique_cycle_exact_issues.length ? 'general-bfs-dag' : 'clique-cycle';
  if (graph.nodes.length <= 18) return 'exhaustive-oracle';
  return 'general-bfs-dag';
}

function structuredExactIssue(report, algorithm) {
  if (algorithm === 'cactus' && report && report.cactus_exact_issues.length) return report.cactus_exact_issues.join('; ');
  if (algorithm === 'clique-cycle' && report && report.clique_cycle_exact_issues.length) return report.clique_cycle_exact_issues.join('; ');
  return null;
}

async function detectAndRecommend() {
  if (!graph.nodes.length) {
    $('#detection').textContent = 'Add a graph to detect a suitable algorithm.';
    return;
  }
  try {
    const response = await fetch('http://127.0.0.1:8000/api/classify', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ graph: { nodes: graph.nodes, edges: graph.edges } })
    });
    if (!response.ok) throw new Error('classification unavailable');
    const report = await response.json();
    latestReport = report;
    const choice = recommendedAlgorithm(report);
    $('#algorithm').value = choice;
    $('#algorithm-label').textContent = $('#algorithm').selectedOptions[0].text;
    const requestedStructuredAlgorithm = report.is_cactus ? 'cactus' : report.is_clique_cycle_block_graph ? 'clique-cycle' : null;
    const safetyIssue = requestedStructuredAlgorithm ? structuredExactIssue(report, requestedStructuredAlgorithm) : null;
    if (safetyIssue) {
      $('#detection').textContent = 'Detected: ' + describeReport(report) + ' · Exact structured DP is disabled for this graph: ' + safetyIssue + '. General BFS/DAG approximation selected.';
    } else if (choice === 'exhaustive-oracle') {
      $('#detection').textContent = 'Detected: General graph with ' + graph.nodes.length + ' vertices · Exact exhaustive oracle selected for independent verification (n ≤ 18).';
    } else if (choice === 'general-bfs-dag') {
      $('#detection').textContent = 'Detected: General graph · BFS/DAG is the available approximation. Its displayed path count is an upper bound, not exact ip(G).';
    } else {
      $('#detection').textContent = 'Detected: ' + describeReport(report) + ' · Recommended and selected: ' + $('#algorithm').selectedOptions[0].text;
    }
    return report;
  } catch (_) {
    latestReport = null;
    $('#detection').textContent = 'Graph detection will run when the local algorithm service is available.';
    return null;
  }
}

function scheduleRecommendation() {
  clearTimeout(recommendationTimer);
  recommendationTimer = setTimeout(detectAndRecommend, 160);
}

function showStep(index) {
  if (!result) return;
  traceStep = Math.max(0, Math.min(result.trace.length - 1, index));
  const event = result.trace[traceStep];
  $('#step-count').textContent = (traceStep + 1) + ' / ' + result.trace.length;
  $('#trace-title').textContent = event.title;
  $('#trace-desc').textContent = event.description;
  $('#trace-metric').textContent = (event.metrics.operations || 0) + ' operations · ' + (event.metrics.comparisons || 0) + ' comparisons · ' + (event.metrics.matching_attempts || 0) + ' matching attempts';
  renderGraph(); renderTimeline();
}

function isOutsideExactResearchScope(report) {
  return report && !report.is_tree && !report.is_block_graph && !report.is_cactus && !report.is_clique_cycle_block_graph && graph.nodes.length > 12;
}

function openUnsupportedModal() { $('#unsupported-modal').hidden = false; }
function closeUnsupportedModal() { $('#unsupported-modal').hidden = true; }

async function runAlgorithm(allowApproximation) {
  if (!graph.nodes.length) { $('#error').textContent = 'Please add at least one vertex or edge first.'; return; }
  const report = latestReport || await detectAndRecommend();
  if (!allowApproximation && isOutsideExactResearchScope(report)) {
    openUnsupportedModal();
    return;
  }
  const safetyIssue = structuredExactIssue(report, $('#algorithm').value);
  if (safetyIssue) {
    $('#error').textContent = 'Exact visualisation is disabled: ' + safetyIssue + '. Choose General IPC Approximation — BFS/DAG or reduce the largest block.';
    return;
  }
  $('#error').textContent = ''; $('#run').disabled = true; $('#run').innerHTML = 'Running…';
  selectedPath = null;
  try {
    const response = await fetch('http://127.0.0.1:8000/api/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ graph: { nodes: graph.nodes, edges: graph.edges }, algorithm_id: $('#algorithm').value, root: $('#root').value, trace_enabled: true })
    });
    const data = await response.json();
    if (!response.ok) {
      $('#error').textContent = 'Cannot run algorithm: ' + (data.detail || 'Algorithm rejected this input.');
      return;
    }
    result = data; traceStep = 0;
    $('#claim').textContent = data.maturity + ': ' + data.exactness_claim;
    $('#graph-title').textContent = 'Execution graph';
    $('#metric-comparisons').textContent = data.metrics.comparisons;
    $('#metric-time').textContent = data.metrics.elapsed_ms + ' ms';
    $('#metric-memory').textContent = formatBytes(data.metrics.peak_memory_bytes);
    const scope = data.maturity === 'literature-backed-approximation' ? ' This is a valid approximation cover, not a proof of exact ip(G).' : '';
    $('#validation').textContent = data.validation.valid ? '✓ Valid cover: every output path is isometric.' + scope : '✕ ' + data.validation.messages.join(' ');
    renderPaths(); showStep(0);
  } catch (error) {
    $('#error').textContent = 'Cannot run algorithm: ' + error.message + ' Ensure the backend service is running on port 8000.';
  } finally {
    $('#run').disabled = false; $('#run').innerHTML = 'Run algorithm <span>→</span>';
  }
}

function playTrace() {
  if (!result) return;
  if (timer) { clearInterval(timer); timer = null; $('#play').textContent = 'Play trace'; return; }
  $('#play').textContent = 'Pause trace';
  timer = setInterval(() => {
    if (traceStep >= result.trace.length - 1) { clearInterval(timer); timer = null; $('#play').textContent = 'Play trace'; }
    else showStep(traceStep + 1);
  }, 700);
}

$('#edges').addEventListener('change', readEdgeList);
$('#example').onchange = (event) => {
  const example = event.target.value;
  $('#edges').value = EXAMPLES[example];
  graph = { nodes: [], edges: [], positions: {} };
  result = null;
  readEdgeList();
  if (EXAMPLE_ALGORITHMS[example]) {
    $('#algorithm').value = EXAMPLE_ALGORITHMS[example];
    $('#algorithm-label').textContent = $('#algorithm').selectedOptions[0].text;
  }
  renderPaths(); renderTimeline();
};
$('#algorithm').onchange = () => { $('#algorithm-label').textContent = $('#algorithm').selectedOptions[0].text; $('#claim').textContent = 'The result will state the algorithm maturity, scope and exactness claim.'; };
$('#run').onclick = () => runAlgorithm(false); $('#play').onclick = playTrace;
$('#prev').onclick = () => showStep(traceStep - 1); $('#next').onclick = () => showStep(traceStep + 1);
$('#clear').onclick = () => { $('#edges').value = ''; graph = { nodes: [], edges: [], positions: {} }; result = null; readEdgeList(); renderPaths(); renderTimeline(); };
$('#zoom-in').onclick = () => zoomAt(0.8);
$('#zoom-out').onclick = () => zoomAt(1.25);
$('#zoom-reset').onclick = resetCamera;
$('#modal-cancel').onclick = closeUnsupportedModal;
$('#modal-approx').onclick = () => {
  closeUnsupportedModal();
  $('#algorithm').value = 'general-bfs-dag';
  $('#algorithm-label').textContent = $('#algorithm').selectedOptions[0].text;
  runAlgorithm(true);
};
window.addEventListener('keydown', (event) => { if (event.code === 'Space' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) { spaceHeld = true; event.preventDefault(); } });
window.addEventListener('keyup', (event) => { if (event.code === 'Space') spaceHeld = false; });
document.querySelectorAll('.tool').forEach((button) => { button.onclick = () => setMode(button.dataset.mode); });
resetCamera(); readEdgeList(); renderPaths(); renderTimeline(); scheduleRecommendation();
if (window.location.protocol === 'file:') {
  $('#error').textContent = 'For reliable API access, open this visualizer at http://127.0.0.1:5173 rather than as a file.';
}
