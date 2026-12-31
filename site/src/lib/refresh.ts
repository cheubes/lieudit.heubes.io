const REFRESH_KEY = 'lieudit:refresh';
/** Same name in `src/sw/service-worker.ts`: the cache mode alone is also set by the developer tools. */
const REFRESH_HEADER = 'x-lieudit-refresh';
/** A new build that takes longer to install is used at the next page. */
const UPDATE_TIMEOUT_IN_MS = 5_000;

function takeRefreshMark(): boolean {
  try {
    const marked = sessionStorage.getItem(REFRESH_KEY) !== null;
    sessionStorage.removeItem(REFRESH_KEY);
    return marked;
  } catch {
    return false;
  }
}

/** Whether this page was loaded by the refresh button (ADR-0079). */
export const isRefreshed = takeRefreshMark();

/** Asks for the data from the network before the copies of the device, after a refresh. */
export const dataRequest: RequestInit = isRefreshed
  ? { cache: 'reload', headers: { [REFRESH_HEADER]: '1' } }
  : {};

/** Installs the new build of the service worker, when there is one. */
async function updateWorker(): Promise<void> {
  const registration = await navigator.serviceWorker.getRegistration();
  await registration?.update();
  const worker = registration?.installing;
  if (!worker) return;
  await new Promise<void>((resolve) => {
    worker.addEventListener('statechange', () => {
      if (worker.state === 'activated' || worker.state === 'redundant') resolve();
    });
  });
}

export async function refresh(): Promise<void> {
  if ('serviceWorker' in navigator) {
    await Promise.race([
      updateWorker().catch(() => undefined),
      new Promise((resolve) => setTimeout(resolve, UPDATE_TIMEOUT_IN_MS)),
    ]);
  }
  try {
    sessionStorage.setItem(REFRESH_KEY, '1');
  } catch {
    // Without storage, the page still reloads.
  }
  window.location.reload();
}
