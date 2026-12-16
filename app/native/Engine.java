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

    /** Precio de los perpetuos (BTC, ETH, SOL) en USD. */
    public static double[] perpPrices() throws Exception {
        JSONArray t = new JSONObject(get("https://futures.kraken.com/derivatives/api/v3/tickers")).getJSONArray("tickers");
        double[] p = new double[COINS.length];
        for (int i = 0; i < t.length(); i++) {
            JSONObject o = t.getJSONObject(i);
            for (int k = 0; k < COINS.length; k++)
                if (perp(COINS[k]).equals(o.optString("symbol"))) p[k] = o.optDouble("last", o.optDouble("markPrice", 0));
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
    public static class Series { public double[] d1, d7, d30; }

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
