import { useEffect, useRef, useState } from "react";

const version = process.env.NEXT_PUBLIC_BROWSER_ENGINE;
export const inBrowser = Boolean(version);

type Job =
  | { type: "value"; payload: Record<string, unknown> | null }
  | { type: "excel"; payload: { files: File[] | null; budget: number; rate: number } };
type Reply = { status: number; json: Record<string, unknown> };

export function useBrowserEngine() {
  const [phase, setPhase] = useState<"idle" | "loading" | "ready" | "failed">("idle");
  const runtime = useRef<Worker | null>(null);
  const pending = useRef<((error: Error) => void) | null>(null);

  function cancel() {
    pending.current?.(new DOMException("Cancelled", "AbortError"));
  }

  useEffect(() => () => {
    pending.current?.(new DOMException("Cancelled", "AbortError"));
    runtime.current?.terminate();
  }, []);

  function run(job: Job): Promise<Reply> {
    return new Promise((resolve, reject) => {
      if (pending.current) return reject(new Error("A calculation is already running."));
      const timer = window.setTimeout(() => fail(new Error("Engine timed out. Please try again.")), 90000);

      function fail(error: Error) {
        clearTimeout(timer);
        runtime.current?.terminate();
        runtime.current = null;
        pending.current = null;
        setPhase(error.name === "AbortError" ? "idle" : "failed");
        reject(error);
      }

      pending.current = fail;
      const startupError = () => fail(new Error("Could not load the local engine. Check your connection and retry."));
      try {
        const cold = !runtime.current;
        if (cold) setPhase("loading");
        const worker = runtime.current ??= new Worker("/engine/" + version + "/worker.mjs", { type: "module" });
        worker.onerror = startupError;
        worker.onmessageerror = startupError;
        worker.onmessage = ({ data }) => {
          if (data.type === "ready") {
            setPhase("ready");
            try { worker.postMessage(job); } catch { startupError(); }
          } else if (data.type === "result") {
            clearTimeout(timer);
            pending.current = null;
            // Do not retain File objects in the event closure between jobs.
            worker.onmessage = null;
            worker.onerror = null;
            worker.onmessageerror = null;
            resolve(data.result);
          } else if (data.type === "error") {
            fail(new Error("Processing failed. Check your inputs and try again."));
          } else {
            startupError();
          }
        };
        if (!cold) worker.postMessage(job);
      } catch {
        startupError();
      }
    });
  }

  return { phase, run, cancel };
}
