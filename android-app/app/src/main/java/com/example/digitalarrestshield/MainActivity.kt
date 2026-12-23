package com.example.digitalarrestshield
import android.Manifest
import android.app.role.RoleManager
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
class MainActivity : AppCompatActivity() {
    private val roleLauncher = registerForActivityResult(ActivityResultContracts.StartActivityForResult() ) {}
    private val permLauncher = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions() ) {}
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 80, 48, 48) }
        val title = TextView(this).apply { text = "Digital Arrest Shield - Caller Guard"; textSize = 22f }
        val btnPerms = Button(this).apply {
            text = "1. Grant Phone Permissions"
            setOnClickListener { permLauncher.launch(arrayOf(Manifest.permission.READ_PHONE_STATE, Manifest.permission.ANSWER_PHONE_CALLS)) }
        }
        val btnRole = Button(this).apply {
            text = "2. Set as Default Call Screener"
            setOnClickListener {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val rm = getSystemService(RoleManager::class.java)
                    if (rm.isRoleAvailable(RoleManager.ROLE_CALL_SCREENING)) roleLauncher.launch(rm.createRequestRoleIntent(RoleManager.ROLE_CALL_SCREENING))
                }
            }
        }
        val btnOverlay = Button(this).apply {
            text = "3. Enable Overlay Red Alert"
            setOnClickListener {
                if (!Settings.canDrawOverlays(this@MainActivity)) startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            }
        }
        val btn1930 = Button(this).apply {
            text = "Call 1930 Cyber Helpline"
            setOnClickListener { startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:1930"))) }
        }
        root.addView(title); root.addView(btnPerms); root.addView(btnRole); root.addView(btnOverlay); root.addView(btn1930)
        setContentView(root)
    }
}
