package com.nearmic

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.Build
import android.os.IBinder
import android.util.Log
import java.io.DataOutputStream
import java.io.IOException
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketException
import java.net.SocketTimeoutException

/**
 * 前台 Service：采集音频并通过 TCP 发送给 PC
 */
class MicCaptureService : Service() {

    companion object {
        private const val TAG = "NearMicSvc"
        const val PORT = 1024
        const val CHANNEL_ID = "nearmic_capture"
        const val NOTIFICATION_ID = 1001
        const val ACTION_STOP = "com.nearmic.STOP_CAPTURE"
    }

    private var serverSocket: ServerSocket? = null
    private var clientSocket: Socket? = null
    private var audioEngine: AudioCaptureEngine? = null
    private var mdnsPublisher: MdnsPublisher? = null
    private var serverThread: Thread? = null
    @Volatile private var running = false
    @Volatile private var stopping = false

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        Log.d(TAG, "onCreate")
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (ACTION_STOP == intent?.action) {
            stopCapture()
            return START_NOT_STICKY
        }

        if (running) {
            Log.d(TAG, "Already running, ignoring start")
            return START_STICKY
        }

        startForeground(NOTIFICATION_ID, createNotification("正在等待 PC 连接..."))
        startCapture()
        return START_STICKY
    }

    private fun startCapture() {
        running = true
        stopping = false
        Log.d(TAG, "startCapture()")

        mdnsPublisher = MdnsPublisher(this)
        mdnsPublisher?.start()

        audioEngine = AudioCaptureEngine()

        serverThread = Thread({
            try {
                // 允许端口立即重用
                val ss = ServerSocket(PORT)
                ss.reuseAddress = true
                serverSocket = ss
                Log.d(TAG, "ServerSocket listening on port $PORT (reuseAddress=true)")

                updateNotification("等待 PC 连接...")
                ss.soTimeout = 2000 // 2秒超时，以便检查 running 标志

                while (running) {
                    try {
                        Log.d(TAG, "Waiting for client...")
                        val socket = ss.accept()
                        val remoteAddr = socket.inetAddress?.hostAddress ?: "unknown"
                        Log.d(TAG, "Client connected from $remoteAddr")
                        updateNotification("已连接")
                        handleClient(socket)
                        if (!running) break
                        updateNotification("等待 PC 连接...")
                    } catch (e: SocketTimeoutException) {
                        // accept() 超时，正常重试（检查 running 标志）
                    } catch (e: SocketException) {
                        if (!running) break
                    }
                }
            } catch (e: IOException) {
                if (!stopping) {
                    Log.e(TAG, "ServerSocket error", e)
                }
            } finally {
                if (!stopping) {
                    // 非主动停止时的清理
                    cleanupInternal()
                }
                running = false
                Log.d(TAG, "Server thread ended")
            }
        }, "NearMic-Server")
        serverThread?.start()
    }

    private fun handleClient(socket: Socket) {
        clientSocket = socket
        try {
            val outputStream = DataOutputStream(socket.getOutputStream())

            audioEngine?.onAudioData = { pcmData ->
                try {
                    if (socket.isConnected && !socket.isClosed) {
                        outputStream.writeInt(pcmData.size)
                        outputStream.write(pcmData)
                        outputStream.flush()
                    }
                } catch (e: IOException) {
                    Log.w(TAG, "Send error", e)
                }
            }
            val audioStarted = audioEngine?.start() ?: false
            Log.d(TAG, "AudioEngine started: $audioStarted")

            // 等待客户端断开
            val input = socket.inputStream
            val buf = ByteArray(1024)
            while (running && socket.isConnected && !socket.isClosed) {
                if (input.read(buf) == -1) break
            }
        } catch (e: IOException) {
            Log.d(TAG, "Client disconnected")
        } finally {
            Log.d(TAG, "Client handler ending")
            audioEngine?.stop()
            try {
                socket.close()
            } catch (_: Exception) {}
            clientSocket = null
        }
    }

    private fun stopCapture() {
        if (!running) return
        stopping = true
        running = false
        Log.d(TAG, "stopCapture()")

        // 先停止音频
        audioEngine?.stop()

        // 关闭 Socket 以中断 accept()
        try {
            clientSocket?.close()
        } catch (_: Exception) {}
        clientSocket = null
        try {
            serverSocket?.close()
        } catch (_: Exception) {}
        serverSocket = null

        // 停止 mDNS
        mdnsPublisher?.stop()

        // 等待服务器线程结束
        val thread = serverThread
        if (thread != null && thread.isAlive) {
            try {
                thread.join(3000)
            } catch (_: InterruptedException) {}
        }
        serverThread = null

        audioEngine = null
        mdnsPublisher = null

        updateNotification("已停止")
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
        Log.d(TAG, "stopCapture() complete")
    }

    private fun cleanupInternal() {
        Log.d(TAG, "cleanupInternal()")
        audioEngine?.stop()
        try {
            clientSocket?.close()
        } catch (_: Exception) {}
        clientSocket = null
        try {
            serverSocket?.close()
        } catch (_: Exception) {}
        serverSocket = null
        mdnsPublisher?.stop()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "NearMic 麦克风",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "NearMic 语音采集服务"
            }
            val manager = getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(channel)
        }
    }

    private fun createNotification(text: String): Notification {
        val builder = Notification.Builder(this, CHANNEL_ID)
            .setContentTitle("NearMic")
            .setContentText(text)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setOngoing(true)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            builder.setChannelId(CHANNEL_ID)
        }
        return builder.build()
    }

    private fun updateNotification(text: String) {
        try {
            val manager = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
            manager.notify(NOTIFICATION_ID, createNotification(text))
        } catch (_: Exception) {}
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        Log.d(TAG, "onDestroy")
        running = false
        cleanupInternal()
        super.onDestroy()
    }
}
