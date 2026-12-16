package com.bictor.vigia;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(VigiaPlugin.class);
        super.onCreate(savedInstanceState);
        VigiaService.channels(this);
        // si estaba encendido cuando se cerró la app, lo vuelve a encender
        if (Store.bool(this, "running", false) && !VigiaService.running) VigiaService.start(this);
    }
}
