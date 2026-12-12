const timelines = new WeakMap();

export function highlightScore(container, seconds, bpm = 180) {
  const timeline = timelines.get(container.firstElementChild);
  if (!timeline) return;
  const beat = seconds === null ? -1 : seconds * bpm / 60;
  const { symbols, active } = timeline;
  if (active && beat >= active.start && beat < active.end) return;
  let low = 0;
  let high = symbols.length;
  while (low < high) {
    const mid = (low + high) >>> 1;
    if (symbols[mid].end <= beat) low = mid + 1;
    else high = mid;
  }
  const current = beat < 0 ? undefined : symbols[low];
  if (current === timeline.active) return;
  active?.element?.classList.toggle("playing-symbol", false);
  current?.element?.classList.toggle("playing-symbol", true);
  timeline.active = current;
}

/* VexFlow 5.0.0, locally bundled with Bravura and Academico. */
export function drawScore(container, score) {
  const frame = document.createElement("div");
  frame.className = "music-score";
  frame.setAttribute("aria-label", `Music notation in ${score.top}/${score.bottom}`);
  container.append(frame);
  return Promise.resolve(document.fonts?.ready).then(() => {
    if (container.firstElementChild !== frame) return;
    const vf = globalThis.VexFlow;
    const widths = score.measures.map((i, index) => Math.max(180, i.length * 65 + (index ? 35 : 130 + score.top.length * 20)));
    const renderer = new vf.Renderer(frame, vf.Renderer.Backends.SVG);
    const pitches = score.measures.flat().flatMap(notePitches).map((pitch) =>
      7 * (Math.floor(pitch / 12) - 1) + [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6][pitch % 12]);
    const bottomLine = score.clef === "bass" ? 18 : 30;
    const above = Math.max(0, Math.max(...pitches) - bottomLine - 8) * 5;
    const below = Math.max(0, bottomLine - Math.min(...pitches)) * 5;
    const width = widths.reduce((a, b) => a + b, 20);
    renderer.resize(width, 200 + above + below);
    const context = renderer.getContext();
    const timeline = [];
    timelines.set(frame, { symbols: timeline, active: null });
    let beat = 0;
    const ties = [];
    const previous = new Map();
    const bounds = [];
    let top = Infinity;
    let bottom = -Infinity;
    let x = 10;
    for (const [index, measure] of score.measures.entries()) {
      const stave = new vf.Stave(x, 40 + above, widths[index]);
      if (!index) stave.addClef(score.clef).addTimeSignature(`${score.top}/${score.bottom}`);
      stave.setContext(context).draw();
      top = Math.min(top, stave.getYForLine(0) - 20);
      bottom = Math.max(bottom, stave.getYForLine(4) + 20);
      const notes = measure.map((i) => {
        const names = score.pitch_names;
        const pitches = notePitches(i);
        const keys = pitches.map((pitch) => `${names[pitch % 12]}/${Math.floor(pitch / 12) - 1}`);
        const rest = keys.length === 0;
        if (rest) keys.push(score.clef === "bass" ? "d/3" : "b/4");
        const note = new vf.StaveNote({ clef: score.clef, keys, duration: i.glyph + "d".repeat(i.dots) + (rest ? "r" : "") });
        for (let dot = 0; dot < i.dots; dot++) vf.Dot.buildAndAttach([note], { all: true });
        if (i.tie) {
          const indexes = keys.map((_, index) => index);
          ties.push(new vf.StaveTie({ firstNote: previous.get(i.attack), lastNote: note, firstIndexes: indexes, lastIndexes: indexes }));
        }
        if (!rest) previous.set(i.attack, note);
        return note;
      });
      const tuplets = [];
      for (let first = 0; first < notes.length;) {
        const ratio = measure[first].ratio;
        let end = first + 1;
        while (end < notes.length && end - first < ratio[0] && measure[end].ratio[0] === ratio[0] && measure[end].ratio[1] === ratio[1]) end++;
        if (ratio[0] !== ratio[1]) tuplets.push(new vf.Tuplet(notes.slice(first, end), { numNotes: ratio[0], notesOccupied: ratio[1], bracketed: true, ratioed: true }));
        first = end;
      }
      const voice = new vf.Voice().setMode(vf.Voice.Mode.SOFT).addTickables(notes);
      vf.Accidental.applyAccidentals([voice], "C");
      new vf.Formatter().joinVoices([voice]).formatToStave([voice], stave);
      voice.draw(context, stave);
      bounds.push(...notes.map((i) => i.getBoundingBox()));
      for (const [index, note] of notes.entries()) {
        const [numerator, denominator = 1] = measure[index].duration.split("/").map(Number);
        const end = beat + numerator / denominator;
        timeline.push({ element: note.getSVGElement(), start: beat, end });
        beat = end;
      }
      for (const tuplet of tuplets) tuplet.setContext(context).draw();
      x += widths[index];
    }
    for (const tie of ties) tie.setContext(context).draw();
    const svg = frame.firstElementChild;
    top = Math.min(top, ...bounds.map((i) => i.getY())) - 4;
    bottom = Math.max(bottom, ...bounds.map((i) => i.getY() + i.getH())) + 4;
    svg.setAttribute("viewBox", `0 ${top} ${width} ${bottom - top}`);
    svg.setAttribute("width", width);
    svg.setAttribute("height", bottom - top);
  }).catch((error) => {
    if (container.firstElementChild !== frame) return;
    frame.textContent = `Notation unavailable: ${error.message}`;
    console.error(error);
  });
}

function notePitches(symbol) {
  return symbol.pitches ?? (symbol.pitch === null ? [] : [symbol.pitch]);
}
