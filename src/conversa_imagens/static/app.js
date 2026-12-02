const byId = (id) => document.getElementById(id);

const supportsFolderPicker = typeof window.showDirectoryPicker === "function";

const state = {
  formats: new Map(),
  formatsReady: false,
  files: new Map(),
  nextId: 1,
  dirHandle: null,
  running: false,
};

const elements = {
  dropZone: byId("drop-zone"),
  pickFiles: byId("pick-files"),
  fileInput: byId("file-input"),
  fileList: byId("file-list"),
  clearFiles: byId("clear-files"),
  folderButton: byId("folder-button"),
  folderName: byId("folder-name"),
  folderWarning: byId("folder-warning"),
  format: byId("format"),
  quality: byId("quality"),
  qualityValue: byId("quality-value"),
  qualityHint: byId("quality-hint"),
  percentField: byId("percent-field"),
  scalePercent: byId("scale-percent"),
  dimensionFields: byId("dimension-fields"),
  width: byId("width"),
  height: byId("height"),
  keepAspect: byId("keep-aspect"),
  rotate: byId("rotate"),
  flipHorizontal: byId("flip-horizontal"),
  flipVertical: byId("flip-vertical"),
  grayscale: byId("grayscale"),
  stripMetadata: byId("strip-metadata"),
  sharpness: byId("sharpness"),
  sharpnessValue: byId("sharpness-value"),
  brightness: byId("brightness"),
  brightnessValue: byId("brightness-value"),
  contrast: byId("contrast"),
  contrastValue: byId("contrast-value"),
  saturation: byId("saturation"),
  saturationValue: byId("saturation-value"),
  resetAdjustments: byId("reset-adjustments"),
  convert: byId("convert"),
  progress: byId("progress"),
  summary: byId("summary"),
};

const lockable = [...document.querySelectorAll("[data-lockable]")];
const resizeRadios = [...document.querySelectorAll('input[name="resize_mode"]')];

const STATUS_LABELS = {
  pending: "Pendente",
  converting: "Convertendo…",
};

const ADJUSTMENT_BOUNDS = {
  sharpness: { label: "A nitidez", min: 0, max: 100 },
  brightness: { label: "O brilho", min: -100, max: 100 },
  contrast: { label: "O contraste", min: -100, max: 100 },
  saturation: { label: "A saturação", min: -100, max: 100 },
};

function element(tag, properties = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(properties)) {
    if (key === "text") {
      node.textContent = value;
    } else if (key === "className") {
      node.className = value;
    } else if (typeof value === "boolean") {
      node[key] = value;
    } else {
      node.setAttribute(key, value);
    }
  }
  node.append(...children);
  return node;
}

function errorMessage(error) {
  return error instanceof Error ? error.message : "Erro desconhecido.";
}

function setSummary(message, kind = "info") {
  elements.summary.textContent = message;
  elements.summary.dataset.kind = kind;
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} ${units[unit]}`;
}

function currentFormat() {
  return state.formats.get(elements.format.value);
}

function readResizeMode() {
  return resizeRadios.find((radio) => radio.checked)?.value ?? "none";
}

function canConvert() {
  return state.formatsReady && state.dirHandle !== null && state.files.size > 0 && !state.running;
}

function refreshControls() {
  for (const control of lockable) {
    control.disabled = state.running;
  }

  const supportsQuality = Boolean(currentFormat()?.supports_quality);
  elements.quality.disabled = state.running || !supportsQuality;
  elements.qualityHint.hidden = supportsQuality;
  elements.saturation.disabled = state.running || elements.grayscale.checked;

  const mode = readResizeMode();
  elements.percentField.hidden = mode !== "percent";
  elements.dimensionFields.hidden = mode !== "dimensions";

  elements.folderWarning.hidden = supportsFolderPicker;
  elements.folderButton.disabled = state.running || !supportsFolderPicker;
  elements.clearFiles.disabled = state.running || state.files.size === 0;
  elements.convert.disabled = !canConvert();
}

function readOptions() {
  const format = currentFormat();
  return {
    format: elements.format.value,
    supportsQuality: Boolean(format?.supports_quality),
    quality: Number(elements.quality.value),
    resizeMode: readResizeMode(),
    scalePercent: elements.scalePercent.value.trim(),
    width: elements.width.value.trim(),
    height: elements.height.value.trim(),
    keepAspect: elements.keepAspect.checked,
    rotate: elements.rotate.value,
    flipHorizontal: elements.flipHorizontal.checked,
    flipVertical: elements.flipVertical.checked,
    grayscale: elements.grayscale.checked,
    stripMetadata: elements.stripMetadata.checked,
    sharpness: Number(elements.sharpness.value),
    brightness: Number(elements.brightness.value),
    contrast: Number(elements.contrast.value),
    saturation: Number(elements.saturation.value),
  };
}

function updateAdjustmentOutput(name) {
  const number = Number(elements[name].value);
  elements[`${name}Value`].textContent = number > 0 ? `+${number}` : String(number);
}

function setAdjustment(name, value) {
  elements[name].value = String(value);
  updateAdjustmentOutput(name);
}

function resetAdjustments() {
  for (const name of Object.keys(ADJUSTMENT_BOUNDS)) {
    setAdjustment(name, 0);
  }
}

function isIntegerInRange(value, min, max) {
  if (!/^-?\d+$/.test(value)) return false;
  const number = Number(value);
  return number >= min && number <= max;
}

function validateOptions(options) {
  if (options.supportsQuality && !isIntegerInRange(String(options.quality), 1, 100)) {
    return "A qualidade deve ser um número inteiro entre 1 e 100.";
  }
  if (options.resizeMode === "percent" && !isIntegerInRange(options.scalePercent, 1, 1000)) {
    return "O percentual deve ser um número inteiro entre 1 e 1000.";
  }
  if (options.resizeMode === "dimensions") {
    if (!options.width && !options.height) {
      return "Informe a largura, a altura ou ambas.";
    }
    if (options.width && !isIntegerInRange(options.width, 1, Infinity)) {
      return "A largura deve ser um número inteiro positivo.";
    }
    if (options.height && !isIntegerInRange(options.height, 1, Infinity)) {
      return "A altura deve ser um número inteiro positivo.";
    }
  }
  for (const [name, { label, min, max }] of Object.entries(ADJUSTMENT_BOUNDS)) {
    if (!isIntegerInRange(String(options[name]), min, max)) {
      return `${label} deve ser um número inteiro entre ${min} e ${max}.`;
    }
  }
  return null;
}

async function extractError(response) {
  try {
    const data = await response.json();
    const detail = data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item?.msg ?? "Valor inválido.").join("; ");
    }
  } catch {
    return `Erro HTTP ${response.status}.`;
  }
  return `Erro HTTP ${response.status}.`;
}

async function loadFormats() {
  try {
    const response = await fetch("/api/formats");
    if (!response.ok) throw new Error(await extractError(response));
    const { formats } = await response.json();
    for (const format of formats) {
      state.formats.set(format.id, format);
      elements.format.append(new Option(format.label, format.id));
    }
    state.formatsReady = true;
  } catch (error) {
    setSummary(`Não foi possível carregar os formatos: ${errorMessage(error)}`, "error");
  }
  refreshControls();
}

async function ensurePermission(handle) {
  const options = { mode: "readwrite" };
  if ((await handle.queryPermission(options)) === "granted") return true;
  return (await handle.requestPermission(options)) === "granted";
}

async function pickFolder() {
  let handle;
  try {
    handle = await window.showDirectoryPicker({ mode: "readwrite" });
  } catch (error) {
    if (error.name !== "AbortError") {
      setSummary(`Não foi possível escolher a pasta: ${errorMessage(error)}`, "error");
    }
    return;
  }

  if (!(await ensurePermission(handle))) {
    setSummary("Permissão de escrita negada para a pasta escolhida.", "error");
    return;
  }

  state.dirHandle = handle;
  elements.folderName.textContent = `Pasta selecionada: ${handle.name}`;
  refreshControls();
}

async function loadDimensions(entry) {
  try {
    const bitmap = await createImageBitmap(entry.file);
    entry.width = bitmap.width;
    entry.height = bitmap.height;
    bitmap.close();
  } catch {
    entry.width = null;
    entry.height = null;
  }
  if (state.files.has(entry.id)) renderFiles();
}

function addFiles(fileList) {
  const selected = [...fileList];
  const images = selected.filter((file) => file.type.startsWith("image/"));
  const ignored = selected.length - images.length;

  for (const file of images) {
    const id = state.nextId;
    state.nextId += 1;
    const entry = {
      id,
      file,
      status: "pending",
      message: "",
      thumbUrl: URL.createObjectURL(file),
      width: null,
      height: null,
      outputName: "",
      outputWidth: null,
      outputHeight: null,
      outputSize: null,
    };
    state.files.set(id, entry);
    loadDimensions(entry);
  }

  renderFiles();
  refreshControls();
  if (ignored > 0) {
    setSummary(`${ignored} arquivo(s) ignorado(s) por não serem imagens.`, "info");
  }
}

function removeFile(id) {
  const entry = state.files.get(id);
  if (!entry) return;
  URL.revokeObjectURL(entry.thumbUrl);
  state.files.delete(id);
  renderFiles();
  refreshControls();
}

function clearAll() {
  for (const entry of state.files.values()) {
    URL.revokeObjectURL(entry.thumbUrl);
  }
  state.files.clear();
  setSummary("");
  renderFiles();
  refreshControls();
}

function describeOriginal(entry) {
  const dimensions = entry.width && entry.height
    ? `${entry.width} × ${entry.height} px`
    : "dimensões indisponíveis";
  return `${formatBytes(entry.file.size)} · ${dimensions}`;
}

function describeStatus(entry) {
  if (entry.status === "done") {
    return `Concluído: ${entry.outputName} · ${entry.outputWidth} × ${entry.outputHeight} px · ${formatBytes(entry.outputSize)}`;
  }
  if (entry.status === "error") {
    return `Erro: ${entry.message}`;
  }
  return STATUS_LABELS[entry.status];
}

function renderFileItem(entry) {
  const remove = element("button", {
    type: "button",
    className: "btn",
    text: "Remover",
    "aria-label": `Remover ${entry.file.name}`,
    disabled: state.running,
  });
  remove.addEventListener("click", () => removeFile(entry.id));

  return element("li", { className: "file-item" }, [
    element("img", { className: "thumb", src: entry.thumbUrl, alt: "" }),
    element("div", { className: "file-info" }, [
      element("p", { className: "file-name", text: entry.file.name }),
      element("p", { className: "file-meta", text: describeOriginal(entry) }),
      element("p", { className: `file-status status-${entry.status}`, text: describeStatus(entry) }),
    ]),
    remove,
  ]);
}

function renderFiles() {
  if (state.files.size === 0) {
    elements.fileList.replaceChildren(
      element("li", { className: "file-empty", text: "Nenhuma imagem selecionada." }),
    );
    return;
  }
  elements.fileList.replaceChildren(...[...state.files.values()].map(renderFileItem));
}

function buildForm(file, options) {
  const form = new FormData();
  form.append("file", file, file.name);
  form.append("format", options.format);
  form.append("quality", String(options.quality));
  form.append("resize_mode", options.resizeMode);
  if (options.resizeMode === "percent") {
    form.append("scale_percent", options.scalePercent);
  }
  if (options.resizeMode === "dimensions") {
    if (options.width) form.append("width", options.width);
    if (options.height) form.append("height", options.height);
    form.append("keep_aspect", String(options.keepAspect));
  }
  form.append("rotate", options.rotate);
  form.append("flip_horizontal", String(options.flipHorizontal));
  form.append("flip_vertical", String(options.flipVertical));
  form.append("grayscale", String(options.grayscale));
  form.append("strip_metadata", String(options.stripMetadata));
  form.append("sharpness", String(options.sharpness));
  form.append("brightness", String(options.brightness));
  form.append("contrast", String(options.contrast));
  form.append("saturation", String(options.saturation));
  return form;
}

function decodeHeader(value) {
  if (!value) return "";
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function baseName(fileName) {
  return fileName.replace(/\.[^.]+$/, "");
}

async function convertFile(file, options) {
  let response;
  try {
    response = await fetch("/api/convert", { method: "POST", body: buildForm(file, options) });
  } catch {
    throw new Error("Falha de comunicação com o servidor.");
  }
  if (!response.ok) throw new Error(await extractError(response));

  const blob = await response.blob();
  const name = decodeHeader(response.headers.get("X-Output-Filename")) || `${baseName(file.name)}.${options.format}`;
  return {
    blob,
    name,
    width: Number(response.headers.get("X-Output-Width")),
    height: Number(response.headers.get("X-Output-Height")),
  };
}

function splitName(fileName) {
  const index = fileName.lastIndexOf(".");
  if (index <= 0) return { base: fileName, extension: "" };
  return { base: fileName.slice(0, index), extension: fileName.slice(index + 1) };
}

function numberedName(base, extension, counter) {
  const suffix = counter ? ` (${counter})` : "";
  return extension ? `${base}${suffix}.${extension}` : `${base}${suffix}`;
}

async function entryExists(dirHandle, name) {
  try {
    await dirHandle.getFileHandle(name);
    return true;
  } catch (error) {
    if (error.name === "NotFoundError") return false;
    if (error.name === "TypeMismatchError") return true;
    throw error;
  }
}

async function reserveFileName(dirHandle, fileName, usedNames) {
  const { base, extension } = splitName(fileName);
  let counter = 0;
  let candidate = numberedName(base, extension, counter);
  while (usedNames.has(candidate.toLowerCase()) || (await entryExists(dirHandle, candidate))) {
    counter += 1;
    candidate = numberedName(base, extension, counter);
  }
  usedNames.add(candidate.toLowerCase());
  return candidate;
}

async function writeFile(dirHandle, name, blob) {
  const handle = await dirHandle.getFileHandle(name, { create: true });
  const writable = await handle.createWritable();
  try {
    await writable.write(blob);
    await writable.close();
  } catch (error) {
    await writable.abort().catch(() => {});
    throw error;
  }
}

async function convertAll() {
  const options = readOptions();
  const problem = validateOptions(options);
  if (problem) {
    setSummary(problem, "error");
    return;
  }
  if (!(await ensurePermission(state.dirHandle))) {
    setSummary("Permissão de escrita negada para a pasta de destino.", "error");
    return;
  }

  const entries = [...state.files.values()];
  const total = entries.length;
  const usedNames = new Set();
  let succeeded = 0;
  let failed = 0;

  state.running = true;
  elements.progress.max = total;
  elements.progress.value = 0;
  refreshControls();
  setSummary(`0 de ${total} convertidas, 0 erros`);

  try {
    for (const [index, entry] of entries.entries()) {
      entry.status = "converting";
      entry.message = "";
      renderFiles();

      try {
        const result = await convertFile(entry.file, options);
        const name = await reserveFileName(state.dirHandle, result.name, usedNames);
        await writeFile(state.dirHandle, name, result.blob);
        Object.assign(entry, {
          status: "done",
          outputName: name,
          outputWidth: result.width,
          outputHeight: result.height,
          outputSize: result.blob.size,
        });
        succeeded += 1;
      } catch (error) {
        Object.assign(entry, { status: "error", message: errorMessage(error) });
        failed += 1;
      }

      elements.progress.value = index + 1;
      renderFiles();
      setSummary(`${succeeded} de ${total} convertidas, ${failed} erros`);
    }
  } finally {
    state.running = false;
    refreshControls();
  }

  setSummary(
    `${succeeded} de ${total} convertidas, ${failed} erros`,
    failed > 0 ? "warning" : "success",
  );
}

function bindEvents() {
  elements.pickFiles.addEventListener("click", () => elements.fileInput.click());

  elements.fileInput.addEventListener("change", () => {
    addFiles(elements.fileInput.files);
    elements.fileInput.value = "";
  });

  elements.dropZone.addEventListener("dragover", (event) => {
    event.preventDefault();
    if (!state.running) elements.dropZone.classList.add("is-dragover");
  });

  elements.dropZone.addEventListener("dragleave", () => {
    elements.dropZone.classList.remove("is-dragover");
  });

  elements.dropZone.addEventListener("drop", (event) => {
    event.preventDefault();
    elements.dropZone.classList.remove("is-dragover");
    if (!state.running) addFiles(event.dataTransfer.files);
  });

  elements.clearFiles.addEventListener("click", clearAll);
  elements.folderButton.addEventListener("click", pickFolder);
  elements.format.addEventListener("change", refreshControls);
  elements.quality.addEventListener("input", () => {
    elements.qualityValue.textContent = elements.quality.value;
  });
  for (const radio of resizeRadios) {
    radio.addEventListener("change", refreshControls);
  }
  for (const name of Object.keys(ADJUSTMENT_BOUNDS)) {
    elements[name].addEventListener("input", () => updateAdjustmentOutput(name));
  }
  elements.resetAdjustments.addEventListener("click", resetAdjustments);
  elements.grayscale.addEventListener("change", () => {
    if (elements.grayscale.checked) setAdjustment("saturation", 0);
    refreshControls();
  });
  elements.convert.addEventListener("click", convertAll);
}

function init() {
  bindEvents();
  renderFiles();
  refreshControls();
  loadFormats();
}

init();
