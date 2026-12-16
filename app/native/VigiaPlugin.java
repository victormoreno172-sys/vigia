package com.bictor.vigia;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;

import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import org.json.JSONArray;
import org.json.JSONObject;

/** Puente entre la pantalla (index.html) y el servicio nativo. */
@CapacitorPlugin(name = "Vigia")
public class VigiaPlugin extends Plugin {

    private void saveSettings(PluginCall call) {
        if (call.hasOption("stake")) Store.put(getContext(), "stake", String.valueOf(call.getDouble("stake", 10.0)));
        if (call.hasOption("lev")) Store.put(getContext(), "lev", String.valueOf(call.getDouble("lev", 3.0)));
        if (call.hasOption("onA")) Store.putBool(getContext(), "onA", call.getBoolean("onA", true));
        if (call.hasOption("onB")) Store.putBool(getContext(), "onB", call.getBoolean("onB", false));
        if (call.hasOption("bal")) Store.put(getContext(), "bal", String.valueOf(call.getDouble("bal", 100.0)));
        if (call.hasOption("riskK")) Store.put(getContext(), "riskK", String.valueOf(call.getDouble("riskK", 2.0)));
        if (call.hasOption("onK")) Store.putBool(getContext(), "onK", call.getBoolean("onK", true));
        if (call.hasOption("riskPct")) Store.put(getContext(), "riskPct", String.valueOf(call.getDouble("riskPct", 1.0)));
        if (call.hasOption("brake")) Store.put(getContext(), "brake", String.valueOf(call.getDouble("brake", 1.0)));
        for (String id : new String[]{"G", "H", "I", "J"}) if (call.hasOption("on" + id)) Store.putBool(getContext(), "on" + id, call.getBoolean("on" + id, true));
        if (call.hasOption("onC")) Store.putBool(getContext(), "onC", call.getBoolean("onC", false));
        if (call.hasOption("onD")) Store.putBool(getContext(), "onD", call.getBoolean("onD", false));
    }

    @PluginMethod public void settings(PluginCall call) { saveSettings(call); call.resolve(); }

    @PluginMethod public void start(PluginCall call) {
        saveSettings(call);
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(getContext(), Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            ActivityCompat.requestPermissions(getActivity(), new String[]{Manifest.permission.POST_NOTIFICATIONS}, 77);
        try {
            Store.putBool(getContext(), "running", true);
            VigiaService.start(getContext());
            JSObject r = new JSObject();
            r.put("ok", true);
            call.resolve(r);
        } catch (Exception e) {
            Store.putBool(getContext(), "running", false);
            call.reject("No se pudo arrancar el servicio: " + e.getClass().getSimpleName() + " " + e.getMessage());
        }
    }

    @PluginMethod public void stop(PluginCall call) {
        Store.putBool(getContext(), "running", false);
        VigiaService.stop(getContext());
        call.resolve();
    }

    @PluginMethod public void state(PluginCall call) {
        JSObject r = new JSObject();
        r.put("running", VigiaService.running);
        r.put("wanted", Store.bool(getContext(), "running", false));
        r.put("act", Store.act(getContext()).toString());
        r.put("log", Store.log(getContext()).toString());
        r.put("line", VigiaService.lastLine);
        r.put("lastTick", VigiaService.lastTick);
        r.put("openCoin", Store.str(getContext(), "openCoin", ""));
        r.put("filt", Store.str(getContext(), "filt", "{}"));
        Store.put(getContext(), "openCoin", "");
        PowerManager pm = (PowerManager) getContext().getSystemService(android.content.Context.POWER_SERVICE);
        r.put("batteryFree", Build.VERSION.SDK_INT < 23 || pm.isIgnoringBatteryOptimizations(getContext().getPackageName()));
        call.resolve(r);
    }

    /** Botones de la tarjeta: taken / skipped / done. */
    @PluginMethod public void decide(PluginCall call) {
        try {
            String coin = call.getString("coin"), st = call.getString("st");
            JSONObject act = Store.act(getContext());
            JSONObject s = act.optJSONObject(coin);
            if (s != null) {
                s.put("st", st);
                if ("taken".equals(st)) s.put("tt", System.currentTimeMillis());
                act.put(coin, s);
                Store.saveAct(getContext(), act);
                if ("taken".equals(st) || "skipped".equals(st)) {
                    JSONArray log = Store.log(getContext());
                    for (int i = 0; i < log.length(); i++) {
                        JSONObject l = log.getJSONObject(i);
                        if (l.optLong("t") == s.optLong("t") && l.optString("akey", l.optString("coin")).equals(coin)) { l.put("dec", st); break; }
                    }
                    Store.saveLog(getContext(), log);
                }
            }
            call.resolve();
        } catch (Exception e) { call.reject(e.getMessage()); }
    }

    @PluginMethod public void reset(PluginCall call) { Store.reset(getContext()); call.resolve(); }

    @PluginMethod public void battery(PluginCall call) {
        try {
            Intent i = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
            i.setData(Uri.parse("package:" + getContext().getPackageName()));
            getActivity().startActivity(i);
        } catch (Exception e) {
            getActivity().startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
        }
        call.resolve();
    }

    @PluginMethod public void testSound(PluginCall call) {
        VigiaService.channels(getContext());
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(getContext(), Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            ActivityCompat.requestPermissions(getActivity(), new String[]{Manifest.permission.POST_NOTIFICATIONS}, 77);
        android.app.NotificationManager m = (android.app.NotificationManager) getContext().getSystemService(android.content.Context.NOTIFICATION_SERVICE);
        android.app.Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new android.app.Notification.Builder(getContext(), VigiaService.CH_SIG) : new android.app.Notification.Builder(getContext());
        b.setContentTitle("🔊 Prueba de aviso").setContentText("Así sonará cuando salte una señal.").setSmallIcon(android.R.drawable.ic_dialog_alert).setAutoCancel(true);
        m.notify(9, b.build());
        call.resolve();
    }
}
