package com.nearmic

import android.content.Context
import android.net.wifi.WifiManager
import java.io.IOException
import java.net.InetAddress
import javax.jmdns.JmDNS
import javax.jmdns.ServiceInfo

/**
 * mDNS 服务广播：向局域网宣告 NearMic 设备
 */
class MdnsPublisher(private val context: Context) {

    companion object {
        private const val SERVICE_TYPE = "_nearmic._tcp.local."
        private const val SERVICE_NAME = "NearMic-Phone"
        private const val PORT = 1024
    }

    private var jmdns: JmDNS? = null

    /**
     * 开始广播 NearMic 服务
     */
    fun start(): Boolean {
        return try {
            val wifiManager = context.applicationContext
                .getSystemService(Context.WIFI_SERVICE) as WifiManager
            val wifiInfo = wifiManager.connectionInfo
            val ipInt = wifiInfo.ipAddress

            if (ipInt == 0) {
                // 可能没有连接 Wi-Fi，尝试获取所有网络接口的本地地址
                startWithLocalHost()
                return true
            }

            val ip = String.format(
                "%d.%d.%d.%d",
                ipInt and 0xff,
                (ipInt shr 8) and 0xff,
                (ipInt shr 16) and 0xff,
                (ipInt shr 24) and 0xff
            )

            val addr = InetAddress.getByName(ip)
            jmdns = JmDNS.create(addr, "NearMicPhone")
            registerService()
            true
        } catch (e: Exception) {
            // 降级：使用本地主机地址
            startWithLocalHost()
            true
        }
    }

    private fun startWithLocalHost() {
        try {
            jmdns = JmDNS.create(InetAddress.getLocalHost(), "NearMicPhone")
            registerService()
        } catch (e: IOException) {
            // mDNS 不可用
        }
    }

    private fun registerService() {
        val serviceInfo = ServiceInfo.create(
            SERVICE_TYPE,
            SERVICE_NAME,
            PORT,
            "NearMic audio streaming service"
        )
        jmdns?.registerService(serviceInfo)
    }

    /**
     * 停止广播
     */
    fun stop() {
        try {
            jmdns?.unregisterAllServices()
            jmdns?.close()
        } catch (_: Exception) {}
        jmdns = null
    }
}
