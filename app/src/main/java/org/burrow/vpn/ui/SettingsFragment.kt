package org.burrow.vpn.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch
import org.burrow.vpn.R
import org.burrow.vpn.data.SettingsStore
import org.burrow.vpn.databinding.FragmentSettingsBinding

class SettingsFragment : Fragment() {

    private var _binding: FragmentSettingsBinding? = null
    private val binding get() = _binding!!
    private lateinit var settingsStore: SettingsStore

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        _binding = FragmentSettingsBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        settingsStore = SettingsStore(requireContext())

        lifecycleScope.launch {
            settingsStore.portFlow.collect { port ->
                binding.portEdit.setText(port.toString())
            }
        }
        lifecycleScope.launch {
            settingsStore.workersFlow.collect { workers ->
                binding.workersEdit.setText(workers.toString())
            }
        }

        binding.btnSave.setOnClickListener {
            val port = binding.portEdit.text.toString().toIntOrNull()
            val workers = binding.workersEdit.text.toString().toIntOrNull()
            if (port != null && workers != null && port in 1..65535 && workers in 1..100) {
                lifecycleScope.launch {
                    settingsStore.savePort(port)
                    settingsStore.saveWorkers(workers)
                    Toast.makeText(requireContext(), "Сохранено", Toast.LENGTH_SHORT).show()
                }
            } else {
                Toast.makeText(requireContext(), "Неверные значения", Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}