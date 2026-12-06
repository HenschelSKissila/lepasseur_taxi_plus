/* Fonction planifiée Netlify (offre gratuite) : second filet contre la mise en pause
 * du projet Supabase après 7 jours sans activité. Complète la tâche GitHub Actions
 * .github/workflows/supabase-keep-alive.yml : si l'une s'arrête, l'autre continue.
 * Elle ne s'exécute que sur le site publié (pas en aperçu de déploiement). */

const URL_DEFAUT = "https://zsnmuyltwdbrbrjlavvz.supabase.co";
const CLE_DEFAUT = "sb_publishable_Y3Q6x40GQKrxVaaAdWgbaA_4OE98RBY";

export default async () => {
  const env = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env ?? {};
  const url = (env.SUPABASE_URL || env.VITE_SUPABASE_URL || URL_DEFAUT).replace(/\/(rest|auth)\/v1\/?$/, "").replace(/\/+$/, "");
  const cle = env.SUPABASE_ANON_KEY || env.VITE_SUPABASE_ANON_KEY || CLE_DEFAUT;
  const entetes = { apikey: cle, Authorization: `Bearer ${cle}`, "Content-Type": "application/json" };

  const appel = async (chemin: string, init: RequestInit = {}) => {
    try {
      const r = await fetch(url + chemin, { ...init, headers: entetes, signal: AbortSignal.timeout(20000) });
      return { ok: r.ok, statut: r.status, texte: (await r.text()).slice(0, 200) };
    } catch (e) {
      return { ok: false, statut: 0, texte: String(e) };
    }
  };

  let r = await appel("/rest/v1/rpc/keep_alive", { method: "POST", body: JSON.stringify({ p_source: "netlify" }) });
  if (!r.ok) r = await appel("/rest/v1/taxis?select=id&limit=1");   // repli si la migration keep_alive n'est pas installée
  console.log(`[keep-alive] Supabase → ${r.statut} ${r.texte}`);
  return new Response(JSON.stringify(r), { status: r.ok ? 200 : 502, headers: { "Content-Type": "application/json" } });
};

export const config = { schedule: "@daily" };
