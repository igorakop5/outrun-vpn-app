package com.outrunvpn.outrun_vpn

import android.app.Activity
import android.content.Intent
import android.net.VpnService
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {

    companion object {
        private const val CHANNEL = "com.outrunvpn/vpn"
        private const val VPN_REQUEST_CODE = 2401
    }

    private var pendingVpnResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getNativeLibDir" -> {
                        result.success(applicationInfo.nativeLibraryDir)
                    }
                    "startVpn" -> {
                        val prepareIntent = VpnService.prepare(this)
                        if (prepareIntent != null) {
                            pendingVpnResult = result
                            startActivityForResult(prepareIntent, VPN_REQUEST_CODE)
                        } else {
                            launchVpnService()
                            result.success(true)
                        }
                    }
                    "stopVpn" -> {
                        val stopIntent = Intent(this, OutrunVpnService::class.java).apply {
                            action = OutrunVpnService.ACTION_STOP
                        }
                        startService(stopIntent)
                        result.success(true)
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun launchVpnService() {
        val intent = Intent(this, OutrunVpnService::class.java).apply {
            action = OutrunVpnService.ACTION_START
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent)
        } else {
            startService(intent)
        }
    }

    @Suppress("DEPRECATION")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == VPN_REQUEST_CODE) {
            val granted = resultCode == Activity.RESULT_OK
            if (granted) {
                launchVpnService()
            }
            pendingVpnResult?.success(granted)
            pendingVpnResult = null
        }
    }
}
