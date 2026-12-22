/* Video Studio Pro — panel móvil de 6 pestañas */
const $ = (id) => document.getElementById(id);
const $$ = (sel, el = document) => Array.from(el.querySelectorAll(sel));

let PRESETS = [];
let TECNICAS = {};
let ENGINES = {};
let FLOW = {};
let currentProject = null;
let currentProjectFull = null;
let selectedPreset = 'docu_3d';
let selectedMode = 'auto';
let selectedDur = 10;
let sceneCountTouched = false;
let analysesCache = [];
let channelsCache = [];
let activeJobId = null;
let jobPollTimer = null;
let pendingTema = null;

/* ---------------- utilidades ---------------- */
function toast(msg) {
  const t = $('toast'); t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(window.__toastT);
  window.__toastT = setTimeout(() => t.classList.add('hidden'), 2400);
}
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m])); }
async function api(url, opts = {}) {
  const r = await fetch(url, opts);
  const ct = r.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && data.detail) || (typeof data === 'string' ? data : 'Error de conexión'));
  return data;
}
function setStatus(el, text, kind = 'neutral') { if (!el) return; el.textContent = text; el.className = `status-pill ${kind}`; }
function fmtDate(iso) { try { return new Date(iso).toLocaleString(); } catch { return iso || ''; } }
function presetById(id) { return PRESETS.find(p => p.id === id) || PRESETS[0] || {}; }
async function copyText(text) {
  try { await navigator.clipboard.writeText(text || ''); toast('Copiado ✅'); }
  catch {
    const ta = document.createElement('textarea'); ta.value = text || ''; document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); ta.remove(); toast('Copiado ✅');
  }
}

/* ---------------- navegación ---------------- */
function showTab(tab) {
  $$('.panel').forEach(p => p.classList.toggle('active', p.id === `tab-${tab}`));
  $$('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  $$('.bnav').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  if (tab === 'proyectos') loadProjects();
  if (tab === 'crear') { loadProjectIntoCrear(); }
  if (tab === 'escenas') { loadProjectIntoEscenas(); pollJob(); }
  if (tab === 'espia') { loadChannels(); loadAnalyses(); loadLibrary(); }
  if (tab === 'galeria') { loadGallery(); }
  try { localStorage.setItem('vs_tab', tab); } catch {}
}
$$('.nav-btn').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));
$$('.bnav').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));

/* ---------------- presets + crear ---------------- */
async function loadPresets() {
  const data = await api('/api/presets');
  PRESETS = data.presets || [];
  TECNICAS = data.tecnicas || {};
  ENGINES = data.engines || {};
  FLOW = data.flow || {};
  // grid Crear
  $('presetGrid').innerHTML = PRESETS.map(p => `
    <button type="button" class="preset-card ${p.id === selectedPreset ? 'active' : ''}" data-preset="${esc(p.id)}">
      <span class="preset-check">✓</span>
      <img class="preset-thumb" src="${esc(p.thumbnail)}" alt="${esc(p.nombre)}" loading="lazy" />
      <div class="preset-name">${esc(p.nombre)}</div>
      <div class="preset-lema">${esc(p.lema || '')}</div>
    </button>`).join('');
  $$('#presetGrid .preset-card').forEach(b => b.addEventListener('click', () => selectPreset(b.dataset.preset, true)));
  // modal select
  $('modalPreset').innerHTML = PRESETS.map(p => `<option value="${esc(p.id)}">${esc(p.nombre)} — ${esc(p.lema || '')}</option>`).join('');
  // guía
  const gp = $('guidePresets');
  if (gp) gp.innerHTML = PRESETS.map(p => `
    <div class="preset-card" style="cursor:default">
      <img class="preset-thumb" src="${esc(p.thumbnail)}" alt="${esc(p.nombre)}" loading="lazy" />
      <div class="preset-name">${esc(p.nombre)}</div>
      <div class="preset-lema">${esc(p.lema || '')}</div>
    </div>`).join('');
  renderPresetInfo();
  renderEngineNote();
}

function renderEngineNote() {
  const e = ENGINES || {};
  const p = presetById(selectedPreset);
  let txt = 'Motor de guion: ';
  if (p && p.id === 'fruti_novela') {
    txt = 'Fruti Novela: Auto / Ollama bloqueados (candado). Solo «Director Prompt → Flow»: pega tu guion o usa el ejemplo y genera prompts para Google Flow.';
  } else if (e.llm) txt += `IA (${e.llm_model}) disponible.`;
  else if (e.ollama) txt += `Ollama local (${e.ollama_model}) disponible.`;
  else txt += 'modo manual/librería (sin clave de IA). La cantidad de escenas se recomienda automáticamente.';
  $('engineNote').textContent = txt;
}

function renderPresetInfo() {
  const p = presetById(selectedPreset);
  if (!p || !p.id) { $('presetInfo').innerHTML = ''; return; }
  const base = TECNICAS[p.base_tecnica] || p.base_tecnica || '';
  const apoyos = (p.apoyos || []).map(a => TECNICAS[a] || a);
  $('presetInfo').innerHTML = `
    <b>${esc(p.nombre)}</b> — ${esc(p.descripcion || p.lema || '')}
    <div class="tags">
      <span class="tag">Base: ${esc(base)}</span>
      ${apoyos.map(a => `<span class="tag">${esc(a)}</span>`).join('')}
      ${p.sfx ? '<span class="tag warn">SFX automáticos</span>' : ''}
      ${p.id === 'fruti_novela' ? '<span class="tag warn">Director Prompt → Flow · Auto/Ollama bloqueado</span>' : '<span class="tag">Escenas recomendadas por IA/ritmo</span>'}
    </div>`;
}

function applyModeUI() {
  const p = presetById(selectedPreset);
  const isFruti = p && p.id === 'fruti_novela';
  const autoBtn = $('modeAuto');
  const asBtn = $('modoAsistido');
  if (isFruti) {
    selectedMode = 'asistido';
    autoBtn.dataset.mode = 'auto';
    asBtn.dataset.mode = 'asistido';
    autoBtn.disabled = true;
    asBtn.disabled = false;
    autoBtn.innerHTML = 'Auto / Ollama <small>· bloqueado</small>';
    asBtn.innerHTML = 'Director Prompt → Flow <small>· recomendado</small>';
  } else {
    autoBtn.disabled = false;
    asBtn.disabled = false;
    autoBtn.innerHTML = 'Automático <small>· el motor crea todo</small>';
    asBtn.innerHTML = 'Asistido <small>· tú subes clips/imágenes por escena</small>';
  }
  $$('#modeRow .mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === selectedMode));
  const note = $('modeNote');
  if (isFruti) {
    note.innerHTML = '🔒 <b>Fruti Novela</b> queda bloqueado en <b>Director Prompt → Flow</b>: el Director divide tu guion (o el ejemplo) en escenas de 3–5 s y te entrega los prompts para Google Flow. <b>Auto / Ollama no se usan aquí.</b> Sube una imagen o clip (máx 5 s) por escena y renderiza.';
  } else {
    note.innerHTML = selectedMode === 'asistido'
      ? 'Modo <b>Asistido</b>: en Escenas podrás subir una imagen o un clip MP4 (máx 5 s) por escena. Si no subes nada, se usa el visual 2D automático del preset.'
      : 'Modo <b>Automático</b>: el motor crea todas las escenas con el estilo del preset, sin que subas archivos.';
  }
  const manualHint = $('manualHint');
  if (manualHint) {
    manualHint.textContent = isFruti
      ? 'Fruti Novela: pega tu guion base aquí (o deja el tema vacío para usar el ejemplo). El Director lo divide en escenas de 3–5 s y genera prompts para Flow. Auto / Ollama están bloqueados.'
      : 'Si lo dejas vacío: se usa IA si hay clave configurada u Ollama; si no, se usa el ejemplo del preset para esa duración (deja el tema vacío) o te pedirá pegar tu guion.';
  }
  const sceneHint = $('sceneCountHint');
  if (sceneHint) {
    sceneHint.innerHTML = isFruti
      ? 'La cantidad de escenas <b>no es fija</b>: el Director analiza tu guion y el ritmo y recomienda cuántas escenas de 3–5 s convienen. Después puedes ajustarla en Escenas.'
      : 'La cantidad de escenas <b>no es fija</b>: el Director (IA/Ollama o análisis de ritmo) recomienda cuántas escenas de 3–5 s convienen según el tema y el guion. Después puedes ajustarla.';
  }
  renderEngineNote();
}

async function selectPreset(id, persist = true) {
  selectedPreset = id;
  $$('#presetGrid .preset-card').forEach(b => b.classList.toggle('active', b.dataset.preset === id));
  renderPresetInfo();
  if (id === 'fruti_novela') selectedMode = 'asistido';
  applyModeUI();
  if (persist && currentProject) {
    try {
      const r = await api(`/api/projects/${currentProject}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset: id, mode: id === 'fruti_novela' ? 'asistido' : selectedMode }),
      });
      currentProjectFull = r.project;
      await refreshProjectSelects();
    } catch (e) { /* noop */ }
  }
}

$$('#modeRow .mode-btn').forEach(b => b.addEventListener('click', async () => {
  if (b.disabled) return;
  const isFruti = presetById(selectedPreset).id === 'fruti_novela';
  if (isFruti && b.dataset.mode === 'auto') {
    toast('Fruti Novela: Auto / Ollama está bloqueado. Usa Director Prompt → Flow.'); return;
  }
  selectedMode = b.dataset.mode;
  applyModeUI();
  if (currentProject) {
    try {
      const r = await api(`/api/projects/${currentProject}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ mode: selectedMode }),
      });
      currentProjectFull = r.project;
    } catch (e) { /* noop */ }
  }
}));

$$('#durChips .chip').forEach(b => b.addEventListener('click', () => {
  selectedDur = Number(b.dataset.dur) || 10;
  $$('#durChips .chip').forEach(x => x.classList.toggle('active', x === b));
  if (!sceneCountTouched) {
    const inp = $('sceneCountAdjust');
    if (inp) inp.placeholder = 'Auto';
  }
}));

async function loadProjectIntoCrear() {
  if (pendingTema) {
    $('crearTema').value = pendingTema;
    pendingTema = null;
  }
  if (!currentProject) {
    applyModeUI();
    return;
  }
  try {
    const data = await api(`/api/projects/${currentProject}`);
    currentProjectFull = data.project;
    const script = data.project.script && data.project.script.escenas ? data.project.script : null;
    const meta = (script && script.meta) || {};
    const pid = data.project.preset || meta.preset || 'docu_3d';
    selectedPreset = pid;
    selectedMode = data.project.mode || meta.modo || (pid === 'fruti_novela' ? 'asistido' : 'auto');
    if (pid === 'fruti_novela') selectedMode = 'asistido';
    $$('#presetGrid .preset-card').forEach(b => b.classList.toggle('active', b.dataset.preset === pid));
    renderPresetInfo();
    applyModeUI();
    if (!$('crearTema').value.trim()) $('crearTema').value = meta.tema_usuario || data.project.topic || '';
    const dur = Number(meta.duracion_objetivo_seg || 0);
    if (dur) {
      selectedDur = dur;
      $$('#durChips .chip').forEach(x => x.classList.toggle('active', Number(x.dataset.dur) === dur));
    }
    const rec = meta.recomendacion_escenas || {};
    const inp = $('sceneCountAdjust');
    if (inp && rec.cantidad) { inp.value = String(rec.cantidad); inp.min = String(rec.minimo || 1); inp.max = String(rec.maximo || 60); sceneCountTouched = false; }
  } catch (e) { /* noop */ }
}

$('btnGenerateGuion').addEventListener('click', async () => {
  const tema = $('crearTema').value.trim();
  const manual = $('crearManual').value.trim();
  const useReport = $('crearUseReport').checked;
  if (!tema && !manual) {
    // permitir ejemplo de biblioteca (tema vacío) solo si el preset tiene ejemplo para la duración
  }
  setStatus($('crearStatus'), 'Generando guion…', 'neutral');
  const btn = $('btnGenerateGuion'); btn.disabled = true;
  try {
    // 1) Asegurar proyecto
    if (!currentProject) {
      const fdP = new FormData();
      fdP.append('name', tema ? tema.slice(0, 60) : `${presetById(selectedPreset).nombre} ${selectedDur}s`);
      fdP.append('topic', tema);
      fdP.append('preset', selectedPreset);
      fdP.append('mode', selectedPreset === 'fruti_novela' ? 'asistido' : selectedMode);
      const rp = await api('/api/projects', { method: 'POST', body: fdP });
      currentProject = rp.project.id;
      currentProjectFull = rp.project;
    }
    // 2) Guardar preset/modo en el proyecto
    await api(`/api/projects/${currentProject}`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ preset: selectedPreset, mode: selectedPreset === 'fruti_novela' ? 'asistido' : selectedMode, topic: tema }),
    });
    // 3) Generar guion
    const fd = new FormData();
    fd.append('tema', tema);
    fd.append('duracion_objetivo', String(selectedDur));
    fd.append('preset', selectedPreset);
    fd.append('modo', selectedPreset === 'fruti_novela' ? 'asistido' : selectedMode);
    fd.append('texto_manual', manual);
    fd.append('usar_reporte', useReport ? 'true' : 'false');
    fd.append('project_id', String(currentProject));
    const sceneCount = $('sceneCountAdjust')?.value?.trim();
    if (sceneCount) fd.append('escenas_objetivo', sceneCount);
    const r = await api('/api/director/generate', { method: 'POST', body: fd });
    const n = (r.guion.escenas || []).length;
    const rec = ((r.guion.meta || {}).recomendacion_escenas || {});
    const recMsg = rec.cantidad ? ` · ${rec.cantidad} escenas recomendadas` : '';
    setStatus($('crearStatus'), `Guion listo: ${n} escenas${recMsg} · motor: ${r.guion.meta?.motor_guion || 'manual'}`, 'ok');
    toast('Guion listo ✨');
    $('crearManual').value = '';
    sceneCountTouched = false;
    await refreshProjectSelects();
    showTab('escenas');
  } catch (e) {
    setStatus($('crearStatus'), 'Error: ' + e.message, 'err');
    alert(e.message);
  } finally { btn.disabled = false; }
});

/* ---------------- proyectos ---------------- */
function openNewProject() {
  $('modal').classList.remove('hidden');
  $('modalProjectName').value = '';
  $('modalProjectTopic').value = '';
  $('modalProjectName').focus();
}
$('btnNewProject').addEventListener('click', openNewProject);
$('btnNewFromCrear')?.addEventListener('click', openNewProject);
$('modalCancel').addEventListener('click', () => $('modal').classList.add('hidden'));
$('modalCreate').addEventListener('click', async () => {
  const name = $('modalProjectName').value.trim() || `Proyecto ${new Date().toLocaleDateString()}`;
  const topic = $('modalProjectTopic').value.trim();
  const preset = $('modalPreset').value || 'docu_3d';
  const fd = new FormData();
  fd.append('name', name); fd.append('topic', topic); fd.append('preset', preset);
  fd.append('mode', preset === 'fruti_novela' ? 'asistido' : 'auto');
  try {
    const r = await api('/api/projects', { method: 'POST', body: fd });
    currentProject = r.project.id;
    $('modal').classList.add('hidden');
    toast('Proyecto creado');
    selectedPreset = preset;
    selectedMode = r.project.mode || 'auto';
    $$('#durChips .chip').forEach(x => x.classList.toggle('active', Number(x.dataset.dur) === selectedDur));
    if (topic) $('crearTema').value = topic; else $('crearTema').value = '';
    await refreshProjectSelects();
    showTab('crear');
  } catch (e) { alert(e.message); }
});

async function loadProjects() {
  try {
    const data = await api('/api/projects');
    const grid = $('projectsGrid');
    const items = data.projects || [];
    if (!items.length) {
      grid.innerHTML = `<div class="card"><h3>No tienes proyectos todavía</h3><p class="muted">Toca <b>+ Nuevo</b> para crear tu primer video. Todo lo que hagas se guarda solo en tu cuenta.</p><button class="btn primary" id="emptyNew">+ Crear mi primer proyecto</button></div>`;
      $('emptyNew')?.addEventListener('click', openNewProject);
      return;
    }
    grid.innerHTML = items.map(p => `
      <div class="project-card ${currentProject === p.id ? 'active' : ''}" data-id="${p.id}">
        <div style="display:flex;gap:10px;align-items:flex-start">
          <img src="${esc(p.thumbnail)}" alt="" style="width:54px;aspect-ratio:9/16;object-fit:cover;border-radius:8px;border:1px solid #2a2a32;flex:0 0 auto" />
          <div style="min-width:0;flex:1">
            <div class="project-top">
              <div class="project-name">${esc(p.name)}</div>
              <span class="badge ${esc(p.status || 'Idea')}">${esc(p.status || 'Idea')}</span>
            </div>
            <div class="project-topic">${esc(p.topic || 'Sin tema todavía. Abre Crear para generar el guion.')}</div>
          </div>
        </div>
        <div class="card-actions">
          <button class="mini-btn" data-act="open" data-id="${p.id}">Abrir escenas</button>
          <button class="mini-btn" data-act="crear" data-id="${p.id}">Crear guion</button>
          <button class="mini-btn" data-act="galeria" data-id="${p.id}">Galería</button>
          <button class="mini-btn danger" data-act="del" data-id="${p.id}">Borrar</button>
        </div>
        <div class="project-meta"><span>${esc(presetById(p.preset).nombre || p.preset || '')} · ${esc(p.preset === 'fruti_novela' ? 'Prompt → Flow' : (p.mode === 'asistido' ? 'Asistido' : 'Automático'))} · ${p.scene_count || 0} escenas</span><span>${esc(fmtDate(p.updated_at))}</span></div>
      </div>`).join('');
    $$('#projectsGrid [data-act]').forEach(btn => btn.addEventListener('click', async (e) => {
      e.stopPropagation();
      const id = Number(btn.dataset.id); const act = btn.dataset.act;
      if (act === 'open' || act === 'crear' || act === 'galeria') {
        currentProject = id;
        await loadProjectIntoState(id);
        await refreshProjectSelects();
        showTab(act === 'open' ? 'escenas' : (act === 'crear' ? 'crear' : 'galeria'));
      }
      if (act === 'del') {
        if (!confirm('¿Borrar este proyecto? Esta acción no se puede deshacer.')) return;
        await api(`/api/projects/${id}`, { method: 'DELETE' });
        if (currentProject === id) { currentProject = null; currentProjectFull = null; }
        toast('Proyecto borrado');
        loadProjects(); refreshProjectSelects();
      }
    }));
  } catch (e) { /* noop */ }
}

async function loadProjectIntoState(id) {
  const data = await api(`/api/projects/${id}`);
  currentProjectFull = data.project;
  return data.project;
}

async function refreshProjectSelects() {
  const data = await api('/api/projects');
  const projects = data.projects || [];
  if (!currentProject && projects[0]) currentProject = projects[0].id;
  if (currentProject && !projects.some(p => p.id === currentProject)) currentProject = projects[0] ? projects[0].id : null;
  const opts = projects.map(p => `<option value="${p.id}" ${p.id === currentProject ? 'selected' : ''}>${esc(p.name)} (${esc(p.status || 'Idea')})</option>`).join('') || '<option value="">Sin proyectos</option>';
  ['crearProjectSelect', 'escenasProjectSelect', 'galleryProjectSelect'].forEach(id => { const el = $(id); if (el) { el.innerHTML = opts; el.value = currentProject || ''; } });
}
['crearProjectSelect', 'escenasProjectSelect', 'galleryProjectSelect'].forEach(id => {
  $(id)?.addEventListener('change', async (e) => {
    currentProject = Number(e.target.value) || null;
    try { await loadProjectIntoState(currentProject); } catch {}
    await refreshProjectSelects();
    if (id === 'crearProjectSelect') loadProjectIntoCrear();
    if (id === 'escenasProjectSelect') loadProjectIntoEscenas();
    if (id === 'galleryProjectSelect') loadGallery();
  });
});

/* ---------------- escenas ---------------- */
function sceneAssetUrl(scene) {
  if (!scene || !scene.asset_file || !currentProjectFull) return '';
  const uid = currentProjectFull.user_id;
  return `/media/user/${uid}/project/${currentProject}/asset/${encodeURIComponent(scene.asset_file)}`;
}

async function loadProjectIntoEscenas() {
  const wrap = $('scenesList');
  if (!currentProject) {
    $('escenasMeta').innerHTML = '<span class="muted small">Crea o selecciona un proyecto en Crear.</span>';
    wrap.innerHTML = '';
    $('guionEditor').value = '';
    return;
  }
  let project;
  try { project = await loadProjectIntoState(currentProject); } catch (e) { wrap.innerHTML = `<div class="muted">${esc(e.message)}</div>`; return; }
  const script = project.script && project.script.escenas ? project.script : null;
  const p = presetById(project.preset);
  const mode = project.mode || 'auto';
  if (!script) {
    $('escenasMeta').innerHTML = `<span class="tag">${esc(p.nombre || project.preset)}</span><span class="tag ${mode === 'asistido' ? 'warn' : ''}">${mode === 'asistido' ? 'Modo Asistido' : 'Modo Automático'}</span>`;
    $('sceneRecBox')?.classList.add('hidden');
    $('flowStatusBox')?.classList.add('hidden');
    wrap.innerHTML = `<div class="card"><h3>Este proyecto aún no tiene guion</h3><p class="muted">Ve a la pestaña <b>Crear</b>, escribe el tema y toca <b>Generar guion</b>.</p><button class="btn primary" id="goCrearFromEscenas">Ir a Crear</button></div>`;
    $('goCrearFromEscenas')?.addEventListener('click', () => showTab('crear'));
    $('guionEditor').value = '';
    return;
  }
  const meta = script.meta || {};
  const scenes = script.escenas || [];
  const total = scenes.reduce((a, s) => a + Number(s.duracion_seg || 0), 0);
  const rec = meta.recomendacion_escenas || {};
  const frutiFlow = (project.preset === 'fruti_novela');
  $('escenasMeta').innerHTML = `
    <span class="tag">${esc(p.nombre || project.preset)}</span>
    <span class="tag ${mode === 'asistido' ? 'warn' : ''}">${frutiFlow ? 'Director Prompt → Flow' : (mode === 'asistido' ? 'Modo Asistido · sube tus clips' : 'Modo Automático')}</span>
    <span class="tag">${scenes.length} escenas · ${total.toFixed(1)} s</span>
    <span class="tag">Voz: ${esc(project.voice || 'es-MX-JorgeNeural')}</span>
    <span class="tag">Motor: ${esc(meta.motor_guion || 'manual')}</span>
    ${frutiFlow ? '<span class="tag warn">Auto / Ollama bloqueado</span>' : ''}`;
  $('renderVoice').value = project.voice || 'es-MX-JorgeNeural';
  $('renderRate').value = meta.rate || '+0%';
  $('guionEditor').value = JSON.stringify(script, null, 2);
  renderSceneRecommendation(meta, scenes.length);
  renderFlowStatus();

  wrap.innerHTML = scenes.map((s, idx) => {
    const techId = s.tecnica_elegida || '';
    const techName = s.tecnica_nombre || TECNICAS[techId] || techId || 'Escena';
    const kws = s.palabras_destacadas || [];
    const ov = s.overlay || {};
    const ovBits = [];
    if (ov.dato) ovBits.push(`Dato: ${ov.dato}${ov.dato_etiqueta ? ' · ' + ov.dato_etiqueta : ''}`);
    if (ov.banner) ovBits.push(`Banner: ${ov.banner}`);
    if (ov.ribbon) ovBits.push(`Cinta: ${ov.ribbon}`);
    if (ov.recorte) ovBits.push(`Recorte: ${ov.recorte}`);
    const hasAsset = !!s.asset_file;
    const url = sceneAssetUrl(s);
    const kind = s.asset_kind || (s.asset_mode === 'video' ? 'video' : 'image');
    let media = '';
    if (hasAsset && url) {
      media = kind === 'video'
        ? `<video class="asset-preview" src="${url}" controls muted playsinline preload="metadata"></video><div class="asset-name">Clip: ${esc(s.asset_file)} · ${Number(s.asset_duration_sec || 0).toFixed(2)} s</div>`
        : `<img class="asset-preview photo" src="${url}" alt="asset escena ${idx + 1}" /><div class="asset-name">Imagen: ${esc(s.asset_file)}</div>`;
    } else {
      media = `<div class="asset-name">Sin archivo: se usará el visual automático del preset.</div>`;
    }
    const canUpload = mode === 'asistido';
    const flowReady = !!(FLOW && FLOW.enabled && FLOW.ready);
    const flowBtn = frutiFlow
      ? `<button class="copy-btn" data-send-flow="${idx}" ${flowReady ? '' : 'disabled title="Activa FLOW_MCP_ENABLED=true y prepara el conector (ver SETUP_WINDOWS.md)"'}>↗ Enviar a Flow</button>`
      : '';
    const promptLabel = frutiFlow ? 'Prompt para Google Flow (imagen/video)' : 'Prompt visual (imagen / video para Flow u otra IA)';
    return `
    <div class="scene-card" data-idx="${idx}" data-scene-id="${esc(s.id)}">
      <div class="scene-head">
        <div class="scene-num">Escena ${esc(s.id ?? idx + 1)} <span class="muted small">· ${esc(s.variant || '')}</span></div>
        <div class="scene-badges">
          <span class="tech-badge">🎬 ${esc(techName)}</span>
          <span class="dur-badge">${Number(s.duracion_seg || 0).toFixed(1)} s</span>
        </div>
      </div>
      <div class="scene-why"><b>Por qué:</b> ${esc(s.por_que || '')}</div>
      <div class="scene-block-label">Texto de voz</div>
      <div class="scene-text">${esc(s.texto_voz || '')}</div>
      <div class="scene-actions">
        <button class="copy-btn" data-copy-voice="${idx}">📋 Copiar texto de voz</button>
      </div>
      <div class="scene-block-label">${esc(promptLabel)}</div>
      <div class="scene-text">${esc(s.prompt_visual || s.image_prompt || '')}</div>
      <div class="scene-actions">
        <button class="copy-btn" data-copy-visual="${idx}">📋 Copiar prompt</button>
        ${s.video_motion_prompt ? `<button class="copy-btn red" data-copy-motion="${idx}">🎞 Copiar prompt de animación</button>` : ''}
        ${flowBtn}
      </div>
      ${(kws.length || ovBits.length) ? `<div class="kw-chips">${kws.map(k => `<span class="kw">${esc(k)}</span>`).join('')}${ovBits.map(o => `<span class="kw neutral">${esc(o)}</span>`).join('')}</div>` : ''}
      <div class="asset-zone ${canUpload ? '' : 'disabled'}">
        <div class="scene-block-label" style="margin-top:0">${frutiFlow ? 'Clip/imagen de Flow (máx 5 s) — súbelo aquí' : `Tu imagen o clip ${canUpload ? '(máx 5 s)' : ''}`}</div>
        ${media}
        ${canUpload ? `
        <div class="file-row mt8">
          <input type="file" id="asset-file-${idx}" accept="image/png,image/jpeg,image/webp,video/mp4,video/webm,video/quicktime" />
          <button class="mini-btn" data-upload-scene="${idx}">Subir</button>
          ${hasAsset ? `<button class="mini-btn danger" data-clear-scene="${idx}">Quitar</button>` : ''}
        </div>` : `<div class="hint">Estás en Modo Automático. Cambia a <b>Modo Asistido</b> en la pestaña Crear para subir tu imagen o clip aquí.</div>`}
      </div>
    </div>`;
  }).join('');

  // copiar
  $$('#scenesList [data-copy-voice]').forEach(b => b.addEventListener('click', () => copyText(scenes[Number(b.dataset.copyVoice)]?.texto_voz || '')));
  $$('#scenesList [data-copy-visual]').forEach(b => b.addEventListener('click', () => { const s = scenes[Number(b.dataset.copyVisual)] || {}; copyText(s.prompt_visual || s.image_prompt || ''); }));
  $$('#scenesList [data-copy-motion]').forEach(b => b.addEventListener('click', () => copyText(scenes[Number(b.dataset.copyMotion)]?.video_motion_prompt || '')));
  $$('#scenesList [data-send-flow]').forEach(b => b.addEventListener('click', () => sendSceneToFlow(Number(b.dataset.sendFlow))));

  // subir / quitar
  $$('#scenesList [data-upload-scene]').forEach(b => b.addEventListener('click', async () => {
    const idx = Number(b.dataset.uploadScene);
    const inp = $(`asset-file-${idx}`);
    if (!inp || !inp.files || !inp.files[0]) return alert('Elige una imagen o un clip primero.');
    const scene = scenes[idx];
    const fd = new FormData(); fd.append('file', inp.files[0]);
    b.disabled = true; b.textContent = 'Subiendo…';
    try {
      const r = await api(`/api/projects/${currentProject}/scenes/${scene.id}/upload`, { method: 'POST', body: fd });
      toast(r.kind === 'video' ? `Clip subido (${Number(r.asset_duration_sec).toFixed(1)} s)` : 'Imagen subida');
      await loadProjectIntoEscenas();
    } catch (e) { alert(e.message); b.disabled = false; b.textContent = 'Subir'; }
  }));
  $$('#scenesList [data-clear-scene]').forEach(b => b.addEventListener('click', async () => {
    const idx = Number(b.dataset.clearScene);
    const scene = scenes[idx];
    try {
      await api(`/api/projects/${currentProject}/scenes/${scene.id}/clear-asset`, { method: 'POST' });
      toast('Archivo quitado');
      await loadProjectIntoEscenas();
    } catch (e) { alert(e.message); }
  }));
}

function renderSceneRecommendation(meta, sceneCount) {
  const box = $('sceneRecBox');
  const txt = $('sceneRecText');
  const inp = $('sceneCountAdjust');
  if (!box || !txt || !inp) return;
  const rec = (meta && meta.recomendacion_escenas) || null;
  if (!rec) { box.classList.add('hidden'); return; }
  box.classList.remove('hidden');
  const min = rec.minimo || 1;
  const max = rec.maximo || 60;
  inp.min = String(min);
  inp.max = String(max);
  if (!sceneCountTouched) inp.value = String(rec.cantidad || sceneCount || '');
  const origen = rec.origen === 'ia' ? 'IA' : (rec.origen === 'ajuste_usuario' ? 'ajuste manual' : 'análisis automático');
  txt.innerHTML = `<b>${esc(String(rec.cantidad || sceneCount || '—'))} escenas</b> recomendadas (${esc(origen)}). Rango válido para esta duración: ${esc(String(min))}–${esc(String(max))} escenas (3–5 s c/u). ${esc(rec.motivo || '')}`;
}

async function renderFlowStatus() {
  const box = $('flowStatusBox');
  if (!box) return;
  const p = presetById(selectedPreset);
  if (!p || p.id !== 'fruti_novela') { box.classList.add('hidden'); box.innerHTML = ''; return; }
  try {
    const r = await api('/api/flow/status');
    FLOW = r || FLOW;
  } catch (e) { /* keep cached */ }
  box.classList.remove('hidden');
  const ready = !!(FLOW && FLOW.enabled && FLOW.ready);
  const cls = ready ? 'ok' : (FLOW && FLOW.enabled ? 'warn' : 'neutral');
  const title = ready ? 'Google Flow MCP listo' : (FLOW && FLOW.enabled ? 'Google Flow MCP activado (falta preparación)' : 'Google Flow MCP opcional (desactivado)');
  box.className = `flow-status ${cls}`;
  box.innerHTML = `<div><b>${esc(title)}</b></div><div class="muted small">${esc((FLOW && FLOW.message) || '')} ${!ready ? 'Puedes copiar el prompt y pegarlo en Flow manualmente.' : 'Puedes usar “Enviar a Flow” en cada escena.'}</div>`;
}

async function sendSceneToFlow(idx) {
  if (!currentProject || !currentProjectFull) return alert('Selecciona un proyecto.');
  const scene = ((currentProjectFull.script || {}).escenas || [])[idx];
  if (!scene) return;
  if (!(FLOW && FLOW.enabled && FLOW.ready)) {
    return alert('Google Flow MCP no está listo. Puedes copiar el prompt y usarlo manualmente en Flow. Para activar el botón: FLOW_MCP_ENABLED=true y conector instalado (ver SETUP_WINDOWS.md).');
  }
  if (!confirm(`Enviar el prompt de la escena ${scene.id} a Google Flow por MCP? (Esto usa tu conector/cuenta configurada)`)) return;
  try {
    const r = await api(`/api/projects/${currentProject}/scenes/${scene.id}/send-flow`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tipo: 'video' }),
    });
    toast('Prompt enviado a Flow ✅');
    console.log('flow send result', r);
  } catch (e) {
    alert('No se pudo enviar a Flow: ' + e.message + '\n\nPuedes copiar el prompt y pegarlo manualmente en Google Flow.');
  }
}

async function resplitScenes() {
  if (!currentProject) return alert('Selecciona un proyecto.');
  const n = Number(($('sceneCountAdjust')?.value || '').trim());
  if (!Number.isFinite(n) || n <= 0) return alert('Escribe una cantidad de escenas válida.');
  const btn = $('btnResplitScenes');
  if (btn) { btn.disabled = true; btn.textContent = 'Aplicando…'; }
  try {
    const r = await api('/api/director/resplit', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_id: currentProject, escenas_objetivo: n }),
    });
    sceneCountTouched = false;
    toast(`Guion redividido en ${(r.guion.escenas || []).length} escenas`);
    await loadProjectIntoEscenas();
  } catch (e) {
    alert(e.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Aplicar cantidad'; }
  }
}

$('btnResplitScenes')?.addEventListener('click', resplitScenes);
$('sceneCountAdjust')?.addEventListener('input', () => { sceneCountTouched = true; });
$('btnReloadEscenas').addEventListener('click', loadProjectIntoEscenas);

$('btnApplyJson').addEventListener('click', async () => {
  if (!currentProject) return alert('Selecciona un proyecto.');
  let guion;
  try { guion = JSON.parse($('guionEditor').value); } catch { return alert('El guion JSON no es válido.'); }
  try {
    const r = await api('/api/director/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project_id: currentProject, guion }) });
    toast('Guion guardado');
    await loadProjectIntoEscenas();
  } catch (e) { alert(e.message); }
});

async function saveVoiceAndRate() {
  if (!currentProject || !currentProjectFull) return;
  const voice = $('renderVoice').value;
  const rate = $('renderRate').value.trim() || '+0%';
  if (!/^[+-]?\d+%$/.test(rate)) { toast('Rate inválido, uso +0%'); $('renderRate').value = '+0%'; }
  const script = currentProjectFull.script && currentProjectFull.script.escenas ? JSON.parse(JSON.stringify(currentProjectFull.script)) : null;
  if (script) {
    script.meta = script.meta || {};
    if ($('renderRate').value.trim() !== (script.meta.rate || '')) script.meta.rate = $('renderRate').value.trim();
    await api('/api/director/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project_id: currentProject, guion: script }) });
  }
  await api(`/api/projects/${currentProject}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ voice }) });
}

async function startRender(mode) {
  if (!currentProject) return alert('Selecciona un proyecto en Escenas.');
  if (!currentProjectFull || !currentProjectFull.script || !(currentProjectFull.script.escenas || []).length) return alert('Este proyecto no tiene guion. Genera uno en Crear.');
  try {
    await saveVoiceAndRate();
    const fd = new FormData();
    fd.append('project_id', String(currentProject));
    fd.append('mode', mode);
    fd.append('voice', $('renderVoice').value);
    const r = await api('/api/render', { method: 'POST', body: fd });
    activeJobId = r.job_id;
    setStatus($('jobStatus'), `Proceso iniciado (${mode === 'final' ? 'final 1080x1920' : 'preview 540x960'})…`, 'neutral');
    toast(mode === 'preview' ? 'Preview iniciado' : 'Render final iniciado');
    $('advBox').open = true;
    pollJob(true);
  } catch (e) { alert(e.message); }
}
$('btnPreview').addEventListener('click', () => startRender('preview'));
$('btnFinal').addEventListener('click', () => startRender('final'));
$('btnCancelJob').addEventListener('click', async () => {
  try {
    const st = await api('/api/jobs/active');
    const job = st.job;
    if (!job) return alert('No hay proceso activo.');
    await api(`/api/jobs/${job.id}/cancel`, { method: 'POST' });
    toast('Cancelado');
    setStatus($('jobStatus'), 'Cancelado', 'err');
  } catch (e) { alert(e.message); }
});

async function pollJob(force = false) {
  try {
    const st = await api('/api/jobs/active');
    const job = st.job;
    const logs = $('logs');
    if (job) {
      activeJobId = job.id;
      const kind = job.status === 'done' ? 'ok' : (job.status === 'error' ? 'err' : 'neutral');
      const labels = { running: 'en curso', queued: 'en cola', done: 'terminado', error: 'error', cancelled: 'cancelado' };
      const niceKind = (job.kind || 'proceso').replace('render-', 'Render ');
      setStatus($('jobStatus'), `${niceKind} · ${labels[job.status] || job.status}`, kind);
      if (logs) { logs.textContent = (st.log || []).join('\n') || 'Trabajando…'; logs.scrollTop = logs.scrollHeight; }
      if (job.status === 'running' || job.status === 'queued') {
        clearTimeout(jobPollTimer);
        jobPollTimer = setTimeout(() => pollJob(), 2000);
      }
      if (job.status === 'done') {
        const qa = job.qa || {};
        const hint = $('renderHint');
        if (hint && qa.video) hint.textContent = `Listo: video ${qa.video.format_duration}s · voz ${qa.voice_duration}s · cola ${qa.tail_duration}s · QA ${qa.ok ? 'OK' : 'revisar'}`;
        if (force || job.kind?.startsWith('render')) {
          if (job._notified !== true) {
            job._notified = true;
            toast('Render terminado ✔');
            clearTimeout(jobPollTimer);
            const tab = document.querySelector('.panel.active')?.id;
            if (tab === 'tab-galeria') loadGallery();
            loadProjects();
            if (tab === 'tab-escenas') setTimeout(() => { const h = $('renderHint'); if (h && qa.video) h.textContent = `Último render listo: video ${qa.video.format_duration}s · voz ${qa.voice_duration}s · QA ${qa.ok ? 'OK' : 'revisar'}. Míralo en Galería.`; }, 0);
          }
        }
      }
      if (job.status === 'error') {
        const hint = $('renderHint'); if (hint) hint.textContent = 'Error: ' + (job.error || 'revisa los logs');
        clearTimeout(jobPollTimer);
      }
    } else if (!activeJobId) {
      setStatus($('jobStatus'), 'Sin proceso activo', 'neutral');
    } else {
      // el trabajo terminó y ya no está activo
      clearTimeout(jobPollTimer);
    }
  } catch (e) { /* noop */ }
}

/* ---------------- Espía ---------------- */
function setSpy(which) {
  $('spyTabYt').classList.toggle('active', which === 'yt');
  $('spyTabTt').classList.toggle('active', which === 'tt');
  $('spy-yt').classList.toggle('active', which === 'yt');
  $('spy-tt').classList.toggle('active', which === 'tt');
}
$('spyTabYt').addEventListener('click', () => setSpy('yt'));
$('spyTabTt').addEventListener('click', () => setSpy('tt'));

async function loadChannels() {
  const data = await api('/api/channels');
  channelsCache = data.channels || [];
  renderChannels();
}
function renderChannels() {
  const yt = channelsCache.filter(c => c.platform === 'youtube');
  const tt = channelsCache.filter(c => c.platform === 'tiktok');
  $('ytChannels').innerHTML = yt.map(c => channelItem(c)).join('') || '<div class="muted small">No has guardado canales todavía.</div>';
  $('ttChannels').innerHTML = tt.map(c => channelItem(c)).join('') || '<div class="muted small">No has guardado cuentas todavía.</div>';
  $$('.channel-item [data-delchan]').forEach(btn => btn.addEventListener('click', async () => {
    await api(`/api/channels/${btn.dataset.delchan}`, { method: 'DELETE' }); loadChannels();
  }));
  $$('.channel-item [data-useurl]').forEach(btn => btn.addEventListener('click', () => {
    const c = channelsCache.find(x => String(x.id) === btn.dataset.useurl);
    if (!c) return;
    if (c.platform === 'youtube') $('ytUrl').value = c.url; else $('ttUrl').value = c.url;
    toast('Link cargado');
  }));
}
function channelItem(c) {
  return `<div class="channel-item"><div><div class="channel-name">${esc(c.name)}</div><div class="channel-url">${esc(c.url)}</div></div>
  <div class="row tight"><button class="mini-btn" data-useurl="${c.id}">Usar</button><button class="mini-btn danger" data-delchan="${c.id}">X</button></div></div>`;
}
$('btnSaveYtChannel').addEventListener('click', () => saveChannel('youtube'));
$('btnSaveTtChannel').addEventListener('click', () => saveChannel('tiktok'));
async function saveChannel(platform) {
  const name = (platform === 'youtube' ? $('ytSaveName').value : $('ttSaveName').value).trim();
  const url = (platform === 'youtube' ? $('ytUrl').value : $('ttUrl').value).trim();
  if (!url) return alert('Pega primero el link del canal/cuenta.');
  await api('/api/channels', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ platform, name, url }) });
  if (platform === 'youtube') $('ytSaveName').value = ''; else $('ttSaveName').value = '';
  toast('Guardado'); loadChannels();
}
async function runAnalysis(platform) {
  const url = (platform === 'youtube' ? $('ytUrl').value : $('ttUrl').value).trim();
  const max = (platform === 'youtube' ? $('ytMax').value : $('ttMax').value) || '15';
  if (!url) return alert('Pega un link primero.');
  const fd = new FormData(); fd.append('url', url); fd.append('max_videos', max); fd.append('platform', platform);
  const btn = platform === 'youtube' ? $('btnAnalyzeYt') : $('btnAnalyzeTt');
  btn.disabled = true;
  try {
    await api('/api/analyze', { method: 'POST', body: fd });
    setStatus(platform === 'youtube' ? $('ytStatus') : $('ttStatus'), 'Analizando… espera un momento', 'neutral');
    pollAnalysis(platform);
  } catch (e) { alert(e.message); }
  finally { btn.disabled = false; }
}
$('btnAnalyzeYt').addEventListener('click', () => runAnalysis('youtube'));
$('btnAnalyzeTt').addEventListener('click', () => runAnalysis('tiktok'));

async function pollAnalysis(platform) {
  let tries = 0;
  const timer = setInterval(async () => {
    tries++;
    try {
      const st = await api('/api/jobs/active');
      const job = st.job;
      if (job && job.kind === 'analyze') {
        setStatus(platform === 'youtube' ? $('ytStatus') : $('ttStatus'), 'Analizando… (' + job.status + ')', 'neutral');
      } else {
        clearInterval(timer);
        await loadAnalyses(true, platform);
        setStatus(platform === 'youtube' ? $('ytStatus') : $('ttStatus'), 'Análisis listo', 'ok');
      }
    } catch {}
    if (tries > 120) clearInterval(timer);
  }, 2500);
}

async function loadAnalyses(showLatest = false, platformHint = null) {
  try {
    const data = await api('/api/analyses');
    analysesCache = data.analyses || [];
    $('analysesList').innerHTML = analysesCache.map(a => `
      <div class="analysis-item">
        <div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;flex-wrap:wrap">
          <div style="min-width:180px;flex:1">
            <div style="font-weight:700">${esc(a.nicho || 'Análisis')} <span class="tag" style="margin-left:6px">${a.platform === 'tiktok' ? 'TikTok' : 'YouTube'}</span></div>
            <div class="muted small">${esc(a.target || '')}</div>
            <div class="muted small">${esc(fmtDate(a.created_at))} · ${esc(a.videos_analyzed || 0)} videos${a.idea ? ' · ' + esc(a.idea) : ''}</div>
          </div>
          <div class="row tight">
            <button class="mini-btn" data-open-analysis="${a.id}">Ver</button>
            <button class="copy-btn" data-send-analysis="${a.id}">→ Enviar al creador</button>
          </div>
        </div>
      </div>`).join('') || '<div class="muted small">Aún no hay análisis.</div>';
    $$('#analysesList [data-open-analysis]').forEach(b => b.addEventListener('click', () => openAnalysis(Number(b.dataset.openAnalysis), platformHint)));
    $$('#analysesList [data-send-analysis]').forEach(b => b.addEventListener('click', () => sendAnalysisToCreator(Number(b.dataset.sendAnalysis))));
    if (showLatest && analysesCache[0]) openAnalysis(analysesCache[0].id, platformHint);
  } catch (e) { /* noop */ }
}

async function openAnalysis(id, platformHint = null) {
  const data = await api(`/api/analyses/${id}`);
  const rep = data.analysis.report;
  const s = rep.summary || {};
  const dur = s.duracion_optima || {};
  const text = `Nicho: ${s.nicho_principal || 'N/D'}
Videos: ${s.videos_analyzed || 0}
Duración recomendada: ${dur.recommended_target_sec || 'N/D'}s
Ritmo estimado: ${((s.ritmo_palabras_por_minuto_estimado || {}).wpm) || 'N/D'} WPM

Temas: ${(s.temas_que_mas_vistas_sacan || []).slice(0, 6).map(x => x.keyword).join(', ')}
Ganchos: ${(s.ganchos_detectados || []).slice(0, 4).map(x => x.pattern).join(' · ')}

Ideas:
${(rep.ideas_recomendadas_alto_potencial || []).map(i => `${i.rank}. ${i.idea}`).join('\n')}`;
  const target = (data.analysis.target || '').toLowerCase();
  const isTt = platformHint === 'tiktok' || target.includes('tiktok.com');
  $(isTt ? 'ttSummary' : 'ytSummary').textContent = text;
  setStatus(isTt ? $('ttStatus') : $('ytStatus'), 'Análisis cargado', 'ok');
  const wrap = $(isTt ? 'ttSendWrap' : 'ytSendWrap');
  if (wrap) wrap.innerHTML = `<button class="copy-btn" id="sendCurrentAnalysis">→ Enviar esta idea al creador</button>`;
  $('sendCurrentAnalysis')?.addEventListener('click', () => sendAnalysisToCreator(id));
  toast('Análisis cargado');
}

async function sendAnalysisToCreator(id) {
  try {
    const r = await api(`/api/analyses/${id}/to-creator`);
    pendingTema = r.tema || r.nicho || '';
    showTab('crear');
    if (pendingTema) { $('crearTema').value = pendingTema; pendingTema = null; }
    toast('Idea enviada a Crear ✨');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  } catch (e) { alert(e.message); }
}
$('btnReloadAnalyses').addEventListener('click', () => loadAnalyses(false));

/* ---------------- Biblioteca títulos/hashtags ---------------- */
async function loadLibrary() {
  try {
    const q = $('libSearch').value.trim();
    const data = await api('/api/library' + (q ? `?q=${encodeURIComponent(q)}` : ''));
    const items = data.items || [];
    $('libList').innerHTML = items.map(it => `
      <div class="lib-item">
        <div class="t">${esc(it.title)}</div>
        <div class="tags">${esc(it.hashtags || '')}</div>
        <div class="meta">${esc(it.niche || 'Sin nicho')} · ${esc(fmtDate(it.created_at))}</div>
        <div class="row tight">
          <button class="copy-btn" data-copy="${esc(it.title)}">Copiar título</button>
          <button class="copy-btn" data-copy="${esc(it.hashtags || '')}">Copiar hashtags</button>
          <button class="mini-btn danger" data-dellib="${it.id}">Borrar</button>
        </div>
      </div>`).join('') || '<div class="muted small">Tu banco está vacío. Guarda títulos y hashtags que te gusten.</div>';
    $$('#libList [data-copy]').forEach(b => b.addEventListener('click', () => copyText(b.dataset.copy)));
    $$('#libList [data-dellib]').forEach(b => b.addEventListener('click', async () => { await api(`/api/library/${b.dataset.dellib}`, { method: 'DELETE' }); loadLibrary(); }));
  } catch (e) { /* noop */ }
}
$('btnSaveLib').addEventListener('click', async () => {
  const title = $('libTitle').value.trim(); if (!title) return alert('Escribe un título.');
  await api('/api/library', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title, niche: $('libNiche').value.trim(), hashtags: $('libTags').value.trim() }) });
  $('libTitle').value = ''; $('libTags').value = ''; toast('Guardado en tu banco'); loadLibrary();
});
$('btnReloadLib').addEventListener('click', loadLibrary);
$('libSearch').addEventListener('input', () => { clearTimeout(window.__libT); window.__libT = setTimeout(loadLibrary, 300); });

/* ---------------- Galería ---------------- */
async function loadGallery() {
  if (!currentProject) {
    $('galleryVideo').innerHTML = '<div class="muted">Selecciona un proyecto.</div>';
    $('framesGrid').innerHTML = '';
    $('renderList').innerHTML = '';
    $('qaNote').textContent = '';
    return;
  }
  try {
    const data = await api(`/api/projects/${currentProject}/gallery`);
    const renders = data.renders || [];
    if (!renders.length) {
      $('galleryVideo').innerHTML = '<div class="muted">Todavía no hay videos. Ve a <b>Escenas</b> y toca <b>Preview rápido</b> o <b>Render final</b>.</div>';
      $('renderList').innerHTML = '';
    } else {
      const v = renders[0];
      $('galleryVideo').innerHTML = `
        <video controls playsinline preload="metadata" src="${v.url}"></video>
        <div class="row mt8" style="justify-content:space-between;align-items:center">
          <div class="muted small">${esc(v.name)} · ${esc(v.size_mb)} MB · ${esc(presetById(v.preset).nombre || v.preset || '')} · ${v.mode === 'final' ? 'Final 1080x1920' : 'Preview 540x960'}</div>
          <a class="btn primary" href="${v.download_url}">⬇ Descargar MP4</a>
        </div>`;
      const qa = v.qa || {};
      if (qa.video) {
        $('qaNote').innerHTML = `Duración video: <b>${qa.video.format_duration}s</b> · voz: <b>${qa.voice_duration}s</b> · cola: <b>${qa.tail_duration}s</b> · frames: ${qa.video.nb_frames || '—'} · QA: <b>${qa.ok ? 'OK ✔' : 'revisar'}</b>`;
      }
      $('renderList').innerHTML = renders.slice(0, 8).map(r => `
        <div class="render-item">
          <div><b>${esc(r.name)}</b><br><span class="muted">${r.mode === 'final' ? 'Final' : 'Preview'} · ${Number(r.video_duration || 0).toFixed(2)}s · ${esc(fmtDate(r.created_at))}</span></div>
          <div class="row tight"><a href="${r.url}" target="_blank">Ver</a><a href="${r.download_url}">Descargar</a></div>
        </div>`).join('');
    }
    const frames = data.frames || [];
    $('framesGrid').innerHTML = frames.map(f => `
      <div class="frame-item"><a href="${f.url}" target="_blank"><img src="${f.url}" loading="lazy" alt="${esc(f.name)}" /></a><div class="cap">${esc(f.name.replace('qa_0', '').replace('.png', ''))}</div></div>`).join('') || '<div class="muted small">Aún no hay fotogramas QA. Se crean después de cada render (inicio, medio, final).</div>';
    if (frames.length && !renders[0]?.qa?.video) {
      $('qaNote').textContent = `Se encontraron ${frames.length} fotogramas QA (inicio, medio, final).`;
    }
  } catch (e) {
    $('galleryVideo').innerHTML = '<div class="muted">No se pudo cargar la galería.</div>';
  }
}
$('btnRefreshGallery').addEventListener('click', loadGallery);

/* ---------------- arranque ---------------- */
(async function init() {
  try { await loadPresets(); } catch (e) {}
  try { await refreshProjectSelects(); } catch (e) {}
  await loadProjects().catch(() => {});
  loadChannels().catch(() => {});
  loadLibrary().catch(() => {});
  loadAnalyses().catch(() => {});
  let tab = 'proyectos';
  try { const saved = localStorage.getItem('vs_tab'); if (saved && $(`tab-${saved}`)) tab = saved; } catch {}
  if (tab === 'escenas' || tab === 'galeria' || tab === 'crear') {
    if (currentProject) { try { await loadProjectIntoState(currentProject); } catch {} }
  }
  showTab(tab);
  setInterval(() => { if (document.visibilityState === 'visible') pollJob(); }, 5000);
})();
