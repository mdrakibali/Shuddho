// Bound one owned Vite/browser worker; never signal an unrelated process.
import { spawn } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { resolve } from "node:path";

export async function superviseViteSmoke(workerPath, args, { timeoutMs = 240000, graceMs = 30000 } = {}) {
  if (process.platform === "win32") throw new Error("This CI smoke requires a POSIX process group");
  return new Promise((accept, reject) => {
    const worker = spawn(process.execPath, [workerPath, ...args], {
      detached: true, stdio: ["ignore", "inherit", "inherit", "ipc"],
    });
    let completed = false, failureCode = 0, killTimer;
    const signalOwnedGroup = signal => {
      if (!worker.pid) return;
      try { process.kill(-worker.pid, signal); }
      catch (error) {
        if (error.code !== "ESRCH") { failureCode ||= 1; console.error(`Owned worker signal failed: ${error.code}`); }
      }
    };
    const stop = (reason, code) => {
      if (failureCode) return;
      failureCode = code;
      console.error(`Vite smoke stopped: ${reason}`);
      // SIGINT avoids Vite's own SIGTERM process-exit callback.
      signalOwnedGroup("SIGINT");
      killTimer = setTimeout(() => signalOwnedGroup("SIGKILL"), graceMs);
    };
    const deadline = setTimeout(() => stop(`worker deadline ${timeoutMs} ms`, 124), timeoutMs);
    const onInterrupt = () => stop("SIGINT", 130);
    const onTerminate = () => stop("SIGTERM", 143);
    process.once("SIGINT", onInterrupt);
    process.once("SIGTERM", onTerminate);
    const finish = () => {
      clearTimeout(deadline); clearTimeout(killTimer);
      process.removeListener("SIGINT", onInterrupt);
      process.removeListener("SIGTERM", onTerminate);
      // Reap any remaining descendants in this exact owned group after exit.
      signalOwnedGroup("SIGKILL");
    };
    worker.on("message", message => {
      if (message?.type === "vite-smoke-complete" && message.status === "passed" && message.cases === 6) completed = true;
    });
    worker.once("error", error => { finish(); reject(error); });
    worker.once("exit", (code, signal) => {
      finish();
      if (!failureCode && code === 0 && !signal && !completed) console.error("Vite smoke exited without all six cases and completed cleanup");
      accept(failureCode || (code === 0 && !signal && completed ? 0 : code || 1));
    });
  });
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  try {
    process.exitCode = await superviseViteSmoke(fileURLToPath(new URL("./vite-app-smoke-worker.mjs", import.meta.url)), process.argv.slice(2));
  } catch (error) {
    console.error(error.stack ?? String(error));
    process.exitCode = 1;
  }
}
