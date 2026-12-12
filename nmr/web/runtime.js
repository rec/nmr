/* All views share one Python worker and vocabulary configuration. */
const worker = new Worker("worker.js");
const pending = new Map();
let serial = 0;
let failure = null;

export function request(action, payload) {
  if (failure) return Promise.reject(failure);
  if (pending.size >= 32) return Promise.reject(new Error("Worker busy. Try again."));
  return new Promise((resolve, reject) => {
    const id = ++serial;
    const timer = setTimeout(() => fail(new Error("Worker timed out. Reload to retry.")), 120000);
    pending.set(id, { resolve, reject, timer });
    try {
      worker.postMessage({ id, action, payload });
    } catch (error) {
      clearTimeout(timer);
      pending.delete(id);
      reject(error);
    }
  });
}
worker.onmessage = ({ data }) => {
  const task = pending.get(data.id);
  if (!task) return;
  pending.delete(data.id);
  clearTimeout(task.timer);
  if (data.error) task.reject(new Error(data.error));
  else task.resolve(data.result);
};
worker.onerror = (event) => fail(event.error || new Error(event.message));
worker.onmessageerror = () => fail(new Error("Unreadable worker reply. Reload to retry."));
function fail(error) {
  failure = error;
  worker.terminate();
  console.error(error);
  for (const task of pending.values()) {
    clearTimeout(task.timer);
    task.reject(error);
  }
  pending.clear();
}
export const configured = request("configure", {});
