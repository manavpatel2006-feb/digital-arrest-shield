package com.example.digitalarrestshield
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.telecom.Call
import android.telecom.CallScreeningService
import java.net.HttpURLConnection
import java.net.URL
class ShieldCallScreeningService : CallScreeningService() {
    private val backendUrl = "http://192.168.1.25:8000/api/v1/cyber-check"
    override fun onScreenCall(callDetails: Call.Details) {
        val number = callDetails.handle?.schemeSpecificPart ?: ""
        Thread {
            var isScam = false
            var message = "Known fraud list ma nathi."
            try {
                val conn = (URL(backendUrl).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; setRequestProperty("Content-Type", "application/json")
                    connectTimeout = 4000; readTimeout = 4000; doOutput = true
                }
                conn.outputStream.use { it.write("""{"phone_number":"$number"}""".toByteArray()) }
                val body = conn.inputStream.bufferedReader().readText()
                isScam = body.contains("\"is_scam\":true")
                if (isScam) message = "SAVDHAN! Aa number par fraud reports chhe. Call cut karo ane 1930 par janavo."
            } catch (_: Exception) { isScam = false }
            if (isScam && Settings.canDrawOverlays(this)) Handler(Looper.getMainLooper()).post { AlertOverlay.show(this, number, message) }
            respondToCall(callDetails, CallResponse.Builder().setDisallowCall(isScam).setRejectCall(isScam).setSkipCallLog(false).setSkipNotification(false).build())
        }.start()
    }
}
