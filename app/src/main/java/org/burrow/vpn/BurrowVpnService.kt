package org.burrow.vpn.vpn

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Intent
import android.net.VpnService
import android.os.Build
import android.os.ParcelFileDescriptor
import android.util.Log
import androidx.core.app.NotificationCompat
import org.burrow.vpn.MainActivity
import org.burrow.vpn.R
import kotlinx.coroutines.*

class BurrowVpnService : VpnService() {

    private val CHANNEL_ID = "burrow_vpn"
    private val NOTIF_ID = 1
    private var vpnInterface: ParcelFileDescriptor? = null
    private var serviceJob: Job? = null
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
        startForeground(NOTIF_ID, createNotification("Инициализация..."))
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val action = intent?.action
        if (action == "START") {
            startVpn()
        } else if (action == "STOP") {
            stopVpn()
        }
        return START_STICKY
    }

    fun startVpn() {
        stopVpn()
        val builder = Builder()
        builder.setSession("Burrow Nexus")
        builder.addAddress("10.66.66.2", 24)
        builder.addRoute("0.0.0.0", 0)
        builder.setMtu(1500)
        try {
            vpnInterface = builder.establish()
            updateNotification("Туннель активен")
            // Имитация работы
            serviceJob = scope.launch {
                while (isActive) {
                    delay(5000)
                    // Здесь будет реальный цикл чтения/записи
                }
            }
        } catch (e: Exception) {
            Log.e("BurrowVpn", "VPN start failed", e)
            updateNotification("Ошибка")
        }
    }

    fun stopVpn() {
        serviceJob?.cancel()
        vpnInterface?.close()
        vpnInterface = null
        updateNotification("Остановлен")
    }

    override fun onDestroy() {
        stopVpn()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?) = null

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Burrow VPN",
                NotificationManager.IMPORTANCE_LOW
            )
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun createNotification(content: String): Notification {
        val intent = Intent(this, MainActivity::class.java)
        val pendingIntent = PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_IMMUTABLE)
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("Burrow Nexus")
            .setContentText(content)
            .setSmallIcon(android.R.drawable.ic_lock_lock)
            .setContentIntent(pendingIntent)
            .build()
    }

    private fun updateNotification(content: String) {
        val notification = createNotification(content)
        val nm = getSystemService(NotificationManager::class.java)
        nm.notify(NOTIF_ID, notification)
    }
}