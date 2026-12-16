"""Añade al AndroidManifest los permisos y el servicio en segundo plano de Vigía."""
import sys
p = sys.argv[1]
m = open(p, encoding="utf-8").read()
perms = ["POST_NOTIFICATIONS", "FOREGROUND_SERVICE", "FOREGROUND_SERVICE_SPECIAL_USE", "WAKE_LOCK", "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "INTERNET"]
add = "".join(f'    <uses-permission android:name="android.permission.{x}" />\n' for x in perms if f"permission.{x}\"" not in m)
m = m.replace("<application", add + "    <application", 1) if add else m
svc = '''        <service android:name=".VigiaService" android:exported="false" android:foregroundServiceType="specialUse">
            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE" android:value="Vigilancia de precios de criptomonedas elegida por el usuario" />
        </service>
'''
m = m.replace("</application>", svc + "    </application>", 1)
open(p, "w", encoding="utf-8").write(m)
print(m)
