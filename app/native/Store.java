package com.bictor.vigia;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

/** Estado compartido entre el servicio y la pantalla (SharedPreferences "vigia"). */
public class Store {
    private static SharedPreferences sp(Context c) { return c.getSharedPreferences("vigia", Context.MODE_PRIVATE); }

    public static synchronized JSONObject act(Context c) {
        try { return new JSONObject(sp(c).getString("act", "{}")); } catch (Exception e) { return new JSONObject(); }
    }
    public static synchronized void saveAct(Context c, JSONObject o) { sp(c).edit().putString("act", o.toString()).apply(); }

    public static synchronized JSONArray log(Context c) {
        try { return new JSONArray(sp(c).getString("log", "[]")); } catch (Exception e) { return new JSONArray(); }
    }
    public static synchronized void saveLog(Context c, JSONArray a) {
        if (a.length() > 500) { JSONArray b = new JSONArray(); for (int i = 0; i < 500; i++) b.put(a.opt(i)); a = b; }
        sp(c).edit().putString("log", a.toString()).apply();
    }

    public static String str(Context c, String k, String d) { return sp(c).getString(k, d); }
    public static void put(Context c, String k, String v) { sp(c).edit().putString(k, v).apply(); }
    public static double num(Context c, String k, double d) { try { return Double.parseDouble(sp(c).getString(k, "" + d)); } catch (Exception e) { return d; } }
    public static boolean bool(Context c, String k, boolean d) { return sp(c).getBoolean(k, d); }
    public static void putBool(Context c, String k, boolean v) { sp(c).edit().putBoolean(k, v).apply(); }

    public static synchronized void reset(Context c) { sp(c).edit().remove("act").remove("log").remove("filt").apply(); }
}
