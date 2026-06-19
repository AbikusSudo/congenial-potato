package org.burrow.vpn.ui

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import androidx.fragment.app.Fragment
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import org.burrow.vpn.R
import org.burrow.vpn.databinding.FragmentLogsBinding
import org.burrow.vpn.databinding.ItemLogBinding

class LogsFragment : Fragment() {

    private var _binding: FragmentLogsBinding? = null
    private val binding get() = _binding!!
    private val logs = mutableListOf<String>()
    private lateinit var adapter: LogAdapter

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        _binding = FragmentLogsBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        adapter = LogAdapter()
        binding.logsList.layoutManager = LinearLayoutManager(requireContext())
        binding.logsList.adapter = adapter

        // Добавляем тестовые логи
        addLog("Приложение запущено")
        addLog("Выбран движок VK")

        binding.btnClearLogs.setOnClickListener {
            logs.clear()
            adapter.notifyDataSetChanged()
            addLog("Логи очищены")
        }
    }

    fun addLog(message: String) {
        logs.add(0, "${java.text.SimpleDateFormat("HH:mm:ss", java.util.Locale.getDefault()).format(java.util.Date())} $message")
        if (logs.size > 200) logs.removeAt(logs.lastIndex)
        adapter.notifyItemInserted(0)
        binding.logsList.scrollToPosition(0)
    }

    inner class LogAdapter : RecyclerView.Adapter<LogAdapter.ViewHolder>() {
        override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
            val binding = ItemLogBinding.inflate(LayoutInflater.from(parent.context), parent, false)
            return ViewHolder(binding)
        }

        override fun onBindViewHolder(holder: ViewHolder, position: Int) {
            holder.binding.logText.text = logs[position]
        }

        override fun getItemCount() = logs.size

        inner class ViewHolder(val binding: ItemLogBinding) : RecyclerView.ViewHolder(binding.root)
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}