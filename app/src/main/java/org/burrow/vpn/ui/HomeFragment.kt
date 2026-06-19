package org.burrow.vpn.ui

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.burrow.vpn.R
import org.burrow.vpn.databinding.FragmentHomeBinding
import org.burrow.vpn.vpn.BurrowVpnService

class HomeFragment : Fragment() {

    private var _binding: FragmentHomeBinding? = null
    private val binding get() = _binding!!
    private var isConnected = false

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        _binding = FragmentHomeBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        binding.btnConnect.setOnClickListener {
            if (isConnected) disconnect() else connect()
        }
    }

    private fun connect() {
        val link = binding.editLink.text.toString()
        val upstream = binding.editUpstream.text.toString()
        val engine = when (binding.engineGroup.checkedRadioButtonId) {
            R.id.radio_vk -> "VK"
            R.id.radio_telemost -> "Telemost"
            else -> "VK"
        }

        if (link.isBlank()) {
            Toast.makeText(requireContext(), "Введите ссылку/хеш", Toast.LENGTH_SHORT).show()
            return
        }

        binding.statusText.text = getString(R.string.status_connecting)
        binding.statusText.setTextColor(resources.getColor(R.color.neon_blue, null))
        binding.btnConnect.text = getString(R.string.disconnect)

        // Заглушка подключения
        lifecycleScope.launch {
            // Имитация процесса подключения
            delay(1500)
            // Запуск VPN сервиса
            val intent = Intent(requireContext(), BurrowVpnService::class.java).apply {
                action = "START"
            }
            requireContext().startService(intent)

            isConnected = true
            binding.statusText.text = getString(R.string.status_on)
            binding.statusText.setTextColor(resources.getColor(R.color.neon_green, null))
            Toast.makeText(requireContext(), "Подключено к $engine", Toast.LENGTH_SHORT).show()

            // Имитация трафика
            startTrafficSimulation()
        }
    }

    private fun disconnect() {
        val intent = Intent(requireContext(), BurrowVpnService::class.java).apply {
            action = "STOP"
        }
        requireContext().stopService(intent)

        isConnected = false
        binding.statusText.text = getString(R.string.status_off)
        binding.statusText.setTextColor(resources.getColor(R.color.neon_red, null))
        binding.btnConnect.text = getString(R.string.connect)
        binding.trafficText.text = "📥 0 B  📤 0 B"
        Toast.makeText(requireContext(), "Отключено", Toast.LENGTH_SHORT).show()
    }

    private fun startTrafficSimulation() {
        lifecycleScope.launch {
            var rx = 0L
            var tx = 0L
            while (isConnected) {
                delay(1000)
                rx += (100_000..500_000).random()
                tx += (50_000..300_000).random()
                binding.trafficText.text = "📥 ${formatBytes(rx)}  📤 ${formatBytes(tx)}"
            }
        }
    }

    private fun formatBytes(bytes: Long): String = when {
        bytes < 1024 -> "$bytes B"
        bytes < 1024 * 1024 -> "${bytes / 1024} KB"
        else -> "${bytes / (1024 * 1024)} MB"
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
