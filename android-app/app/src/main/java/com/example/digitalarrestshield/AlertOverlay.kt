package com.example.digitalarrestshield
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.net.Uri
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
object AlertOverlay {
    fun show(context: Context, number: String, message: String) {
        val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val box = LinearLayout(context).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 48, 48, 48); setBackgroundColor(Color.parseColor("#7F1D1D") ) }
        val title = TextView(context).apply { text = "RED ALERT: $number"; setTextColor(Color.WHITE); textSize = 20f }
        val body = TextView(context).apply { text = message; setTextColor(Color.parseColor("#FECACA")); textSize = 15f }
        val call1930 = Button(context).apply { text = "Call 1930 Helpline"; setOnClickListener { context.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:1930")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } }
        val portal = Button(context).apply { text = "Open cybercrime.gov.in"; setOnClickListener { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://cybercrime.gov.in/")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } }
        val dismiss = Button(context).apply { text = "Dismiss"; setOnClickListener { try { wm.removeView(box) } catch (_: Exception) {} } }
        box.addView(title); box.addView(body); box.addView(call1930); box.addView(portal); box.addView(dismiss)
        val params = WindowManager.LayoutParams(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP }
        wm.addView(box, params)
    }
}
