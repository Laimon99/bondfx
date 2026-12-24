import { loadPyodide } from "./pyodide.mjs";

async function initialize() {
  const base = new URL(".", import.meta.url);
  const [py, archive] = await Promise.all([
    loadPyodide({ indexURL: base.href }),
    fetch(new URL("engine.zip", base)).then(response => {
      if (!response.ok) throw Error("Engine download failed");
      return response.arrayBuffer();
    }),
  ]);
  py.unpackArchive(archive, "zip");
  const execute = py.runPython("from browser_engine import execute\nexecute");
  return { py, execute };
}

const ready = initialize();
ready.then(() => self.postMessage({ type: "ready" }), () => self.postMessage({ type: "failed" }));

self.onmessage = async ({ data }) => {
  const { py, execute } = await ready;
  const paths = [];
  try {
    let payload = data.payload;
    if (data.type === "excel") {
      const { budget, rate } = payload;
      const files = payload.files ?? await Promise.all(
        ["Curve_swap.xlsx", "bond_storico.xlsx", "Bond_tURCO.xlsx"].map(async name => {
          const response = await fetch("/demo-data/" + name);
          if (!response.ok) throw Error("Example download failed");
          return new File([await response.blob()], name);
        })
      );
      if (!files.length || files.length > 3 || files.some(file => file.size > 5_000_000)) {
        throw Error("Invalid file count or size");
      }
      for (const [index, file] of files.entries()) {
        const path = "/tmp/book-" + index;
        py.FS.writeFile(path, new Uint8Array(await file.arrayBuffer()));
        paths.push(path);
      }
      payload = { names: files.map(file => file.name), budget, rate };
    }
    const result = JSON.parse(execute(data.type, JSON.stringify(payload)));
    self.postMessage({ type: "result", result });
  } catch {
    self.postMessage({ type: "error" });
  } finally {
    for (const path of paths) py.FS.unlink(path);
  }
};
