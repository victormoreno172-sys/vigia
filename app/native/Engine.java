package com.bictor.vigia;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * Motor de Vigía: descarga datos de Kraken y aplica las mismas reglas que la app (estrategias A y B).
 * Las series se construyen igual que en index.html para que app y motor coincidan:
 *  d1  = cierres de 15 min de las últimas 24 h (96)
 *  d7  = cierres cada 90 min (6 velas de 15 min) de los últimos 7 días (112)
 *  d30 = cierres de 4 h de los últimos 30 días (180)
 */
public class Engine {

    public static final String[] COINS = {"BTC", "ETH", "SOL"};

    public static String spotPair(String c) { return c.equals("BTC") ? "XBTUSD" : c + "USD"; }
    public static String perp(String c) { return c.equals("BTC") ? "PF_XBTUSD" : "PF_" + c + "USD"; }
    public static double rangeMax(String c) { return c.equals("BTC") ? 6 : c.equals("ETH") ? 8 : 10; }
    public static String coinName(String c) { return c.equals("BTC") ? "Bitcoin" : c.equals("ETH") ? "Ethereum" : "Solana"; }
    public static int qtyDecimals(String c) { return c.equals("BTC") ? 5 : c.equals("ETH") ? 4 : 2; }

    // ---------- red ----------
    public static String get(String u) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
        c.setConnectTimeout(12000);
        c.setReadTimeout(15000);
        c.setRequestProperty("User-Agent", "Vigia/1.0");
        try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), "UTF-8"))) {
            StringBuilder sb = new StringBuilder();
            String l;
            while ((l = r.readLine()) != null) sb.append(l);
            return sb.toString();
        } finally { c.disconnect(); }
    }

    /** Cierres de velas de Kraken (interval en minutos). */
    public static double[] closes(String pair, int interval) throws Exception {
        JSONObject res = new JSONObject(get("https://api.kraken.com/0/public/OHLC?pair=" + pair + "&interval=" + interval)).getJSONObject("result");
        Iterator<String> it = res.keys();
        JSONArray rows = null;
        while (it.hasNext()) { String k = it.next(); if (!k.equals("last")) { rows = res.getJSONArray(k); break; } }
        if (rows == null) throw new Exception("sin velas");
        double[] out = new double[rows.length()];
        for (int i = 0; i < rows.length(); i++) out[i] = Double.parseDouble(rows.getJSONArray(i).getString(4));
        return out;
    }

    /** Velas cerradas de Kraken [tiempo s, apertura, máximo, mínimo, cierre] (sin la vela en formación). */
    public static double[][] ohlc(String pair, int interval) throws Exception {
        JSONObject res = new JSONObject(get("https://api.kraken.com/0/public/OHLC?pair=" + pair + "&interval=" + interval)).getJSONObject("result");
        Iterator<String> it = res.keys();
        JSONArray rows = null;
        while (it.hasNext()) { String k = it.next(); if (!k.equals("last")) { rows = res.getJSONArray(k); break; } }
        if (rows == null || rows.length() < 2) throw new Exception("sin velas");
        double[][] out = new double[rows.length() - 1][];
        for (int i = 0; i < rows.length() - 1; i++) { JSONArray r = rows.getJSONArray(i);
            out[i] = new double[]{r.getDouble(0), Double.parseDouble(r.getString(1)), Double.parseDouble(r.getString(2)), Double.parseDouble(r.getString(3)), Double.parseDouble(r.getString(4))}; }
        return out;
    }

    /** Media exponencial con alfa 2/(n+1) empezando en el primer valor (igual que en la prueba de un año). */
    static double[] emaF(double[] x, int n) { double[] o = new double[x.length]; double k = 2.0 / (n + 1); o[0] = x[0]; for (int i = 1; i < x.length; i++) o[i] = x[i] * k + o[i - 1] * (1 - k); return o; }
    static double[] rsiF(double[] c) { int n = c.length; double[] u = new double[n], d = new double[n];
        for (int i = 1; i < n; i++) { double z = c[i] - c[i - 1]; u[i] = Math.max(z, 0); d[i] = Math.max(-z, 0); }
        double[] au = emaF(u, 27), ad = emaF(d, 27), r = new double[n];
        for (int i = 0; i < n; i++) r[i] = 100 - 100 / (1 + au[i] / Math.max(ad[i], 1e-12)); return r; }
    static double[] atrF(double[][] k) { int n = k.length; double[] tr = new double[n];
        for (int i = 0; i < n; i++) { double pc = k[i == 0 ? 0 : i - 1][4]; tr[i] = Math.max(k[i][2] - k[i][3], Math.max(Math.abs(k[i][2] - pc), Math.abs(k[i][3] - pc))); }
        return emaF(tr, 14); }
    static double[] col(double[][] k, int j) { double[] o = new double[k.length]; for (int i = 0; i < k.length; i++) o[i] = k[i][j]; return o; }

    /** Señal de C o D sobre la última vela CERRADA: stop a 1,5 ATR y objetivo a 3 ATR (2 veces lo arriesgado). candle = hora de esa vela. */
    public static class Fixed { public String id, dir; public double stop, tp; public long candle; public long holdMin; }

    /** C · ruptura tras compresión de Bollinger (velas de 1 h). Probada con un año de datos. */
    public static Fixed stratC(double[][] k, double p) {
        int n = k.length; if (n < 160) return null;
        double[] c = col(k, 4), e = emaF(c, 20), atr = atrF(k), bw = new double[n], sd = new double[n];
        for (int i = 0; i < n; i++) { int a = Math.max(0, i - 19); double mu = 0; for (int j = a; j <= i; j++) mu += c[j]; mu /= (i - a + 1);
            double q = 0; for (int j = a; j <= i; j++) q += (c[j] - mu) * (c[j] - mu); sd[i] = Math.sqrt(q / (i - a + 1)); bw[i] = 4 * sd[i] / e[i]; }
        int i = n - 1; double mn = Double.MAX_VALUE;
        for (int j = Math.max(0, i - 1 - 120); j <= i - 1; j++) mn = Math.min(mn, bw[j]);
        if (!(bw[i - 1] < mn * 1.1)) return null;
        String dir = c[i] > e[i] + 2 * sd[i] ? "long" : c[i] < e[i] - 2 * sd[i] ? "short" : null;
        return dir == null ? null : fixed("C", dir, p, atr[i], (long) k[i][0]);
    }

    /** D · retroceso en tendencia (velas de 4 h): sobre la EMA200 y el RSI baja de 40 → compra; al revés → venta. */
    public static Fixed stratD(double[][] k, double p) {
        int n = k.length; if (n < 260) return null;
        double[] c = col(k, 4), e = emaF(c, 200), r = rsiF(c), atr = atrF(k);
        int i = n - 1; String dir = null;
        if (c[i] > e[i] && r[i] < 40 && r[i - 1] >= 40) dir = "long";
        if (c[i] < e[i] && r[i] > 60 && r[i - 1] <= 60) dir = "short";
        return dir == null ? null : fixed("D", dir, p, atr[i], (long) k[i][0]);
    }

    static double smaLast(double[] c, int n) { double t = 0; for (int i = c.length - n; i < c.length; i++) t += c[i]; return t / n; }

    /** E · IBS (velas de 4 h): cierra en el 15 % más bajo de su vela estando sobre la media de 200 → compra; al revés → venta. */
    public static Fixed stratE(double[][] k, double p) {
        int n = k.length; if (n < 230) return null;
        double[] c = col(k, 4), atr = atrF(k); int i = n - 1;
        double rg = Math.max(k[i][2] - k[i][3], 1e-12), ibs = (c[i] - k[i][3]) / rg, m = smaLast(c, 200);
        String dir = ibs < 0.15 && c[i] > m ? "long" : ibs > 0.85 && c[i] < m ? "short" : null;
        return dir == null ? null : fixed("E", dir, p, atr[i], (long) k[i][0]);
    }

    /** F · vela interior rota (velas de 4 h) a favor de la EMA50. */
    public static Fixed stratF(double[][] k, double p) {
        int n = k.length; if (n < 230) return null;
        double[] c = col(k, 4), e = emaF(c, 50), atr = atrF(k); int i = n - 1;
        boolean inside = k[i - 1][2] < k[i - 2][2] && k[i - 1][3] > k[i - 2][3];
        if (!inside) return null;
        String dir = c[i] > k[i - 1][2] && c[i] > e[i] ? "long" : c[i] < k[i - 1][3] && c[i] < e[i] ? "short" : null;
        return dir == null ? null : fixed("F", dir, p, atr[i], (long) k[i][0]);
    }

    static Fixed fixed(String id, String dir, double p, double atr, long t) { return fixed(id, dir, p, atr, t, 1.5, 3, 0); }
    static Fixed fixed(String id, String dir, double p, double atr, long t, double slm, double tpm, long holdMin) {
        Fixed f = new Fixed(); f.id = id; f.dir = dir; f.candle = t; f.holdMin = holdMin; boolean L = dir.equals("long");
        f.stop = L ? p - slm * atr : p + slm * atr; f.tp = L ? p + tpm * atr : p - tpm * atr; return f;
    }

    // ===== Cartera nueva (estudio de 4 años, dic 2022 – dic 2026; gana los 4 años en conjunto) =====
    static double[] bwF(double[] c) { int n = c.length; double[] e = emaF(c, 20), bw = new double[n];
        for (int i = 0; i < n; i++) { int a = Math.max(0, i - 19); double mu = 0; for (int j = a; j <= i; j++) mu += c[j]; mu /= (i - a + 1);
            double q = 0; for (int j = a; j <= i; j++) q += (c[j] - mu) * (c[j] - mu); bw[i] = 4 * Math.sqrt(q / (i - a + 1)) / e[i]; } return bw; }
    static boolean calm(double[] bw, int i) { double mn = Double.MAX_VALUE; for (int j = Math.max(0, i - 119); j <= i; j++) mn = Math.min(mn, bw[j]); return bw[i] < mn * 1.1; }
    static double quant(double[] x, int from, int to, double q) { double[] a = java.util.Arrays.copyOfRange(x, from, to); java.util.Arrays.sort(a);
        double pos = q * (a.length - 1); int lo = (int) Math.floor(pos); int hi = Math.min(a.length - 1, lo + 1); return a[lo] + (a[hi] - a[lo]) * (pos - lo); }

    /** G · corto tras calma (4 h): volatilidad en el 20 % más bajo de los últimos ~4 meses y bandas de Bollinger en mínimo. Stop 2 ATR, objetivo 6 ATR, máx. 5 días. */
    public static Fixed stratG(double[][] k, double p) {
        int n = k.length; if (n < 720) return null;
        double[] c = col(k, 4), atr = atrF(k), ap = new double[n]; for (int i = 0; i < n; i++) ap[i] = atr[i] / c[i];
        int i = n - 1; if (!(ap[i] < quant(ap, i - 700, i, 0.2))) return null;
        if (!calm(bwF(c), i)) return null;
        return fixed("G", "short", p, atr[i], (long) k[i][0], 2, 6, 30 * 240);
    }

    /** H · corto tras caída brusca (1 h): la media 50 venía subiendo y el precio cae más de 2 ATR por debajo de la media 20. Stop 1,5 ATR, objetivo 3 ATR, máx. 48 h. */
    public static Fixed stratH(double[][] k, double p) {
        int n = k.length; if (n < 300) return null;
        double[] c = col(k, 4), e50 = emaF(c, 50), e20 = emaF(c, 20), atr = atrF(k); int i = n - 1;
        if (!(e50[i] - e50[i - 10] > 0 && (c[i] - e20[i]) / atr[i] < -2)) return null;
        return fixed("H", "short", p, atr[i], (long) k[i][0], 1.5, 3, 48 * 60);
    }

    /** I · largo en ruptura de 100 velas de 4 h con vela grande (más de 2 ATR). Stop 2 ATR, objetivo 8 ATR, máx. 5 días (estudio de gestión, dic 2026). */
    public static Fixed stratI(double[][] k, double p) {
        int n = k.length; if (n < 300) return null;
        double[] c = col(k, 4), atr = atrF(k); int i = n - 1; double mx = -Double.MAX_VALUE;
        for (int j = i - 100; j < i; j++) mx = Math.max(mx, k[j][2]);
        if (!(c[i] > mx && (k[i][2] - k[i][3]) > 2 * atr[i - 1])) return null;
        return fixed("I", "long", p, atr[i], (long) k[i][0], 2, 8, 30 * 240);
    }

    /** J · largo tras calma (1 h) cuando Bitcoin sube más de un 2 % en 24 h. Stop 1,5 ATR, objetivo 3 ATR, máx. 48 h. */
    public static Fixed stratJ(double[][] k, double[][] btc, double p) {
        int n = k.length; if (n < 300 || btc == null || btc.length < 30) return null;
        double[] c = col(k, 4), atr = atrF(k); int i = n - 1, m = btc.length - 1;
        if (!calm(bwF(c), i)) return null;
        if (!(btc[m][4] / btc[m - 24][4] - 1 > 0.02)) return null;
        return fixed("J", "long", p, atr[i], (long) k[i][0], 1.5, 3, 48 * 60);
    }

    // ===== K · Ichimoku 4 h en 13 monedas (catálogo de indicadores, dic 2026) =====
    public static final String[] KCOINS = {"BTC", "ETH", "SOL", "XRP", "LTC", "DOGE", "ADA", "DOT", "NEAR", "LINK", "AVAX", "BCH", "XMR"};
    public static String kname(String c) { switch (c) { case "BTC": return "Bitcoin"; case "ETH": return "Ethereum"; case "SOL": return "Solana"; case "XRP": return "XRP"; case "LTC": return "Litecoin"; case "DOGE": return "Dogecoin"; case "ADA": return "Cardano"; case "DOT": return "Polkadot"; case "NEAR": return "NEAR"; case "LINK": return "Chainlink"; case "AVAX": return "Avalanche"; case "BCH": return "Bitcoin Cash"; default: return "Monero"; } }
    public static int kdec(double p) { return p >= 1000 ? 4 : p >= 100 ? 3 : p >= 10 ? 2 : p >= 1 ? 1 : 0; }

    /** Velas de 4 h CERRADAS de los perpetuos de Kraken (unos 150 días). */
    public static double[][] kCandles(String coin) throws Exception {
        long now = System.currentTimeMillis() / 1000;
        JSONArray a = new JSONObject(get("https://futures.kraken.com/api/charts/v1/trade/" + perp(coin) + "/4h?from=" + (now - 150L * 86400) + "&to=" + now)).getJSONArray("candles");
        List<double[]> o = new ArrayList<>();
        for (int i = 0; i < a.length(); i++) { JSONObject x = a.getJSONObject(i); double t = x.getDouble("time");
            if (t + 4 * 3600_000.0 > System.currentTimeMillis()) continue; // vela aún abierta
            o.add(new double[]{t / 1000, Double.parseDouble(x.getString("open")), Double.parseDouble(x.getString("high")), Double.parseDouble(x.getString("low")), Double.parseDouble(x.getString("close"))}); }
        return o.toArray(new double[0][]);
    }

    /** Precio de todos los perpetuos que se piden. */
    public static java.util.Map<String, Double> perpAll(String[] coins) throws Exception {
        JSONArray t = new JSONObject(get("https://futures.kraken.com/derivatives/api/v3/tickers")).getJSONArray("tickers");
        java.util.Map<String, Double> m = new java.util.HashMap<>();
        for (int i = 0; i < t.length(); i++) { JSONObject o = t.getJSONObject(i);
            for (String c : coins) if (perp(c).equals(o.optString("symbol"))) m.put(c, o.optDouble("last", o.optDouble("markPrice", 0))); }
        return m;
    }

    /** Dirección de la señal Ichimoku en la última vela cerrada: +1 compra, −1 venta, 0 nada.
     *  Compra: la Tenkan (9) cruza por encima de la Kijun (26) con el precio sobre la nube. Venta: al revés. */
    public static int kDir(double[][] k) {
        int n = k.length; if (n < 90) return 0; int i = n - 1;
        double tk = (mx(k, i, 9) + mn(k, i, 9)) / 2, kj = (mx(k, i, 26) + mn(k, i, 26)) / 2;
        double tkp = (mx(k, i - 1, 9) + mn(k, i - 1, 9)) / 2, kjp = (mx(k, i - 1, 26) + mn(k, i - 1, 26)) / 2;
        int j = i - 26; // la nube de hoy se calculó hace 26 velas
        double sa = ((mx(k, j, 9) + mn(k, j, 9)) / 2 + (mx(k, j, 26) + mn(k, j, 26)) / 2) / 2, sb = (mx(k, j, 52) + mn(k, j, 52)) / 2;
        double c = k[i][4];
        if (tk > kj && tkp <= kjp && c > Math.max(sa, sb)) return 1;
        if (tk < kj && tkp >= kjp && c < Math.min(sa, sb)) return -1;
        return 0;
    }
    static double mx(double[][] k, int i, int n) { double m = -Double.MAX_VALUE; for (int j = Math.max(0, i - n + 1); j <= i; j++) m = Math.max(m, k[j][2]); return m; }
    static double mn(double[][] k, int i, int n) { double m = Double.MAX_VALUE; for (int j = Math.max(0, i - n + 1); j <= i; j++) m = Math.min(m, k[j][3]); return m; }

    /** K: entrada con la señal de kDir, stop a 2,5 ATR y SIN objetivo: se sale con la señal contraria. */
    public static Fixed stratK(double[][] k, double p) {
        int d = kDir(k); if (d == 0) return null;
        double[] atr = atrF(k); int i = k.length - 1;
        Fixed f = new Fixed(); f.id = "K"; f.dir = d > 0 ? "long" : "short"; f.candle = (long) k[i][0]; f.holdMin = 0;
        f.stop = d > 0 ? p - 2.5 * atr[i] : p + 2.5 * atr[i]; f.tp = 0; return f;
    }

    /** coin → {financiación por hora relativa, spread relativo, cambio 24 h %} */
    public static final java.util.Map<String, double[]> EXTRA = new java.util.concurrent.ConcurrentHashMap<>();

    /** Precio de los perpetuos (BTC, ETH, SOL) en USD. */
    public static double[] perpPrices() throws Exception {
        JSONArray t = new JSONObject(get("https://futures.kraken.com/derivatives/api/v3/tickers")).getJSONArray("tickers");
        double[] p = new double[COINS.length];
        for (int i = 0; i < t.length(); i++) {
            JSONObject o = t.getJSONObject(i);
            for (int k = 0; k < COINS.length; k++)
                if (perp(COINS[k]).equals(o.optString("symbol"))) {
                    p[k] = o.optDouble("last", o.optDouble("markPrice", 0));
                    double ix = o.optDouble("indexPrice", p[k]), bid = o.optDouble("bid", 0), ask = o.optDouble("ask", 0);
                    double fr = o.optDouble("fundingRatePrediction", o.optDouble("fundingRate", 0));
                    // financiación relativa por hora (Kraken la da en $ por contrato) y diferencia compra/venta relativa
                    EXTRA.put(COINS[k], new double[]{ix > 0 ? fr / ix : 0, (bid > 0 && ask > 0) ? (ask - bid) / ((ask + bid) / 2) : 0, o.optDouble("change24h", 0)});
                }
        }
        return p;
    }

    public static double eurUsd() {
        try {
            JSONObject r = new JSONObject(get("https://api.kraken.com/0/public/Ticker?pair=EURUSD")).getJSONObject("result");
            return Double.parseDouble(r.getJSONObject(r.keys().next()).getJSONArray("c").getString(0));
        } catch (Exception e) { return 1.07; }
    }

    // ---------- series ----------
    public static class Series { public double[] d1, d7, d30, h1, h4; public double[][] k60, k240; }

    public static double[] tail(double[] a, int n) {
        int s = Math.max(0, a.length - n);
        double[] o = new double[a.length - s];
        System.arraycopy(a, s, o, 0, o.length);
        return o;
    }

    public static Series build(double[] c15, double[] c240) {
        Series s = new Series();
        s.d1 = tail(c15, 96);
        List<Double> l = new ArrayList<>();
        for (int i = c15.length - 1; i >= 0 && l.size() < 112; i -= 6) l.add(0, c15[i]);
        s.d7 = new double[l.size()];
        for (int i = 0; i < l.size(); i++) s.d7[i] = l.get(i);
        s.d30 = tail(c240, 180);
        List<Double> hh = new ArrayList<>();
        for (int i = c15.length - 1; i >= 0 && hh.size() < 180; i -= 4) hh.add(0, c15[i]);
        s.h1 = new double[hh.size()];
        for (int i = 0; i < hh.size(); i++) s.h1[i] = hh.get(i);
        s.h4 = tail(c240, 300);
        return s;
    }

    static double[] swap(double[] a, double p) { double[] o = a.clone(); o[o.length - 1] = p; return o; }

    // ---------- indicadores ----------
    public static double[] ema(double[] a, int n) {
        double[] o = new double[a.length];
        if (a.length < n) { java.util.Arrays.fill(o, Double.NaN); return o; }
        double k = 2.0 / (n + 1), e = 0;
        for (int i = 0; i < n; i++) e += a[i];
        e /= n;
        for (int i = 0; i < a.length; i++) {
            if (i < n - 1) { o[i] = Double.NaN; continue; }
            if (i == n - 1) { o[i] = e; continue; }
            e = a[i] * k + e * (1 - k);
            o[i] = e;
        }
        return o;
    }

    public static double[] rsi(double[] a) {
        int n = 14;
        double[] o = new double[a.length];
        java.util.Arrays.fill(o, Double.NaN);
        if (a.length <= n) return o;
        double g = 0, l = 0;
        for (int i = 1; i <= n; i++) { double d = a[i] - a[i - 1]; if (d > 0) g += d; else l -= d; }
        g /= n; l /= n;
        o[n] = l == 0 ? 100 : 100 - 100 / (1 + g / l);
        for (int i = n + 1; i < a.length; i++) {
            double d = a[i] - a[i - 1];
            g = (g * (n - 1) + Math.max(d, 0)) / n;
            l = (l * (n - 1) + Math.max(-d, 0)) / n;
            o[i] = l == 0 ? 100 : 100 - 100 / (1 + g / l);
        }
        return o;
    }

    public static double vol(double[] a) {
        int n = 14, s = Math.max(1, a.length - n);
        double t = 0; int c = 0;
        for (int i = s; i < a.length; i++) { t += Math.abs(a[i] - a[i - 1]); c++; }
        return c == 0 ? 0 : t / c;
    }


    // ---------- libro de órdenes (perpetuos de Kraken, público) ----------
    /** Zonas de 0,1 % de precio con mucho volumen esperando: muros de compra (bids) y de venta (asks). */
    public static class Wall { public double price, size, mult; public Wall(double p, double s, double m) { price = p; size = s; mult = m; } }
    public static class Book { public double mid; public java.util.List<Wall> bids = new java.util.ArrayList<>(), asks = new java.util.ArrayList<>(); }

    public static Book book(String coin) throws Exception {
        JSONObject ob = new JSONObject(get("https://futures.kraken.com/derivatives/api/v3/orderbook?symbol=" + perp(coin))).getJSONObject("orderBook");
        JSONArray b = ob.getJSONArray("bids"), a = ob.getJSONArray("asks");
        double bb = 0, ba = Double.MAX_VALUE;
        for (int i = 0; i < b.length(); i++) bb = Math.max(bb, b.getJSONArray(i).getDouble(0));
        for (int i = 0; i < a.length(); i++) ba = Math.min(ba, a.getJSONArray(i).getDouble(0));
        Book k = new Book(); k.mid = (bb + ba) / 2;
        k.bids = walls(b, k.mid, -1); k.asks = walls(a, k.mid, 1);
        return k;
    }

    /** Agrupa en tramos de 0,1 % hasta un 4 % del precio; muro = tramo con 3 veces o más el volumen medio de su lado. */
    static java.util.List<Wall> walls(JSONArray lv, double mid, int side) throws Exception {
        int N = 40; double[] sz = new double[N];
        for (int i = 0; i < lv.length(); i++) {
            JSONArray x = lv.getJSONArray(i); double pr = x.getDouble(0), q = x.getDouble(1);
            double d = side * (pr / mid - 1) * 1000; // en tramos de 0,1 %
            int k = (int) Math.floor(d); if (k < 0 || k >= N) continue;
            sz[k] += q * pr; // en dólares
        }
        double tot = 0; for (double v : sz) tot += v; double mean = tot / N;
        java.util.List<Wall> out = new java.util.ArrayList<>();
        // Cerca del precio siempre hay mucho volumen: un muro es un tramo que destaca sobre sus vecinos (3 veces su mediana)
        // y además sobre la media de todo el lado. Los 3 primeros tramos (0,3 %) no cuentan: es la liquidez normal.
        for (int k = 3; k < N; k++) {
            java.util.List<Double> nb = new java.util.ArrayList<>();
            for (int j = Math.max(0, k - 4); j <= Math.min(N - 1, k + 4); j++) if (j != k) nb.add(sz[j]);
            java.util.Collections.sort(nb);
            double med = nb.get(nb.size() / 2);
            if (mean > 0 && sz[k] >= 3 * Math.max(med, 1e-9) && sz[k] >= 1.5 * mean) {
                double pr = mid * (1 + side * (k + 0.5) / 1000.0);
                out.add(new Wall(pr, sz[k], sz[k] / Math.max(med, 1e-9)));
            }
        }
        return out; // ordenados del más cercano al más lejano
    }

    /** Movimiento típico en unas 6 h (media de |cierre − cierre de 4 velas de 90 min antes|). */
    public static double reach(double[] d7) {
        double t = 0; int c = 0;
        for (int i = Math.max(4, d7.length - 60); i < d7.length; i++) { t += Math.abs(d7[i] - d7[i - 4]); c++; }
        return c == 0 ? 0 : t / c;
    }

    /** Plan final de la operación: stop, objetivo y punto para mover el stop a la entrada. null = no merece la pena. */
    public static class Plan { public double stop, tp, be, rr; public String stopWhy = "", tpWhy = ""; }

    public static Plan plan(String dir, double p, double stop0, Book bk, double reach) {
        boolean L = dir.equals("long");
        Plan pl = new Plan(); pl.stop = stop0;
        double dist = Math.abs(p - stop0);
        if (bk != null) {
            // Stop: si hay un muro a nuestro favor entre la entrada y el stop (o justo detrás), el stop va un poco detrás del muro,
            // donde no lo barren tan fácil. Solo si no lo aleja más de un 30 %.
            for (Wall w : (L ? bk.bids : bk.asks)) {
                double wd = Math.abs(p - w.price);
                if (wd < dist * 0.4 || wd > dist * 1.3) continue;
                double ns = L ? w.price * 0.9985 : w.price * 1.0015;
                if (Math.abs(p - ns) <= dist * 1.3) { pl.stop = ns; pl.stopWhy = "Detrás de un muro de " + (L ? "compras" : "ventas") + " de " + usd(w.size) + " en " + px(w.price); break; }
            }
        }
        dist = Math.abs(p - pl.stop);
        double want = 2 * dist;
        pl.tpWhy = "2 veces lo que arriesgas";
        if (reach > 0 && want > 2.2 * reach) { want = 2.2 * reach; pl.tpWhy = "Recortado a lo que suele moverse en unas horas"; }
        double tp = L ? p + want : p - want;
        if (bk != null) {
            // Objetivo: si antes del objetivo hay un muro en contra, se pone justo antes del muro (el precio suele rebotar ahí).
            for (Wall w : (L ? bk.asks : bk.bids)) {
                double wd = Math.abs(w.price - p);
                if (wd >= want) break;
                if (wd < dist * 0.5) continue; // muy pegado: no cuenta, suele romperse o se mueve
                if (w.mult < 5) continue;      // solo los muros claros frenan el objetivo
                tp = L ? w.price * 0.999 : w.price * 1.001;
                pl.tpWhy = "Justo antes de un muro de " + (L ? "ventas" : "compras") + " de " + usd(w.size);
                break;
            }
        }
        pl.tp = tp;
        pl.rr = Math.abs(tp - p) / dist;
        pl.be = L ? p + dist : p - dist;
        return pl.rr >= 1.2 ? pl : null;
    }

    static String px(double v) { return String.format(java.util.Locale.US, v >= 10000 ? "%.0f $" : "%.2f $", v); }
    static String usd(double v) { return v >= 1e6 ? String.format(java.util.Locale.US, "%.1f M$", v / 1e6) : String.format(java.util.Locale.US, "%.0f mil $", v / 1e3); }

    // ---------- estrategias ----------
    public static class Signal { public String id, dir; public double stop; }

    /** Devuelve la señal (A tiene prioridad) o null. p = precio actual del perpetuo. */
    public static Signal analyze(String coin, Series raw, double p) {
        double[] d1 = swap(raw.d1, p), d7 = swap(raw.d7, p), d30 = swap(raw.d30, p);
        double[] e20 = ema(d30, 20), e50 = ema(d30, 50);
        double E20 = e20[e20.length - 1], E50 = e50[e50.length - 1];
        String trend = (E20 > E50 && p > E50) ? "up" : (E20 < E50 && p < E50) ? "down" : "flat";
        double[] r7 = rsi(d7);
        double rn = r7[r7.length - 1], rp = r7[r7.length - 2];
        double mx = -1, mn = 101;
        for (int i = Math.max(0, r7.length - 8); i < r7.length; i++) if (!Double.isNaN(r7[i])) { mx = Math.max(mx, r7[i]); mn = Math.min(mn, r7[i]); }
        double[] r1 = rsi(d1);
        double r1n = r1[r1.length - 1];
        double v = vol(d7);

        // A · tendencia
        boolean isS = trend.equals("down") || (trend.equals("flat") && E20 < E50);
        boolean a1, a2, a3, a4;
        if (isS) { a1 = trend.equals("down"); a2 = mx >= 60; a3 = rn <= 55 && rn < rp; a4 = r1n < 50; }
        else { a1 = trend.equals("up"); a2 = mn <= 40; a3 = rn >= 45 && rn > rp; a4 = r1n > 50; }
        if (a1 && a2 && a3 && a4) {
            double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
            for (int i = Math.max(0, d7.length - 12); i < d7.length; i++) { lo = Math.min(lo, d7[i]); hi = Math.max(hi, d7[i]); }
            Signal s = new Signal(); s.id = "A"; s.dir = isS ? "short" : "long"; s.stop = isS ? hi + v : lo - v; return s;
        }

        // B · ruptura
        int n = d7.length;
        if (n >= 40) {
            double rH = -Double.MAX_VALUE, rL = Double.MAX_VALUE;
            for (int i = n - 38; i < n - 2; i++) { rH = Math.max(rH, d7[i]); rL = Math.min(rL, d7[i]); }
            double w = (rH / rL - 1) * 100, bu = rH * 1.002, bd = rL * 0.998;
            boolean up = p > bu, dn = p < bd;
            String dir = up ? "long" : dn ? "short" : trend.equals("down") ? "short" : trend.equals("up") ? "long" : ((p - rL) > (rH - p) ? "long" : "short");
            boolean L = dir.equals("long");
            boolean b1 = w <= rangeMax(coin), b2 = L ? up : dn, b3 = L ? r1n > 55 : r1n < 45, b4 = L ? !trend.equals("down") : !trend.equals("up");
            if (b1 && b2 && b3 && b4) {
                Signal s = new Signal(); s.id = "B"; s.dir = dir; s.stop = L ? rH - 1.5 * v : rL + 1.5 * v; return s;
            }
        }
        return null;
    }
}
