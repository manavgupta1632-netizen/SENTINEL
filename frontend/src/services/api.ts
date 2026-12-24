export async function api<T = any>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const form = data instanceof FormData;
  const r = await fetch("/api" + path, {
    method,
    headers: form ? {} : { "Content-Type": "application/json" },
    body: form ? data : JSON.stringify(data),
  });
  if (!r.ok) {
    const d = (await r.json().catch(() => ({}))).detail;
    throw Error(Array.isArray(d) ? d[0].msg : d || r.statusText);
  }
  return r.json();
}
export const stamp = (t: number) => {
  const tenths = Math.round(t * 10);
  return (
    String(Math.floor(tenths / 600)).padStart(2, "0") +
    ":" +
    ((tenths % 600) / 10).toFixed(1).padStart(4, "0")
  );
};
