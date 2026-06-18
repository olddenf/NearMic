package com.nearmic

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.google.android.material.button.MaterialButton
import com.google.android.material.textview.MaterialTextView

class MainActivity : AppCompatActivity() {

    private lateinit var btnToggle: MaterialButton
    private lateinit var tvStatus: MaterialTextView
    private var isRunning = false

    private val requestPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            toggleService()
        } else {
            Toast.makeText(this, "需要麦克风权限才能使用 NearMic", Toast.LENGTH_LONG).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        btnToggle = findViewById(R.id.btn_toggle)
        tvStatus = findViewById(R.id.tv_status)

        btnToggle.setOnClickListener {
            if (isRunning) {
                stopService()
            } else {
                checkPermissionAndStart()
            }
        }
    }

    private fun checkPermissionAndStart() {
        when {
            ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
                    == PackageManager.PERMISSION_GRANTED -> {
                toggleService()
            }
            else -> {
                requestPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
            }
        }
    }

    private fun toggleService() {
        isRunning = true
        btnToggle.text = "停止"
        btnToggle.icon = ContextCompat.getDrawable(this, android.R.drawable.ic_media_pause)
        tvStatus.text = "广播中... PC 端会自动发现本设备"

        val intent = Intent(this, MicCaptureService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent)
        } else {
            startService(intent)
        }
    }

    private fun stopService() {
        isRunning = false
        btnToggle.text = "启动"
        btnToggle.icon = ContextCompat.getDrawable(this, android.R.drawable.ic_media_play)
        tvStatus.text = "已停止"

        val intent = Intent(this, MicCaptureService::class.java)
        intent.action = MicCaptureService.ACTION_STOP
        startService(intent)
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        // 防止重复启动
    }
}
