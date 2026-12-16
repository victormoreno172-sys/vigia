package com.bictor.vigia;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.net.Uri;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * Servicio que vigila BTC, ETH y SOL con la app cerrada o el móvil bloqueado.
 * Precio de los perpetuos de Kraken cada 20 s; velas y estrategias cada 5 min.
 */
public class VigiaService extends Service {
    static final String CH_RUN = "vigilancia", CH_SIG = "senales_v1";
    static final int ID_RUN = 1;
    static volatile boolean running = false;
    static volatile String lastLine = "";
    static volatile long lastTick = 0;
    static final Map<String, Double> prices = new HashMap<>();

    private ScheduledExecutorService ex;
    private PowerManager.WakeLock wl;
    private final Map<String, Engine.Series> series = new HashMap<>();
    private final Map<String, double[][]> kser = new HashMap<>();
    static final Map<String, Integer> kdirNow = new HashMap<>();
    private long lastK = 0;
    private long lastCandles = 0;
    private double fx = 1.07;
    private static final Locale ES = new Locale("es", "ES");

    public static void start(Context c) {
        Intent i = new Intent(c, VigiaService.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }
    public static void stop(Context c) { c.stopService(new Intent(c, VigiaService.class)); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public void onCreate() {
        super.onCreate();
        channels(this);
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        Notification n = ongoing("Arrancando…");
        if (Build.VERSION.SDK_INT >= 34) startForeground(ID_RUN, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        else startForeground(ID_RUN, n);
        Store.putBool(this, "running", true);
        if (!running) {
            running = true;
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "vigia:watch");
            wl.acquire();
            ex = Executors.newSingleThreadScheduledExecutor();
            ex.scheduleWithFixedDelay(this::tick, 0, 20, TimeUnit.SECONDS);
        }
        return START_STICKY;
    }

    @Override public void onDestroy() {
        running = false;
        if (ex != null) ex.shutdownNow();
        if (wl != null && wl.isHeld()) wl.release();
        super.onDestroy();
    }

    // ---------- ciclo ----------
    private void tick() {
        try {
            long now = System.currentTimeMillis();
            if (now - lastCandles > 5 * 60_000 || series.size() < Engine.COINS.length) {
                fx = Engine.eurUsd();
                for (String c : Engine.COINS) {
                    try {
                        double[] c15 = Engine.closes(Engine.spotPair(c), 15);
                        double[] c240 = Engine.closes(Engine.spotPair(c), 240);
                        Engine.Series ns = Engine.build(c15, c240);
                        Thread.sleep(300);
                        ns.k60 = Engine.ohlc(Engine.spotPair(c), 60);
                        Thread.sleep(300);
                        ns.k240 = Engine.ohlc(Engine.spotPair(c), 240);
                        series.put(c, ns);
                        Thread.sleep(400);
                    } catch (Exception ignored) { }
                }
                if (series.size() == Engine.COINS.length) lastCandles = now;
            }
            double[] p = Engine.perpPrices();
            StringBuilder line = new StringBuilder();
            for (int k = 0; k < Engine.COINS.length; k++) {
                String c = Engine.COINS[k];
                if (p[k] > 0) prices.put(c, p[k]);
                Double pc = prices.get(c);
                if (pc == null) continue;
                if (line.length() > 0) line.append(" · ");
                line.append(c).append(' ').append(money(pc));
                Engine.Series s = series.get(c);
                if (s != null) check(c, s, pc, now);
            }
            // ---- K · Ichimoku 4 h en 13 monedas
            if (Store.bool(this, "onK", true)) {
                try {
                    if (now - lastK > 5 * 60_000 || kser.size() < Engine.KCOINS.length) {
                        for (String c : Engine.KCOINS) { try { double[][] k = Engine.kCandles(c); kser.put(c, k); kdirNow.put(c, Engine.kDir(k)); Thread.sleep(250); } catch (Exception ignored) { } }
                        lastK = now;
                    }
                    Map<String, Double> all = Engine.perpAll(Engine.KCOINS);
                    for (Map.Entry<String, Double> e : all.entrySet()) if (e.getValue() > 0) prices.put(e.getKey(), e.getValue());
                    for (String c : Engine.KCOINS) { Double pc = prices.get(c); double[][] k = kser.get(c); if (pc != null && k != null) checkK(c, k, pc, now); }
                } catch (Exception ignored) { }
            }
            track(now);
            lastTick = now;
            lastLine = line.toString();
            nm().notify(ID_RUN, ongoing("Vigilando: " + lastLine));
        } catch (Exception e) {
            nm().notify(ID_RUN, ongoing("Sin conexión con Kraken, reintentando… " + lastLine));
        }
    }

    private void check(String c, Engine.Series s, double p, long now) throws Exception {
        JSONObject act = Store.act(this);
        JSONObject ex = act.optJSONObject(c);
        // caducidad de una señal pendiente
        if (ex != null && ex.optString("st").equals("pending")) {
            String why = null;
            boolean L = ex.optString("dir").equals("long");
            double ep = ex.optDouble("p"), st = ex.optDouble("stop");
            if (now > ex.optLong("exp")) why = "Ha pasado su tiempo de validez.";
            else if (Math.abs(p / ep - 1) > 0.005) why = "El precio se ha ido más de un 0,5 % de la entrada (ahora " + money(p) + ").";
            else if (L ? p <= st : p >= st) why = "El precio ya ha llegado al stop.";
            if (why != null) { ex.put("st", "expired"); ex.put("why", why); act.put(c, ex); Store.saveAct(this, act); }
        }
        // C y D (probadas con un año de datos) van primero; A y B solo si las activas
        Engine.Signal sg = null; Engine.Fixed fz = null;
        // Cartera del estudio de 4 años primero (G, H, I, J); C y D solo si las enciendes
        Engine.Series bs = series.get("BTC");
        for (String id : new String[]{"G", "H", "I", "J", "C", "D"}) {
            if (fz != null) break;
            boolean def = !(id.equals("C") || id.equals("D"));
            if (!Store.bool(this, "on" + id, def)) continue;
            Engine.Fixed f = null;
            try {
                switch (id) {
                    case "G": f = s.k240 == null ? null : Engine.stratG(s.k240, p); break;
                    case "H": f = s.k60 == null ? null : Engine.stratH(s.k60, p); break;
                    case "I": f = s.k240 == null ? null : Engine.stratI(s.k240, p); break;
                    case "J": f = s.k60 == null || bs == null ? null : Engine.stratJ(s.k60, bs.k60, p); break;
                    case "C": f = s.k60 == null ? null : Engine.stratC(s.k60, p); break;
                    case "D": f = s.k240 == null ? null : Engine.stratD(s.k240, p); break;
                }
            } catch (Exception ignored) { }
            if (f != null && Store.str(this, "cd_" + c + id, "").equals("" + f.candle)) f = null;
            fz = f;
        }
        if (fz != null) { sg = new Engine.Signal(); sg.id = fz.id; sg.dir = fz.dir; sg.stop = fz.stop; }
        else {
            sg = Engine.analyze(c, s, p);
            if (sg == null || !Store.bool(this, "on" + sg.id, false)) return;
        }
        if (ex != null) {
            String st = ex.optString("st");
            if (st.equals("pending") || (st.equals("taken") && !ex.has("res"))) return;
            if (ex.optString("id").equals(sg.id) && ex.optString("dir").equals(sg.dir) && now - ex.optLong("t") < 4 * 3600_000L) return;
        }
        // ---- filtros de un trader con cabeza: si alguno falla, no se manda la señal (y se apunta por qué)
        if (fz != null) Store.put(this, "cd_" + c + fz.id, "" + fz.candle); // cada vela se usa una sola vez
        String no = filter(c, sg, s, p, now, fz != null);
        if (no != null) { skipNote(c, sg, no, now); return; }
        // margen = el % de la cuenta que eliges; el tamaño y el apalancamiento los pone Vigía para arriesgar el 1 % de la cuenta
        double stake = Math.max(1, Store.num(this, "stake", 10));
        double bal = Math.max(stake, Store.num(this, "bal", stake * 5));
        double riskPct = Store.num(this, "riskPct", 1.0) * Store.num(this, "brake", 1.0);
        double stakeUsd = stake * fx;
        // stop y objetivo afinados con el libro de órdenes y con lo que suele moverse
        Engine.Book bk = null;
        try { bk = Engine.book(c); } catch (Exception ignored) {}
        double[] d7 = s.d7.clone(); d7[d7.length - 1] = p;
        Engine.Plan pl;
        if (fz != null) { // C y D: stop y objetivo tal cual se probaron (1,5 y 3 veces el ATR), sin tocarlos
            pl = new Engine.Plan(); pl.stop = fz.stop; pl.tp = fz.tp; pl.rr = 2; pl.be = Double.NaN;
            pl.rr = Math.abs(fz.tp - p) / Math.abs(p - fz.stop);
            pl.stopWhy = "Según lo que se mueve una vela normal (ATR), como en el estudio de 4 años";
            pl.tpWhy = String.format(ES, "%.0f", pl.rr) + (pl.rr < 1.5 ? " vez" : " veces") + " lo que arriesgas" + (fz.holdMin > 0 ? "; si en " + (fz.holdMin >= 1440 ? (fz.holdMin / 1440) + " días" : (fz.holdMin / 60) + " h") + " no ha tocado ni stop ni objetivo, se cierra" : "");
        } else pl = Engine.plan(sg.dir, p, sg.stop, bk, Engine.reach(d7));
        if (pl == null) { skipNote(c, sg, "El objetivo realista (muros del libro de órdenes y lo que suele moverse) no compensa lo que arriesgas.", now); return; }
        sg.stop = pl.stop;
        double dist = Math.abs(p - sg.stop), sp = dist / p;
        boolean L = sg.dir.equals("long");
        double riskUsd = bal * fx * riskPct / 100;
        double notional = riskUsd / (sp + 0.0009); // incluye comisiones y deslizamiento: si salta el stop pierdes ≈ el 1 %
        int lev = (int) Math.max(1, Math.min(10, Math.ceil(notional / stakeUsd - 1e-9)));
        if (notional > stakeUsd * lev) notional = stakeUsd * lev; // tope x10: arriesgas algo menos
        double margin = notional / lev;
        double tp = pl.tp, tpp = Math.abs(tp - p) / p, fee = notional * 0.0007; // entrada con orden límite (0,02 %) + salida
        JSONObject snap = new JSONObject();
        snap.put("coin", c); snap.put("id", sg.id); snap.put("dir", sg.dir); snap.put("p", p); snap.put("stop", sg.stop);
        snap.put("tp", tp); snap.put("sp", sp); snap.put("q", notional / p); snap.put("notional", notional); snap.put("lev", lev);
        snap.put("margin", margin); snap.put("stakeE", margin / fx); snap.put("lim", p); if (fz != null && fz.holdMin > 0) snap.put("tEnd", now + fz.holdMin * 60_000L); snap.put("riskPct", riskPct); snap.put("balE", bal); snap.put("fee", fee); snap.put("win", notional * tpp);
        if (!Double.isNaN(pl.be)) snap.put("be", pl.be); snap.put("rr", pl.rr); snap.put("stopWhy", pl.stopWhy); snap.put("tpWhy", pl.tpWhy); snap.put("book", bk != null);
        snap.put("risk", notional * sp); snap.put("ok", sp < 0.8 / lev); snap.put("t", now);
        snap.put("exp", now + valid(sg.id) * 60_000L); snap.put("st", "pending"); snap.put("cur", "USD"); snap.put("prod", "fut");
        act.put(c, snap);
        Store.saveAct(this, act);
        JSONArray log = Store.log(this);
        JSONObject e = new JSONObject();
        e.put("coin", c); e.put("t", now); e.put("s", sg.dir); e.put("p", p); e.put("st", sg.stop); e.put("tp", tp);
        e.put("r", notional * sp + fee); e.put("w", notional * tpp - fee); if (!Double.isNaN(pl.be)) e.put("be", pl.be); e.put("fee", fee); e.put("q", notional / p); if (fz != null && fz.holdMin > 0) e.put("tEnd", now + fz.holdMin * 60_000L); e.put("id", sg.id); e.put("cur", "USD");
        JSONArray nl = new JSONArray(); nl.put(e); for (int i = 0; i < log.length(); i++) nl.put(log.get(i));
        Store.saveLog(this, nl);
        Store.put(this, "openCoin", c);
        String q = String.format(ES, "%." + Engine.qtyDecimals(c) + "f", notional / p);
        String title = "🟡 " + Engine.coinName(c) + " · " + (L ? "COMPRA (Long)" : "VENDE (Short)") + " · estrategia " + sg.id;
        String body = (L ? "Compra " : "Vende ") + q + " " + c + " con orden LÍMITE a " + money(p) + "\nStop loss: " + money(sg.stop) + "\nTake profit: " + money(tp) + " (gana " + String.format(ES, "%.1f", pl.rr) + " veces lo que arriesgas)"
                + "\nApalancamiento: x" + lev + " (margen " + fmt0(margin / fx) + " €) · si salta el stop pierdes ≈ " + String.format(ES, "%.1f", riskPct) + " % de la cuenta\nVálida " + valid(sg.id) + " min, mientras el precio no se aleje más de un 0,5 %." + (Double.isNaN(pl.be) ? "" : "\nCuando llegue a " + money(pl.be) + ", mueve el stop a la entrada.");
        alert((int) (now % 100000) + 10, title, body);
    }

    /** K: una operación por moneda, máximo 5 abiertas a la vez (en la prueba en papel), riesgo propio (2 %). */
    private void checkK(String c, double[][] k, double p, long now) throws Exception {
        String key = "K:" + c;
        JSONObject act = Store.act(this);
        JSONObject ex = act.optJSONObject(key);
        if (ex != null && ex.optString("st").equals("pending")) {
            String why = null; boolean L0 = ex.optString("dir").equals("long");
            if (now > ex.optLong("exp")) why = "Ha pasado su tiempo de validez.";
            else if (Math.abs(p / ex.optDouble("p") - 1) > 0.005) why = "El precio se ha ido más de un 0,5 % de la entrada (ahora " + money(p) + ").";
            else if (L0 ? p <= ex.optDouble("stop") : p >= ex.optDouble("stop")) why = "El precio ya ha llegado al stop.";
            if (why != null) { ex.put("st", "expired"); ex.put("why", why); act.put(key, ex); Store.saveAct(this, act); }
        }
        if (!Store.bool(this, "onK", true)) return;
        Engine.Fixed f = Engine.stratK(k, p);
        if (f == null || Store.str(this, "cd_K" + c, "").equals("" + f.candle)) return;
        Store.put(this, "cd_K" + c, "" + f.candle);
        if (ex != null) { String st = ex.optString("st"); if (st.equals("pending") || (st.equals("taken") && !ex.has("res"))) return; }
        Engine.Signal sg = new Engine.Signal(); sg.id = "K"; sg.dir = f.dir; sg.stop = f.stop;
        JSONArray log0 = Store.log(this); int open = 0;
        for (int i = 0; i < log0.length(); i++) { JSONObject l = log0.getJSONObject(i); if ("K".equals(l.optString("id")) && !l.has("res")) { if (l.optString("coin").equals(c)) return; open++; } }
        if (open >= 5) { skipNote(c, sg, "Ya hay 5 operaciones K abiertas a la vez (es el máximo para no arriesgar de más si todo el mercado se gira).", now); return; }
        String no = filter(c, sg, null, p, now, true);
        if (no != null) { skipNote(c, sg, no, now); return; }
        double stake = Math.max(1, Store.num(this, "stake", 10));
        double bal = Math.max(stake, Store.num(this, "bal", stake * 5));
        double riskPct = Store.num(this, "riskK", 2.0) * Store.num(this, "brake", 1.0);
        double stakeUsd = stake * fx, dist = Math.abs(p - f.stop), sp = dist / p; boolean L = f.dir.equals("long");
        double notional = bal * fx * riskPct / 100 / (sp + 0.0009);
        int lev = (int) Math.max(1, Math.min(10, Math.ceil(notional / stakeUsd - 1e-9)));
        if (notional > stakeUsd * lev) notional = stakeUsd * lev;
        double margin = notional / lev, fee = notional * 0.0007;
        JSONObject snap = new JSONObject();
        snap.put("coin", c); snap.put("akey", key); snap.put("id", "K"); snap.put("dir", f.dir); snap.put("p", p); snap.put("stop", f.stop); snap.put("tp", 0); snap.put("noTp", true);
        snap.put("sp", sp); snap.put("q", notional / p); snap.put("notional", notional); snap.put("lev", lev); snap.put("margin", margin); snap.put("stakeE", margin / fx);
        snap.put("lim", p); snap.put("riskPct", riskPct); snap.put("balE", bal); snap.put("fee", fee); snap.put("risk", notional * sp); snap.put("win", 0); snap.put("rr", 0);
        snap.put("stopWhy", "2,5 veces lo que se mueve una vela normal de 4 h (ATR)"); snap.put("tpWhy", "Sin objetivo fijo: se cierra cuando la tendencia se dé la vuelta (te aviso)");
        snap.put("ok", sp < 0.8 / lev); snap.put("t", now); snap.put("exp", now + 120 * 60_000L); snap.put("st", "pending"); snap.put("cur", "USD"); snap.put("prod", "fut");
        act.put(key, snap); Store.saveAct(this, act);
        JSONArray log = Store.log(this); JSONObject e = new JSONObject();
        e.put("coin", c); e.put("akey", key); e.put("t", now); e.put("s", f.dir); e.put("p", p); e.put("st", f.stop); e.put("tp", 0); e.put("noTp", true);
        e.put("r", notional * sp + fee); e.put("w", 0); e.put("fee", fee); e.put("q", notional / p); e.put("id", "K"); e.put("cur", "USD");
        JSONArray nl = new JSONArray(); nl.put(e); for (int i = 0; i < log.length(); i++) nl.put(log.get(i)); Store.saveLog(this, nl);
        Store.put(this, "openCoin", key);
        String q = String.format(Locale.US, "%." + Engine.kdec(p) + "f", notional / p).replace('.', ',');
        alert((int) (now % 100000) + 30, "🟣 " + Engine.kname(c) + " · " + (L ? "COMPRA (Long)" : "VENDE (Short)") + " · K Ichimoku 4 h",
                (L ? "Compra " : "Vende ") + q + " " + c + " con orden LÍMITE a " + money(p) + "\nStop loss: " + money(f.stop) + "\nSin objetivo fijo: te aviso cuando la tendencia se dé la vuelta para cerrarla."
                        + "\nApalancamiento: x" + lev + " (margen " + fmt0(margin / fx) + " €) · si salta el stop pierdes ≈ " + String.format(ES, "%.1f", riskPct) + " % de la cuenta\nVálida 2 h.");
    }

    static int valid(String id) { switch (id) { case "G": case "I": return 120; case "H": case "J": case "C": return 45; case "A": case "D": return 90; default: return 60; } }

    private String filter(String c, Engine.Signal sg, Engine.Series s, double p, long now, boolean tested) throws Exception {
        boolean L = sg.dir.equals("long");
        // 1) Límite diario: 2 stops de operaciones metidas hoy → por hoy se para (evita la revancha)
        java.util.Calendar cal = java.util.Calendar.getInstance(); cal.set(java.util.Calendar.HOUR_OF_DAY, 0); cal.set(java.util.Calendar.MINUTE, 0); cal.set(java.util.Calendar.SECOND, 0);
        long day0 = cal.getTimeInMillis(); int losses = 0;
        JSONArray log = Store.log(this);
        for (int i = 0; i < log.length(); i++) { JSONObject l = log.getJSONObject(i);
            if ("taken".equals(l.optString("dec")) && "stop".equals(l.optString("res")) && !l.optBoolean("beDone") && l.optLong("ct") >= day0) losses++; }
        if (losses >= 2) return "Hoy ya te han saltado 2 stops. Por hoy no hay más señales: mañana con la cabeza fría.";
        double[] ex = Engine.EXTRA.get(c);
        if (ex != null) {
            // 2) Financiación: si casi todos están del mismo lado, pagas por estar ahí y suele girarse en contra
            if (L && ex[0] > 0.00005) return "Demasiada gente en largo (financiación alta): pagas por mantenerla y suele girarse a la baja.";
            if (!L && ex[0] < -0.00005) return "Demasiada gente en corto (financiación muy negativa): pagas por mantenerla y suele girarse al alza.";
            // 3) Spread: si la diferencia entre comprar y vender es grande, el mercado está flojo
            if (ex[1] > 0.001) return "Hay poca liquidez ahora mismo (mucha diferencia entre compra y venta).";
        }
        if (tested) return null; // C y D ya se probaron así: los filtros de tirón y de Bitcoin no se les aplican
        double[] d7 = s.d7.clone(); d7[d7.length - 1] = p; int n = d7.length;
        double reach = Engine.reach(d7);
        // 4) No perseguir velas: si la última vela de 90 min ya ha hecho un movimiento enorme, se espera
        if (n > 2 && reach > 0 && Math.abs(d7[n - 1] - d7[n - 2]) > 1.5 * reach) return "El precio acaba de dar un tirón muy fuerte: entrar ahora es perseguirlo. Mejor esperar.";
        // 5) ETH y SOL siguen a Bitcoin: no ir en contra de un BTC que se mueve fuerte
        if (!c.equals("BTC")) {
            Engine.Series b = series.get("BTC"); Double bp = prices.get("BTC");
            if (b != null && bp != null) {
                double[] e = b.d7.clone(); e[e.length - 1] = bp; int m = e.length;
                double m6 = e[m - 1] / e[m - 5] - 1, m90 = e[m - 1] / e[m - 2] - 1;
                if (L && (m6 < -0.015 || m90 < -0.008)) return "Bitcoin está cayendo fuerte y " + Engine.coinName(c) + " suele ir detrás: no es momento de largos.";
                if (!L && (m6 > 0.015 || m90 > 0.008)) return "Bitcoin está subiendo fuerte y " + Engine.coinName(c) + " suele ir detrás: no es momento de cortos.";
            }
        }
        return null;
    }

    /** Apunta la última señal descartada para enseñarla en la pantalla (una vez cada 30 min por moneda). */
    private void skipNote(String c, Engine.Signal sg, String why, long now) throws Exception {
        JSONObject f = new JSONObject(Store.str(this, "filt", "{}"));
        JSONObject o = f.optJSONObject(c);
        if (o != null && o.optString("why").equals(why) && now - o.optLong("t") < 30 * 60_000L) return;
        JSONObject e = new JSONObject();
        e.put("t", now); e.put("dir", sg.dir); e.put("id", sg.id); e.put("why", why);
        f.put(c, e); Store.put(this, "filt", f.toString());
    }

    /** Prueba en papel y operaciones metidas: ¿ha tocado stop u objetivo? */
    private void track(long now) throws Exception {
        JSONArray log = Store.log(this);
        boolean ch = false;
        JSONObject act = Store.act(this);
        for (int i = 0; i < log.length(); i++) {
            JSONObject l = log.getJSONObject(i);
            if (l.has("res")) continue;
            Double p = prices.get(l.optString("coin", "BTC"));
            if (p == null) continue;
            boolean L = l.optString("s").equals("long");
            String akey = l.optString("akey", l.optString("coin"));
            String res = null;
            if (L ? p <= l.optDouble("st") : p >= l.optDouble("st")) res = "stop";
            else if (!l.optBoolean("noTp") && (L ? p >= l.optDouble("tp") : p <= l.optDouble("tp"))) res = "tp";
            if (res == null && "K".equals(l.optString("id"))) {
                Integer kd = kdirNow.get(l.optString("coin"));
                if (kd != null && kd == (L ? -1 : 1)) {
                    double q = l.optDouble("q", 0), ep = l.optDouble("p"); double pnl = q * (L ? p - ep : ep - p) - l.optDouble("fee", 0);
                    l.put("res", "signal"); l.put("ct", now); l.put("xp", p); l.put("pnl", pnl); ch = true;
                    JSONObject a = act.optJSONObject(akey);
                    if (a != null && a.optLong("t") == l.optLong("t") && a.optString("st").equals("taken")) {
                        a.put("res", "signal"); act.put(akey, a); Store.saveAct(this, act);
                        alert((int) (now % 100000) + 65000, "🔄 " + l.optString("coin") + ": cierra la operación K",
                                "La tendencia se ha dado la vuelta. Ciérrala a mercado en Kraken (ahora " + money(p) + ", " + (pnl >= 0 ? "ganas" : "pierdes") + " unos " + money(Math.abs(pnl)) + ").");
                    }
                    continue;
                }
            }
            if (res == null && l.has("tEnd") && now >= l.optLong("tEnd")) {
                double q = l.optDouble("q", 0), ep = l.optDouble("p");
                double pnl = q * (L ? p - ep : ep - p) - l.optDouble("fee", 0);
                l.put("res", "time"); l.put("ct", now); l.put("xp", p); l.put("pnl", pnl); ch = true;
                JSONObject a = act.optJSONObject(akey);
                if (a != null && a.optLong("t") == l.optLong("t") && a.optString("st").equals("taken")) {
                    a.put("res", "time"); act.put(akey, a); Store.saveAct(this, act);
                    alert((int) (now % 100000) + 60000, "⏱ " + l.optString("coin") + ": cierra la operación",
                            "Se acabó su tiempo sin tocar stop ni objetivo. Ciérrala a mercado en Kraken (ahora " + money(p) + ", " + (pnl >= 0 ? "ganas" : "pierdes") + " unos " + money(Math.abs(pnl)) + ").");
                }
                continue;
            }
            if (res == null) {
                // a mitad de camino (1 vez lo arriesgado): el stop pasa a la entrada y ya no se puede perder
                if (l.has("be") && !l.optBoolean("beDone") && (L ? p >= l.optDouble("be") : p <= l.optDouble("be"))) {
                    double ns = L ? l.optDouble("p") * 1.001 : l.optDouble("p") * 0.999;
                    l.put("st", ns); l.put("beDone", true); l.put("r", 0); ch = true;
                    JSONObject a = act.optJSONObject(akey);
                    if (a != null && a.optLong("t") == l.optLong("t")) {
                        a.put("stop", ns); a.put("beDone", true); act.put(akey, a); Store.saveAct(this, act);
                        if (a.optString("st").equals("taken"))
                            alert((int) (now % 100000) + 70000, "🛡 " + l.optString("coin") + ": mueve el stop a la entrada",
                                    "Ya va a medio camino. Cambia el stop loss en Kraken a " + money(ns) + ": así, pase lo que pase, no pierdes.");
                    }
                }
                continue;
            }
            l.put("res", res); l.put("ct", now); l.put("xp", p); ch = true;
            JSONObject a = act.optJSONObject(akey);
            if (a != null && a.optLong("t") == l.optLong("t") && a.optString("st").equals("taken")) {
                a.put("res", res); act.put(akey, a); Store.saveAct(this, act);
                alert((int) (now % 100000) + 50000, res.equals("tp") ? "✅ " + l.optString("coin") + ": objetivo alcanzado" : l.optBoolean("beDone") ? "🛡 " + l.optString("coin") + ": cerrada en la entrada" : "❌ " + l.optString("coin") + ": ha saltado el stop",
                        res.equals("tp") ? "Ganas unos " + money(l.optDouble("w")) + ". Comprueba en Kraken que se ha cerrado." : (l.optBoolean("beDone") ? "Ni ganas ni pierdes (solo comisiones)." : "Pierdes unos " + money(l.optDouble("r")) + ".") + " Comprueba en Kraken que se ha cerrado.");
            }
        }
        if (ch) Store.saveLog(this, log);
    }

    // ---------- notificaciones ----------
    static void channels(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager m = c.getSystemService(NotificationManager.class);
        NotificationChannel run = new NotificationChannel(CH_RUN, "Vigía encendido", NotificationManager.IMPORTANCE_LOW);
        run.setDescription("Notificación fija mientras Vigía vigila");
        m.createNotificationChannel(run);
        NotificationChannel sig = new NotificationChannel(CH_SIG, "Señales", NotificationManager.IMPORTANCE_HIGH);
        sig.setDescription("Avisos de entrada con sonido de caja registradora");
        Uri snd = Uri.parse("android.resource://" + c.getPackageName() + "/raw/kaching");
        sig.setSound(snd, new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
        sig.enableVibration(true);
        sig.setVibrationPattern(new long[]{0, 400, 150, 400, 150, 600});
        m.createNotificationChannel(sig);
    }

    private NotificationManager nm() { return (NotificationManager) getSystemService(NOTIFICATION_SERVICE); }

    private PendingIntent openApp() {
        Intent i = new Intent(this, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(this, 0, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private Notification ongoing(String text) {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH_RUN) : new Notification.Builder(this);
        return b.setContentTitle("Vigía está vigilando").setContentText(text).setSmallIcon(android.R.drawable.ic_menu_view)
                .setOngoing(true).setContentIntent(openApp()).build();
    }

    void alert(int id, String title, String body) {
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH_SIG) : new Notification.Builder(this);
        b.setContentTitle(title).setContentText(body.split("\n")[0]).setStyle(new Notification.BigTextStyle().bigText(body))
                .setSmallIcon(android.R.drawable.ic_dialog_alert).setAutoCancel(true).setContentIntent(openApp())
                .setCategory(Notification.CATEGORY_ALARM);
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_MAX).setSound(Uri.parse("android.resource://" + getPackageName() + "/raw/kaching"));
        nm().notify(id, b.build());
    }

    static String money(double v) {
        String f = Math.abs(v) >= 10000 ? "%,.0f" : "%,.2f";
        return String.format(ES, f, v) + " $";
    }
    static String fmt0(double v) { return String.format(ES, v == Math.rint(v) ? "%.0f" : "%.2f", v); }
}
